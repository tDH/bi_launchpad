from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.dependencies import get_session
from abi_launchpad.repositories.logs import top_reports_for_user

router = APIRouter(prefix="/api/me", tags=["me"])


@router.get("")
def whoami(user: CurrentUser = Depends(current_user)) -> dict[str, str]:
    return {"email": user.email, "display_name": user.display_name}


class TopReport(BaseModel):
    report_id: str
    launches: int


class Top10Response(BaseModel):
    reports: list[TopReport]


@router.get("/top10", response_model=Top10Response)
async def top10(
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> Top10Response:
    rows = await top_reports_for_user(session, user.email)
    return Top10Response(
        reports=[TopReport(report_id=str(rid), launches=count) for rid, count in rows]
    )
