from datetime import datetime, timedelta

from sqlalchemy import case, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import LogEventArchive, LogEventDaily


async def roll_up_week(session: AsyncSession, *, week_start: datetime) -> int:
    """Aggregate the week starting `week_start` into LogEventArchive, then hard-delete
    the rolled rows from LogEventDaily. Returns number of archive rows written."""
    week_end = week_start + timedelta(days=7)

    agg_stmt = (
        select(
            LogEventDaily.user_email,
            LogEventDaily.workspace_id,
            func.sum(case((LogEventDaily.event_type == "home_view", 1), else_=0)).label("hv"),
            func.sum(case((LogEventDaily.event_type == "launch_click", 1), else_=0)).label("lc"),
            func.min(LogEventDaily.event_at).label("first_seen"),
            func.max(LogEventDaily.event_at).label("last_seen"),
        )
        .where(LogEventDaily.event_at >= week_start, LogEventDaily.event_at < week_end)
        .group_by(LogEventDaily.user_email, LogEventDaily.workspace_id)
    )
    rows = (await session.execute(agg_stmt)).all()

    for r in rows:
        session.add(
            LogEventArchive(
                user_email=r.user_email,
                workspace_id=r.workspace_id,
                week_start_date=week_start,
                home_view_count=int(r.hv or 0),
                launch_count=int(r.lc or 0),
                first_seen_at=r.first_seen,
                last_seen_at=r.last_seen,
            )
        )

    await session.execute(
        delete(LogEventDaily).where(
            LogEventDaily.event_at >= week_start, LogEventDaily.event_at < week_end
        )
    )
    await session.commit()
    return len(rows)
