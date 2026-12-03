from app.core.config import settings


def _seed(client):
    f = client.post("/api/v1/founders", json={"name": "Asha", "linkedin_url": "https://linkedin.com/in/asha"}).json()
    return f["id"]


def test_opt_out_blocks_drafts(client):
    fid = _seed(client)
    assert client.post("/api/v1/suppression", json={"founder_id": fid}).status_code == 201
    assert client.post(f"/api/v1/founders/{fid}/drafts", json={}).status_code == 403


def test_kill_switch_blocks_dispatch(client, monkeypatch):
    monkeypatch.setattr(settings, "dispatch_kill_switch", True)
    r = client.post("/api/v1/dispatch/1/confirm", headers={"Idempotency-Key": "k1"})
    assert r.status_code == 409 and "kill switch" in r.json()["detail"].lower()
