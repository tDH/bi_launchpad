from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.dependencies import get_session
from abi_launchpad.models import ReportMetadata
from abi_launchpad.repositories.catalog import list_approved_reports

router = APIRouter(prefix="/api/catalog", tags=["catalog"])


class CatalogReport(BaseModel):
    report_id: str
    report_name: str
    workspace_id: str
    workspace_name: str
    certification_status: str | None


class CatalogResponse(BaseModel):
    reports: list[CatalogReport]


@router.get("", response_model=CatalogResponse)
async def get_catalog(
    _user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> CatalogResponse:
    rows = await list_approved_reports(session)
    report_ids = [r.report_id for r in rows]

    meta_rows = list(
        (
            await session.execute(
                select(ReportMetadata).where(ReportMetadata.report_id.in_(report_ids))
            )
        ).scalars().all()
    )
    cert_by_id = {m.report_id: m.certification_status for m in meta_rows}

    return CatalogResponse(
        reports=[
            CatalogReport(
                report_id=str(r.report_id),
                report_name=r.report_name,
                workspace_id=str(r.workspace_id),
                workspace_name=r.workspace_name,
                certification_status=cert_by_id.get(r.report_id),
            )
            for r in rows
        ]
    )
