from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.dependencies import get_session
from abi_launchpad.models import MdpStatusLog

router = APIRouter(prefix="/api/mdp", tags=["mdp"])


class MdpStatusResponse(BaseModel):
    is_operational: bool
    session_name: str
    session_status: str  # Successful | Warning
    built_at: str  # ISO-8601


@router.get("/status", response_model=MdpStatusResponse | None)
async def mdp_status(
    _user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> MdpStatusResponse | None:
    row = (
        await session.execute(
            select(MdpStatusLog).order_by(MdpStatusLog.built_at.desc()).limit(1)
        )
    ).scalar_one_or_none()
    if row is None:
        return None
    return MdpStatusResponse(
        is_operational=row.is_operational,
        session_name=row.session_name,
        session_status=row.session_status,
        built_at=row.built_at.isoformat(),
    )
