import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.session import engine
from app.main import app as fastapi_app
from app.models import Activity, Campaign, Company, Founder, MessageDraft
from app.services.dispatch import DispatchBlocked, confirm_human_assisted_send


def _register_and_login(email: str) -> dict:
    tc = TestClient(fastapi_app)
    reg = tc.post(
        "/api/v1/auth/register",
        json={"email": email, "name": email.split("@")[0], "password": "password123", "role": "admin"},
    )
    assert reg.status_code == 201
    # Fix #1: public registration always assigns 'member'
    assert reg.json()["role"] == "member"

    res = tc.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "password123"},
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_secret_key_validation():
    # Fix #2: reject default or short secret keys
    with pytest.raises(ValidationError):
        Settings(secret_key="change-me")
    with pytest.raises(ValidationError):
        Settings(secret_key="too-short")


def test_rbac_users_and_campaign_activation(client):
    assert client.get("/api/v1/auth/users").status_code == 200

    member_headers = _register_and_login("member@orbit.local")
    tc = TestClient(fastapi_app)
    assert tc.get("/api/v1/auth/users", headers=member_headers).status_code == 403

    # Fix #3: member cannot activate a campaign, admin can
    camp = client.post("/api/v1/campaigns", json={"name": "Seed Outreach"}).json()
    cid = camp["id"]
    assert tc.post(f"/api/v1/campaigns/{cid}/transition", json={"to_status": "approval"}, headers=member_headers).status_code == 200
    assert tc.post(f"/api/v1/campaigns/{cid}/transition", json={"to_status": "active"}, headers=member_headers).status_code == 403
    assert client.post(f"/api/v1/campaigns/{cid}/transition", json={"to_status": "active"}).status_code == 200


def test_company_crud_duplicate_and_soft_delete_readd(client):
    res = client.post(
        "/api/v1/companies",
        json={"name": "Acme AI", "website": "https://acme.ai", "sector": "SaaS", "stage": "Seed", "source": "manual"},
    )
    assert res.status_code == 201
    cid = res.json()["id"]

    # Duplicate domain blocked
    dup = client.post(
        "/api/v1/companies",
        json={"name": "Acme Clone", "website": "https://www.acme.ai", "source": "manual"},
    )
    assert dup.status_code == 409

    # Fix #8: updating website to another company's domain returns 409 instead of 500
    other = client.post(
        "/api/v1/companies",
        json={"name": "Beta AI", "website": "https://beta.ai", "source": "manual"},
    ).json()
    assert client.patch(f"/api/v1/companies/{other['id']}", json={"website": "https://acme.ai"}).status_code == 409

    # Patch works
    upd = client.patch(f"/api/v1/companies/{cid}", json={"stage": "Series A"})
    assert upd.status_code == 200
    assert upd.json()["stage"] == "Series A"

    # Fix #5: soft delete hides it and allows re-adding the same domain
    assert client.delete(f"/api/v1/companies/{cid}").status_code == 204
    assert client.get(f"/api/v1/companies/{cid}").status_code == 404
    readd = client.post(
        "/api/v1/companies",
        json={"name": "Acme AI Reborn", "website": "https://acme.ai", "source": "manual"},
    )
    assert readd.status_code == 201


def test_founder_crud_validation_and_deletes(client):
    res = client.post(
        "/api/v1/founders",
        json={"name": "Neha", "linkedin_url": "https://linkedin.com/in/neha", "source": "manual"},
    )
    assert res.status_code == 201
    fid = res.json()["id"]

    # Fix #9: invalid review_status rejected, valid values accepted
    assert client.patch(f"/api/v1/founders/{fid}", json={"review_status": "random_bad"}).status_code == 422
    upd = client.patch(f"/api/v1/founders/{fid}", json={"review_status": "in_review"})
    assert upd.status_code == 200
    assert upd.json()["review_status"] == "in_review"

    # Fix #7: editing a founder to duplicate another active founder returns 409
    f2 = client.post(
        "/api/v1/founders",
        json={"name": "Rohan", "linkedin_url": "https://linkedin.com/in/rohan", "source": "manual"},
    ).json()
    assert client.patch(f"/api/v1/founders/{f2['id']}", json={"linkedin_url": "https://linkedin.com/in/neha"}).status_code == 409

    # Member cannot hard delete
    member_headers = _register_and_login("member2@orbit.local")
    tc = TestClient(fastapi_app)
    assert tc.delete(f"/api/v1/founders/{fid}?hard=true", headers=member_headers).status_code == 403

    # Fix #5: soft delete releases dedupe key for re-adding
    assert client.delete(f"/api/v1/founders/{f2['id']}").status_code == 204
    readd = client.post(
        "/api/v1/founders",
        json={"name": "Rohan", "linkedin_url": "https://linkedin.com/in/rohan", "source": "manual"},
    )
    assert readd.status_code == 201

    # Fix #4: hard delete succeeds even when founder has child Activity/Draft history
    with Session(engine) as db:
        db.add(Activity(founder_id=fid, event_type="note"))
        db.commit()
    assert client.delete(f"/api/v1/founders/{fid}?hard=true").status_code == 204
    assert client.get(f"/api/v1/founders/{fid}").status_code == 404


def test_edited_draft_approval_and_dispatch_limits(client):
    with Session(engine) as db:
        comp = Company(
            name="Gamma",
            source="manual",
            verified_facts=[{"source_ref": "f1", "snippet": "Raised 5M seed round"}],
        )
        db.add(comp)
        db.flush()
        founder = Founder(
            name="Aarav",
            company_id=comp.id,
            dedupe_key="li:aarav",
            source="manual",
        )
        camp = Campaign(name="Limit Test", limits={"daily": 1, "total": 1})
        db.add_all([founder, camp])
        db.flush()
        d1 = MessageDraft(
            founder_id=founder.id,
            campaign_id=camp.id,
            body="Initial draft",
            grounding_check_status="pending",
            prompt_version="message_v1",
        )
        d2 = MessageDraft(
            founder_id=founder.id,
            campaign_id=camp.id,
            body="Second draft",
            grounding_check_status="passed",
            approval_status="approved",
            prompt_version="message_v1",
        )
        db.add_all([d1, d2])
        db.commit()
        d1_id, d2_id = d1.id, d2.id

    # Fix #10: edited draft re-runs grounding check and can be approved
    bad_edit = client.post(f"/api/v1/drafts/{d1_id}/approve", json={"edited_body": "Congrats on raising 99M!"})
    assert bad_edit.status_code == 422

    good_edit = client.post(f"/api/v1/drafts/{d1_id}/approve", json={"edited_body": "Congrats on your 5M seed round!"})
    assert good_edit.status_code == 200
    assert good_edit.json()["approval_status"] == "approved"

    with Session(engine) as db:
        confirm_human_assisted_send(db, draft_id=d1_id, actor_id=1, idempotency_key="key-1")

        # Fix #11: reusing an idempotency key on a different draft is blocked
        with pytest.raises(DispatchBlocked):
            confirm_human_assisted_send(db, draft_id=d2_id, actor_id=1, idempotency_key="key-1")

        # Fix #6: per-campaign limit blocks second send even from a different user
        with pytest.raises(DispatchBlocked):
            confirm_human_assisted_send(db, draft_id=d2_id, actor_id=2, idempotency_key="key-2")
