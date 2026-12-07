from fastapi.testclient import TestClient

from app.main import app as fastapi_app


def _register_and_login(email: str, role: str = "member") -> dict:
    tc = TestClient(fastapi_app)
    tc.post(
        "/api/v1/auth/register",
        json={"email": email, "name": email.split("@")[0], "password": "password123", "role": role},
    )
    res = tc.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "password123"},
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_rbac_users_endpoint(client):
    # Admin (default client fixture) can list users
    assert client.get("/api/v1/auth/users").status_code == 200

    # Member gets 403 Forbidden
    member_headers = _register_and_login("member@orbit.local", role="member")
    tc = TestClient(fastapi_app)
    assert tc.get("/api/v1/auth/users", headers=member_headers).status_code == 403


def test_company_crud_and_duplicate_domain(client):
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

    # Patch works
    upd = client.patch(f"/api/v1/companies/{cid}", json={"stage": "Series A"})
    assert upd.status_code == 200
    assert upd.json()["stage"] == "Series A"

    # Soft delete hides it
    assert client.delete(f"/api/v1/companies/{cid}").status_code == 204
    assert client.get(f"/api/v1/companies/{cid}").status_code == 404


def test_founder_crud_and_delete_roles(client):
    res = client.post(
        "/api/v1/founders",
        json={"name": "Neha", "linkedin_url": "https://linkedin.com/in/neha", "source": "manual"},
    )
    assert res.status_code == 201
    fid = res.json()["id"]

    # Patch works
    upd = client.patch(f"/api/v1/founders/{fid}", json={"review_status": "approved"})
    assert upd.status_code == 200
    assert upd.json()["review_status"] == "approved"

    # Member cannot hard delete
    member_headers = _register_and_login("member2@orbit.local", role="member")
    tc = TestClient(fastapi_app)
    assert tc.delete(f"/api/v1/founders/{fid}?hard=true", headers=member_headers).status_code == 403

    # Admin can hard delete
    assert client.delete(f"/api/v1/founders/{fid}?hard=true").status_code == 204
    assert client.get(f"/api/v1/founders/{fid}").status_code == 404