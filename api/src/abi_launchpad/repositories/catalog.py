from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import CatalogSync, DomainMetadata


async def list_approved_reports(session: AsyncSession) -> list[CatalogSync]:
    stmt = (
        select(CatalogSync)
        .join(DomainMetadata, DomainMetadata.workspace_id == CatalogSync.workspace_id)
        .where(DomainMetadata.approved.is_(True))
        .order_by(CatalogSync.workspace_name, CatalogSync.report_name)
    )
    return list((await session.execute(stmt)).scalars().all())
