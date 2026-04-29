from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import CatalogSync, DomainMetadata, ReportDocument


@pytest.fixture
async def seeded_session(test_session: AsyncSession):
    ws_a = uuid4()
    ws_b = uuid4()
    report_a1 = uuid4()
    report_a2 = uuid4()
    report_b = uuid4()

    now = datetime(2026, 4, 28, 12, 0, tzinfo=timezone.utc)

    test_session.add_all([
        DomainMetadata(workspace_id=ws_a, approved=True),
        DomainMetadata(workspace_id=ws_b, approved=False),  # excluded
        CatalogSync(
            report_id=report_a1, workspace_id=ws_a, workspace_name="Sales",
            app_url="https://app/sales", report_name="Pipeline",
            report_url="https://app/sales/pipeline",
            last_refresh_at=now, last_refresh_status="Completed", synced_at=now,
        ),
        CatalogSync(
            report_id=report_a2, workspace_id=ws_a, workspace_name="Sales",
            app_url="https://app/sales", report_name="Forecast",
            report_url="https://app/sales/forecast",
            last_refresh_at=now, last_refresh_status="Completed", synced_at=now,
        ),
        CatalogSync(
            report_id=report_b, workspace_id=ws_b, workspace_name="Hidden",
            app_url="https://app/hidden", report_name="Should Not Show",
            report_url="https://app/hidden/x",
            last_refresh_at=None, last_refresh_status="Unknown", synced_at=now,
        ),
        ReportDocument(
            doc_id=uuid4(), report_id=report_a1,
            document_name="Pipeline User Guide.docx",
            sharepoint_url="https://example.sharepoint.com/sites/abi/sales/pipeline/guide.docx",
            doc_type="docx",
            modified_at=now - timedelta(days=1), synced_at=now,
        ),
        ReportDocument(
            doc_id=uuid4(), report_id=report_a1,
            document_name="Pipeline KPIs.pptx",
            sharepoint_url="https://example.sharepoint.com/sites/abi/sales/pipeline/kpis.pptx",
            doc_type="pptx",
            modified_at=now - timedelta(days=5), synced_at=now,
        ),
        ReportDocument(
            doc_id=uuid4(), report_id=report_a2,
            document_name="Forecast Methodology.pdf",
            sharepoint_url="https://example.sharepoint.com/sites/abi/sales/forecast/method.pdf",
            doc_type="pdf",
            modified_at=now - timedelta(hours=3), synced_at=now,
        ),
        ReportDocument(
            doc_id=uuid4(), report_id=report_b,
            document_name="Hidden.docx",
            sharepoint_url="https://example.sharepoint.com/sites/abi/hidden/x.docx",
            doc_type="docx",
            modified_at=now, synced_at=now,
        ),
    ])
    await test_session.commit()
    test_session.info["report_a1"] = report_a1
    test_session.info["report_a2"] = report_a2
    test_session.info["report_b"] = report_b
    return test_session


async def test_list_documents_returns_all_approved(authed_client_with_db, seeded_session):
    response = authed_client_with_db.get("/api/documents")
    assert response.status_code == 200
    body = response.json()
    names = [d["document_name"] for d in body["documents"]]
    # Hidden.docx (unapproved workspace) excluded; ordered by modified_at desc.
    assert names == [
        "Forecast Methodology.pdf",
        "Pipeline User Guide.docx",
        "Pipeline KPIs.pptx",
    ]


async def test_list_documents_filtered_by_report(authed_client_with_db, seeded_session):
    report_id = seeded_session.info["report_a1"]
    response = authed_client_with_db.get(f"/api/documents?report_id={report_id}")
    assert response.status_code == 200
    body = response.json()
    names = {d["document_name"] for d in body["documents"]}
    assert names == {"Pipeline User Guide.docx", "Pipeline KPIs.pptx"}


async def test_list_documents_excludes_unapproved_domains(authed_client_with_db, seeded_session):
    report_id = seeded_session.info["report_b"]
    response = authed_client_with_db.get(f"/api/documents?report_id={report_id}")
    assert response.status_code == 200
    assert response.json() == {"documents": []}


async def test_list_documents_empty_for_unknown_report(authed_client_with_db, seeded_session):
    response = authed_client_with_db.get(f"/api/documents?report_id={uuid4()}")
    assert response.status_code == 200
    assert response.json() == {"documents": []}


async def test_list_documents_response_shape(authed_client_with_db, seeded_session):
    response = authed_client_with_db.get("/api/documents")
    body = response.json()
    first = body["documents"][0]
    assert set(first.keys()) == {
        "doc_id", "report_id", "report_name", "workspace_id", "workspace_name",
        "document_name", "sharepoint_url", "doc_type", "modified_at",
    }
    assert first["workspace_name"] == "Sales"
