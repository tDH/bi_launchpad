"""Seed the local dev SQLite database with sample data.

Run from `api/` after `alembic upgrade head`:

    python scripts/seed_dev_db.py

Idempotent: clears curated tables and re-inserts. Safe to re-run.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from abi_launchpad.models import (
    CatalogSync,
    DomainMetadata,
    LineageSource,
    MdpStatusLog,
    ReportDocument,
    ReportLineage,
    ReportMetadata,
    ReportVideo,
)


DB_URL = "sqlite+aiosqlite:///./dev.db"

# Stable IDs so re-runs keep the same surface.
WS_FINANCE = UUID("11111111-0000-0000-0000-000000000001")
WS_CRM = UUID("11111111-0000-0000-0000-000000000002")
WS_OPS = UUID("11111111-0000-0000-0000-000000000003")

R_SALES = UUID("22222222-0000-0000-0000-000000000001")
R_INVENTORY = UUID("22222222-0000-0000-0000-000000000002")
R_CUSTOMER = UUID("22222222-0000-0000-0000-000000000003")
R_OPS = UUID("22222222-0000-0000-0000-000000000004")


async def seed() -> None:
    engine = create_async_engine(DB_URL)
    sm = async_sessionmaker(engine, expire_on_commit=False)
    now = datetime.now(timezone.utc).replace(microsecond=0)

    async with sm() as session:
        # Clear curated tables in FK-safe order.
        for model in (
            ReportDocument,
            ReportVideo,
            ReportLineage,
            ReportMetadata,
            CatalogSync,
            DomainMetadata,
            LineageSource,
            MdpStatusLog,
        ):
            await session.execute(delete(model))
        await session.commit()

        # Lineage sources
        crm = LineageSource(name="CRM", display_order=0)
        erp = LineageSource(name="ERP", display_order=1)
        sitewatch = LineageSource(name="Sitewatch", display_order=2)
        session.add_all([crm, erp, sitewatch])

        # Domain metadata (workspaces). Two approved, one with no docs to test
        # the empty-state path.
        session.add_all([
            DomainMetadata(
                workspace_id=WS_FINANCE, approved=True,
                summary="Financial reporting suite.",
            ),
            DomainMetadata(
                workspace_id=WS_CRM, approved=True,
                summary="CRM & pipeline reporting.",
            ),
            DomainMetadata(
                workspace_id=WS_OPS, approved=True,
                summary="Operations KPIs.",
            ),
        ])

        # Catalog (synced from Fabric)
        session.add_all([
            CatalogSync(
                report_id=R_SALES, workspace_id=WS_FINANCE, workspace_name="Finance",
                app_url="https://app.powerbi.com/groups/app-001",
                report_name="Sales Dashboard",
                report_url="https://app.powerbi.com/reports/rpt-001",
                last_refresh_at=datetime(2026, 4, 26, 6, tzinfo=timezone.utc),
                last_refresh_status="Completed",
                synced_at=datetime(2026, 4, 27, tzinfo=timezone.utc),
            ),
            CatalogSync(
                report_id=R_INVENTORY, workspace_id=WS_FINANCE, workspace_name="Finance",
                app_url="https://app.powerbi.com/groups/app-001",
                report_name="Inventory Report",
                report_url="https://app.powerbi.com/reports/rpt-002",
                last_refresh_at=datetime(2026, 4, 26, 6, tzinfo=timezone.utc),
                last_refresh_status="Completed",
                synced_at=datetime(2026, 4, 27, tzinfo=timezone.utc),
            ),
            CatalogSync(
                report_id=R_CUSTOMER, workspace_id=WS_CRM, workspace_name="CRM & Sales",
                app_url="https://app.powerbi.com/groups/app-002",
                report_name="Customer Insights",
                report_url="https://app.powerbi.com/reports/rpt-003",
                last_refresh_at=datetime(2026, 4, 25, 6, tzinfo=timezone.utc),
                last_refresh_status="Failed",
                synced_at=datetime(2026, 4, 27, tzinfo=timezone.utc),
            ),
            CatalogSync(
                report_id=R_OPS, workspace_id=WS_OPS, workspace_name="Operations",
                app_url="https://app.powerbi.com/groups/app-003",
                report_name="Operations KPIs",
                report_url="https://app.powerbi.com/reports/rpt-004",
                last_refresh_at=datetime(2026, 4, 26, 8, tzinfo=timezone.utc),
                last_refresh_status="Completed",
                synced_at=datetime(2026, 4, 27, tzinfo=timezone.utc),
            ),
        ])

        # Report metadata (curated)
        session.add_all([
            ReportMetadata(
                report_id=R_SALES,
                certification_status="MDP Data Certified",
                summary="Daily snapshot of key business metrics and trends.",
            ),
            ReportMetadata(
                report_id=R_INVENTORY,
                certification_status="Business Domain User Certified",
            ),
            ReportMetadata(report_id=R_CUSTOMER, certification_status="Third Party"),
            ReportMetadata(report_id=R_OPS, certification_status=None),
        ])

        await session.flush()  # ensure lineage_sources have ids

        session.add_all([
            ReportLineage(report_id=R_SALES, lineage_source_id=crm.id),
            ReportLineage(report_id=R_SALES, lineage_source_id=erp.id),
            ReportLineage(report_id=R_CUSTOMER, lineage_source_id=crm.id),
            ReportLineage(report_id=R_OPS, lineage_source_id=erp.id),
            ReportLineage(report_id=R_OPS, lineage_source_id=sitewatch.id),
        ])

        # Documents — 3 each on R_SALES, R_INVENTORY, R_CUSTOMER. R_OPS gets none
        # so the empty-state path is exercisable.
        sp = "https://example.sharepoint.com/sites/abi"
        session.add_all([
            # R_SALES
            ReportDocument(
                doc_id=uuid4(), report_id=R_SALES,
                document_name="Sales Dashboard - User Guide.docx",
                sharepoint_url=f"{sp}/finance/sales/user-guide.docx",
                doc_type="docx",
                modified_at=now - timedelta(days=2), synced_at=now,
            ),
            ReportDocument(
                doc_id=uuid4(), report_id=R_SALES,
                document_name="Sales KPI Definitions.pptx",
                sharepoint_url=f"{sp}/finance/sales/kpis.pptx",
                doc_type="pptx",
                modified_at=now - timedelta(days=10), synced_at=now,
            ),
            ReportDocument(
                doc_id=uuid4(), report_id=R_SALES,
                document_name="Q1 Sales Targets.xlsx",
                sharepoint_url=f"{sp}/finance/sales/q1-targets.xlsx",
                doc_type="xlsx",
                modified_at=now - timedelta(hours=6), synced_at=now,
            ),
            # R_INVENTORY
            ReportDocument(
                doc_id=uuid4(), report_id=R_INVENTORY,
                document_name="Inventory Methodology.pdf",
                sharepoint_url=f"{sp}/finance/inventory/method.pdf",
                doc_type="pdf",
                modified_at=now - timedelta(days=4), synced_at=now,
            ),
            ReportDocument(
                doc_id=uuid4(), report_id=R_INVENTORY,
                document_name="Inventory FAQ.docx",
                sharepoint_url=f"{sp}/finance/inventory/faq.docx",
                doc_type="docx",
                modified_at=now - timedelta(days=18), synced_at=now,
            ),
            ReportDocument(
                doc_id=uuid4(), report_id=R_INVENTORY,
                document_name="Stock Reconciliation Walkthrough.pptx",
                sharepoint_url=f"{sp}/finance/inventory/walkthrough.pptx",
                doc_type="pptx",
                modified_at=now - timedelta(days=1), synced_at=now,
            ),
            # R_CUSTOMER
            ReportDocument(
                doc_id=uuid4(), report_id=R_CUSTOMER,
                document_name="Customer Segmentation Methodology.docx",
                sharepoint_url=f"{sp}/crm/customer-insights/segmentation.docx",
                doc_type="docx",
                modified_at=now - timedelta(days=7), synced_at=now,
            ),
            ReportDocument(
                doc_id=uuid4(), report_id=R_CUSTOMER,
                document_name="Account Manager Onboarding.pptx",
                sharepoint_url=f"{sp}/crm/customer-insights/onboarding.pptx",
                doc_type="pptx",
                modified_at=now - timedelta(days=21), synced_at=now,
            ),
            ReportDocument(
                doc_id=uuid4(), report_id=R_CUSTOMER,
                document_name="CRM Data Dictionary.pdf",
                sharepoint_url=f"{sp}/crm/customer-insights/data-dictionary.pdf",
                doc_type="pdf",
                modified_at=now - timedelta(days=14), synced_at=now,
            ),
            # R_OPS — intentionally zero docs (empty-state path).
        ])

        # MDP status log
        session.add(MdpStatusLog(
            session_name="Funky Monkey",
            session_status="Successful",
            is_operational=True,
            built_at=datetime(2026, 4, 27, 23, 30, tzinfo=timezone.utc),
        ))

        await session.commit()

    await engine.dispose()
    print("Seeded dev.db successfully.")


if __name__ == "__main__":
    asyncio.run(seed())
