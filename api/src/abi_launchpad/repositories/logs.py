from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import LogEventDaily


async def insert_log_event(
    session: AsyncSession,
    *,
    event_at: datetime,
    event_type: str,
    user_email: str,
    user_display_name: str,
    workspace_id: UUID | None,
    report_id: UUID | None,
    source_page: str | None,
) -> None:
    """Insert a log event using raw SQL.

    Fabric SQL Warehouse does not support OUTPUT INSERTED or scope_identity(),
    so ORM-level session.add() fails on INSERT into IDENTITY tables.
    Raw text() INSERT avoids fetching the generated key entirely.
    """
    await session.execute(
        text(
            "INSERT INTO log_events_daily "
            "(event_at, event_type, user_email, user_display_name, workspace_id, report_id, source_page) "
            "VALUES (:event_at, :event_type, :user_email, :user_display_name, :workspace_id, :report_id, :source_page)"
        ),
        {
            "event_at": event_at,
            "event_type": event_type,
            "user_email": user_email,
            "user_display_name": user_display_name,
            "workspace_id": str(workspace_id) if workspace_id else None,
            "report_id": str(report_id) if report_id else None,
            "source_page": source_page,
        },
    )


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
