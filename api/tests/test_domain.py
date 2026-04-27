from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import (
    CatalogSync,
    DomainMetadata,
    LineageSource,
    ReportLineage,
    ReportMetadata,
    ReportVideo,
)


@pytest.fixture
async def seeded_domain(test_session: AsyncSession):
    workspace_id = uuid4()
    report_a = uuid4()
    report_b = uuid4()

    test_session.add_all([
        DomainMetadata(
            workspace_id=workspace_id,
            approved=True,
            summary="Sales domain summary",
            banner_image_url="https://cdn/banner.png",
            docs_url="https://docs/sales",
        ),
        CatalogSync(
            report_id=report_a,
            workspace_id=workspace_id,
            workspace_name="Sales",
            app_url="https://app/sales",
            report_name="A Pipeline",
            report_url="https://app/sales/pipeline",
            last_refresh_at=datetime(2026, 4, 26, tzinfo=timezone.utc),
            last_refresh_status="Completed",
            synced_at=datetime(2026, 4, 26, tzinfo=timezone.utc),
        ),
        CatalogSync(
            report_id=report_b,
            workspace_id=workspace_id,
            workspace_name="Sales",
            app_url="https://app/sales",
            report_name="B Forecast",
            report_url="https://app/sales/forecast",
            last_refresh_at=None,
            last_refresh_status="Unknown",
            synced_at=datetime(2026, 4, 26, tzinfo=timezone.utc),
        ),
        ReportMetadata(
            report_id=report_a,
            summary="Pipeline summary",
            documentation_url="https://docs/pipeline",
        ),
    ])
    await test_session.flush()

    cmr = LineageSource(name="CMR", icon_url="https://cdn/cmr.png", display_order=1)
    erp = LineageSource(name="ERP", icon_url="https://cdn/erp.png", display_order=2)
    test_session.add_all([cmr, erp])
    await test_session.flush()

    test_session.add_all([
        ReportLineage(report_id=report_a, lineage_source_id=cmr.id),
        ReportLineage(report_id=report_a, lineage_source_id=erp.id),
        ReportVideo(
            report_id=report_a,
            title="Intro",
            embed_url="https://video/intro",
            display_order=1,
        ),
        ReportVideo(
            report_id=report_a,
            title="Deep Dive",
            embed_url="https://video/deep",
            display_order=2,
        ),
    ])
    await test_session.commit()

    return {
        "workspace_id": workspace_id,
        "report_a": report_a,
        "report_b": report_b,
    }


async def test_domain_returns_bundled_payload(authed_client_with_db, seeded_domain):
    workspace_id = seeded_domain["workspace_id"]
    report_a = seeded_domain["report_a"]
    report_b = seeded_domain["report_b"]

    response = authed_client_with_db.get(f"/api/domain/{workspace_id}")
    assert response.status_code == 200
    body = response.json()

    assert body["workspace_id"] == str(workspace_id)
    assert body["workspace_name"] == "Sales"
    assert body["summary"] == "Sales domain summary"
    assert body["banner_image_url"] == "https://cdn/banner.png"
    assert body["docs_url"] == "https://docs/sales"
    assert body["app_url"] == "https://app/sales"

    assert len(body["reports"]) == 2
    reports_by_id = {r["report_id"]: r for r in body["reports"]}

    a = reports_by_id[str(report_a)]
    assert a["report_name"] == "A Pipeline"
    assert a["summary"] == "Pipeline summary"
    assert a["documentation_url"] == "https://docs/pipeline"
    assert len(a["lineage"]) == 2
    assert [l["name"] for l in a["lineage"]] == ["CMR", "ERP"]
    assert len(a["videos"]) == 2
    assert [v["title"] for v in a["videos"]] == ["Intro", "Deep Dive"]

    b = reports_by_id[str(report_b)]
    assert b["report_name"] == "B Forecast"
    assert b["summary"] is None
    assert b["documentation_url"] is None
    assert b["lineage"] == []
    assert b["videos"] == []
