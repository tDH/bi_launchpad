from datetime import datetime, timedelta, timezone
from uuid import uuid4

from abi_launchpad.models import LogEventDaily


async def test_top10_returns_sorted_recent_launches(authed_client_with_db, test_session):
    user_email = "me@example.com"  # matches conftest fake user
    other_email = "other@example.com"

    report_a = uuid4()
    report_b = uuid4()
    report_c = uuid4()
    ws = uuid4()
    now = datetime.now(timezone.utc)
    old = now - timedelta(days=30)

    test_session.add_all([
        # authed user: 5 launches on A, 3 on B, 1 on C
        *[LogEventDaily(event_at=now, event_type="launch_click",
                        user_email=user_email, user_display_name="Test",
                        workspace_id=ws, report_id=report_a) for _ in range(5)],
        *[LogEventDaily(event_at=now, event_type="launch_click",
                        user_email=user_email, user_display_name="Test",
                        workspace_id=ws, report_id=report_b) for _ in range(3)],
        LogEventDaily(event_at=now, event_type="launch_click",
                      user_email=user_email, user_display_name="Test",
                      workspace_id=ws, report_id=report_c),
        # 30 days ago — must be excluded (outside 14-day window)
        LogEventDaily(event_at=old, event_type="launch_click",
                      user_email=user_email, user_display_name="Test",
                      workspace_id=ws, report_id=report_a),
        # other user's launches — must not appear
        LogEventDaily(event_at=now, event_type="launch_click",
                      user_email=other_email, user_display_name="Other",
                      workspace_id=ws, report_id=report_a),
    ])
    await test_session.commit()

    resp = authed_client_with_db.get("/api/me/top10")
    assert resp.status_code == 200
    body = resp.json()
    reports = body["reports"]
    assert len(reports) == 3
    ids = [r["report_id"] for r in reports]
    assert ids == [str(report_a), str(report_b), str(report_c)]
    launches = [r["launches"] for r in reports]
    assert launches == [5, 3, 1]
