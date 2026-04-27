def test_security_headers_present(authed_client_with_db):
    r = authed_client_with_db.get("/api/health")
    assert r.headers["content-security-policy"].startswith("default-src 'self'")
    assert r.headers["strict-transport-security"].startswith("max-age=")
    assert r.headers["x-content-type-options"] == "nosniff"
