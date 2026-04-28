from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.dependencies import get_session
from abi_launchpad.repositories.domain import get_domain

router = APIRouter(prefix="/api/domain", tags=["domain"])


class LineageOut(BaseModel):
    name: str
    icon_url: str | None


class VideoOut(BaseModel):
    id: int
    title: str
    embed_url: str


class ReportOut(BaseModel):
    report_id: str
    report_name: str
    report_url: str
    last_refresh_at: str | None
    last_refresh_status: str
    summary: str | None
    documentation_url: str | None
    certification_status: str | None
    lineage: list[LineageOut]
    videos: list[VideoOut]


class DomainResponse(BaseModel):
    workspace_id: str
    workspace_name: str
    summary: str | None
    banner_image_url: str | None
    docs_url: str | None
    app_url: str
    reports: list[ReportOut]


@router.get("/{workspace_id}", response_model=DomainResponse)
async def get_domain_page(
    workspace_id: UUID,
    _user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> DomainResponse:
    domain, reports, metadata_by_id, lineage_by_report, videos_by_report = await get_domain(
        session, workspace_id
    )
    if not domain or not reports:
        raise HTTPException(status_code=404, detail="domain not found or not approved")

    workspace_name = reports[0].workspace_name
    app_url = reports[0].app_url

    report_payloads: list[ReportOut] = []
    for r in reports:
        meta = metadata_by_id.get(r.report_id)
        report_payloads.append(
            ReportOut(
                report_id=str(r.report_id),
                report_name=r.report_name,
                report_url=r.report_url,
                last_refresh_at=r.last_refresh_at.isoformat() if r.last_refresh_at else None,
                last_refresh_status=r.last_refresh_status,
                summary=meta.summary if meta else None,
                documentation_url=meta.documentation_url if meta else None,
                certification_status=meta.certification_status if meta else None,
                lineage=[
                    LineageOut(name=s.name, icon_url=s.icon_url)
                    for s in lineage_by_report.get(r.report_id, [])
                ],
                videos=[
                    VideoOut(id=v.id, title=v.title, embed_url=v.embed_url)
                    for v in videos_by_report.get(r.report_id, [])
                ],
            )
        )

    return DomainResponse(
        workspace_id=str(workspace_id),
        workspace_name=workspace_name,
        summary=domain.summary,
        banner_image_url=domain.banner_image_url,
        docs_url=domain.docs_url,
        app_url=app_url,
        reports=report_payloads,
    )
