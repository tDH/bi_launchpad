from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from abi_launchpad.models import (
    CatalogSync,
    DomainMetadata,
    LineageSource,
    ReportLineage,
    ReportMetadata,
    ReportVideo,
)


async def get_domain(
    session: AsyncSession, workspace_id: UUID
) -> tuple[DomainMetadata | None, list[CatalogSync], dict, dict, dict]:
    """Return (domain_metadata, reports, report_metadata_by_id, lineage_by_report,
    videos_by_report)."""
    domain = await session.get(DomainMetadata, workspace_id)
    if not domain or not domain.approved:
        return None, [], {}, {}, {}

    reports = list(
        (
            await session.execute(
                select(CatalogSync)
                .where(CatalogSync.workspace_id == workspace_id)
                .order_by(CatalogSync.report_name)
            )
        ).scalars().all()
    )
    report_ids = [r.report_id for r in reports]

    metadata_rows = list(
        (
            await session.execute(
                select(ReportMetadata).where(ReportMetadata.report_id.in_(report_ids))
            )
        ).scalars().all()
    )
    metadata_by_id = {m.report_id: m for m in metadata_rows}

    lineage_rows = list(
        (
            await session.execute(
                select(ReportLineage, LineageSource)
                .join(LineageSource, LineageSource.id == ReportLineage.lineage_source_id)
                .where(ReportLineage.report_id.in_(report_ids))
                .order_by(LineageSource.display_order)
            )
        ).all()
    )
    lineage_by_report: dict[UUID, list[LineageSource]] = {}
    for _link, source in lineage_rows:
        lineage_by_report.setdefault(_link.report_id, []).append(source)

    video_rows = list(
        (
            await session.execute(
                select(ReportVideo)
                .where(ReportVideo.report_id.in_(report_ids))
                .order_by(ReportVideo.display_order)
            )
        ).scalars().all()
    )
    videos_by_report: dict[UUID, list[ReportVideo]] = {}
    for v in video_rows:
        videos_by_report.setdefault(v.report_id, []).append(v)

    return domain, reports, metadata_by_id, lineage_by_report, videos_by_report
