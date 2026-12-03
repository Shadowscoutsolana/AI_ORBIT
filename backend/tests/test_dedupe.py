from app.services.dedupe import build_dedupe_key, canonical_domain, normalize_linkedin_slug


def test_linkedin_slug_normalization():
    assert normalize_linkedin_slug("https://www.linkedin.com/in/Ravi-Kumar/?utm=x") == "ravi-kumar"
    assert normalize_linkedin_slug("not a url") is None


def test_canonical_domain():
    assert canonical_domain("https://WWW.Example.in/about") == "example.in"
    assert canonical_domain("example.in") == "example.in"


def test_dedupe_key_prefers_linkedin():
    assert build_dedupe_key("Ravi", "linkedin.com/in/ravi", "x.com") == "li:ravi"
    assert build_dedupe_key("  Ravi  Kumar ", None, "www.x.com") == "nm:ravi kumar|x.com"


def test_duplicate_founder_blocked(client):
    body = {"name": "Ravi", "linkedin_url": "https://linkedin.com/in/ravi"}
    assert client.post("/api/v1/founders", json=body).status_code == 201
    assert client.post("/api/v1/founders", json={**body, "linkedin_url": "https://www.linkedin.com/in/RAVI/"}).status_code == 409
