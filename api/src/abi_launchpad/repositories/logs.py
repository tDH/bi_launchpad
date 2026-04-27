from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import LogEventDaily


async def top_reports_for_user(
    session: AsyncSession, user_email: str, days: int = 14, limit: int = 10
) -> list[tuple[UUID, int]]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    stmt = (
        select(LogEventDaily.report_id, func.count().label("launches"))
        .where(
            LogEventDaily.user_email == user_email,
            LogEventDaily.event_type == "launch_click",
            LogEventDaily.event_at >= cutoff,
            LogEventDaily.report_id.is_not(None),
        )
        .group_by(LogEventDaily.report_id)
        .order_by(func.count().desc())
        .limit(limit)
    )
    return [(row[0], row[1]) for row in (await session.execute(stmt)).all()]
