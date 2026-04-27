from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import CatalogSync, DomainMetadata


@pytest.fixture
async def seeded_session(test_session: AsyncSession):
    ws_a = uuid4()
    ws_b = uuid4()
    test_session.add_all([
        DomainMetadata(workspace_id=ws_a, approved=True),
        DomainMetadata(workspace_id=ws_b, approved=False),  # excluded
        CatalogSync(
            report_id=uuid4(), workspace_id=ws_a, workspace_name="Sales",
            app_url="https://app/sales", report_name="Pipeline",
            report_url="https://app/sales/pipeline",
            last_refresh_at=datetime(2026, 4, 26, tzinfo=timezone.utc),
            last_refresh_status="Completed",
            synced_at=datetime(2026, 4, 26, tzinfo=timezone.utc),
        ),
        CatalogSync(
            report_id=uuid4(), workspace_id=ws_b, workspace_name="Hidden",
            app_url="https://app/hidden", report_name="Should Not Show",
            report_url="https://app/hidden/x",
            last_refresh_at=None, last_refresh_status="Unknown",
            synced_at=datetime(2026, 4, 26, tzinfo=timezone.utc),
        ),
    ])
    await test_session.commit()
    return test_session


async def test_catalog_returns_only_approved_workspaces(authed_client_with_db, seeded_session):
    response = authed_client_with_db.get("/api/catalog")
    assert response.status_code == 200
    body = response.json()
    names = {row["report_name"] for row in body["reports"]}
    assert names == {"Pipeline"}
