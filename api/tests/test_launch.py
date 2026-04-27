from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select

from abi_launchpad.models import CatalogSync, DomainMetadata, LogEventDaily


async def test_launch_redirects_and_logs(authed_client_with_db, test_session):
    ws_id = uuid4()
    report_id = uuid4()
    test_session.add_all([
        DomainMetadata(workspace_id=ws_id, approved=True),
        CatalogSync(
            report_id=report_id,
            workspace_id=ws_id,
            workspace_name="Sales",
            app_url="https://app/sales",
            report_name="Pipeline",
            report_url="https://app/sales/pipeline",
            last_refresh_status="Completed",
            synced_at=datetime.now(timezone.utc),
        ),
    ])
    await test_session.commit()

    resp = authed_client_with_db.get(f"/api/launch/{report_id}", follow_redirects=False)
    assert resp.status_code == 302
    assert "pipeline" in resp.headers["location"]

    rows = list(
        (await test_session.execute(select(LogEventDaily))).scalars().all()
    )
    assert len(rows) == 1
    assert rows[0].event_type == "launch_click"
    assert rows[0].report_id == report_id
    assert rows[0].workspace_id == ws_id


async def test_launch_unknown_report_is_404(authed_client_with_db):
    resp = authed_client_with_db.get(f"/api/launch/{uuid4()}", follow_redirects=False)
    assert resp.status_code == 404


async def test_launch_unapproved_domain_is_404(authed_client_with_db, test_session):
    ws_id = uuid4()
    report_id = uuid4()
    test_session.add_all([
        DomainMetadata(workspace_id=ws_id, approved=False),
        CatalogSync(
            report_id=report_id,
            workspace_id=ws_id,
            workspace_name="Sales",
            app_url="https://app/sales",
            report_name="Pipeline",
            report_url="https://app/sales/pipeline",
            last_refresh_status="Completed",
            synced_at=datetime.now(timezone.utc),
        ),
    ])
    await test_session.commit()
    resp = authed_client_with_db.get(f"/api/launch/{report_id}", follow_redirects=False)
    assert resp.status_code == 404


async def test_launch_requires_auth(authed_client):
    from abi_launchpad.auth.session import current_user
    from abi_launchpad.main import app
    app.dependency_overrides.pop(current_user, None)
    try:
        from fastapi.testclient import TestClient
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.get(f"/api/launch/{uuid4()}", follow_redirects=False)
        assert resp.status_code == 401
    finally:
        pass
