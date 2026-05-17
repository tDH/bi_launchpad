from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.dependencies import get_session
from abi_launchpad.models import CatalogSync, DomainMetadata
from abi_launchpad.repositories.logs import insert_log_event

router = APIRouter(prefix="/api/launch", tags=["launch"])


@router.get("/{report_id}")
async def launch_report(
    report_id: UUID,
    source: str = "catalog",
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> RedirectResponse:
    stmt = (
        select(CatalogSync)
        .join(DomainMetadata, DomainMetadata.workspace_id == CatalogSync.workspace_id)
        .where(CatalogSync.report_id == report_id, DomainMetadata.approved == True)
    )
    report = (await session.execute(stmt)).scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=404, detail="report not found or not approved")

    await insert_log_event(
        session,
        event_at=datetime.now(timezone.utc),
        event_type="launch_click",
        user_email=user.email,
        user_display_name=user.display_name,
        workspace_id=report.workspace_id,
        report_id=report.report_id,
        source_page=source,
    )
    await session.commit()

    # report_url is empty for rows synced before app_id was populated;
    # fall back to the app home page rather than returning a 500.
    url = report.report_url or report.app_url
    return RedirectResponse(url, status_code=302)
