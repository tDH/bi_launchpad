from sqlalchemy import select

from abi_launchpad.models import LogEventDaily


async def test_home_view_writes_row(authed_client_with_db, test_session):
    resp = authed_client_with_db.post("/api/log/home-view", json={"source_page": "home"})
    assert resp.status_code == 204

    rows = list(
        (await test_session.execute(select(LogEventDaily))).scalars().all()
    )
    assert len(rows) == 1
    row = rows[0]
    assert row.event_type == "home_view"
    assert row.user_email == "me@example.com"
    assert row.workspace_id is None
    assert row.report_id is None


def test_home_view_rate_limited(authed_client_with_db):
    for _ in range(60):
        r = authed_client_with_db.post("/api/log/home-view", json={"source_page": "home"})
        assert r.status_code in (204, 429)
    blocked = authed_client_with_db.post("/api/log/home-view", json={"source_page": "home"})
    assert blocked.status_code == 429


async def test_home_view_requires_auth(authed_client):
    from abi_launchpad.auth.session import current_user
    from abi_launchpad.main import app
    app.dependency_overrides.pop(current_user, None)
    try:
        from fastapi.testclient import TestClient
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.post("/api/log/home-view", json={"source_page": "home"})
        assert resp.status_code == 401
    finally:
        pass
