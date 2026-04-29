from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import CatalogSync, DomainMetadata, ReportDocument


async def list_documents(
    session: AsyncSession,
    report_id: UUID | None = None,
) -> list[tuple[ReportDocument, CatalogSync]]:
    stmt = (
        select(ReportDocument, CatalogSync)
        .join(CatalogSync, CatalogSync.report_id == ReportDocument.report_id)
        .join(DomainMetadata, DomainMetadata.workspace_id == CatalogSync.workspace_id)
        .where(DomainMetadata.approved.is_(True))
        .order_by(ReportDocument.modified_at.desc())
    )
    if report_id is not None:
        stmt = stmt.where(ReportDocument.report_id == report_id)
    return list((await session.execute(stmt)).all())
