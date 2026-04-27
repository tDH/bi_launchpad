from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.dependencies import get_session
from abi_launchpad.limits import limiter
from abi_launchpad.models import LogEventDaily

router = APIRouter(prefix="/api/log", tags=["log"])


class HomeViewIn(BaseModel):
    source_page: str = "home"


@router.post("/home-view", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("60/minute")
async def log_home_view(
    request: Request,
    payload: HomeViewIn,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> None:
    session.add(
        LogEventDaily(
            event_at=datetime.now(timezone.utc),
            event_type="home_view",
            user_email=user.email,
            user_display_name=user.display_name,
            workspace_id=None,
            report_id=None,
            source_page=payload.source_page,
        )
    )
    await session.commit()
