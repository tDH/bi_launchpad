from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select

from abi_launchpad.jobs.rollup import roll_up_week
from abi_launchpad.models import LogEventArchive, LogEventDaily


async def test_rollup_aggregates_and_clears(test_session):
    ws = uuid4()
    monday = datetime(2026, 4, 20, tzinfo=timezone.utc)  # week start
    test_session.add_all([
        LogEventDaily(event_at=monday + timedelta(hours=1), event_type="home_view",
                      user_email="a@x", user_display_name="A"),
        LogEventDaily(event_at=monday + timedelta(hours=2), event_type="launch_click",
                      user_email="a@x", user_display_name="A", workspace_id=ws),
        LogEventDaily(event_at=monday + timedelta(hours=3), event_type="launch_click",
                      user_email="a@x", user_display_name="A", workspace_id=ws),
    ])
    await test_session.commit()

    n_archived = await roll_up_week(test_session, week_start=monday)

    archive = list((await test_session.execute(
        __import__("sqlalchemy").select(LogEventArchive)
    )).scalars().all())
    daily = list((await test_session.execute(
        __import__("sqlalchemy").select(LogEventDaily)
    )).scalars().all())

    assert n_archived >= 2  # one per (user, workspace) — home_view has NULL workspace
    assert daily == []
    assert any(a.launch_count == 2 for a in archive)
