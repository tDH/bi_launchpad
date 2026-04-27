from datetime import datetime, timezone
from uuid import uuid4

from fabric.sync_catalog import build_upsert_rows


def test_build_upsert_rows_filters_unapproved_and_published_only():
    approved_workspace_ids = {uuid4()}
    fabric_response = {
        "workspaces": [
            {
                "id": str(next(iter(approved_workspace_ids))),
                "name": "Sales",
                "app_id": "app-1",
                "app_url": "https://app/sales",
                "reports": [
                    {
                        "id": "r1", "name": "Pipeline",
                        "report_url": "https://app/sales/pipeline",
                        "last_refresh_at": "2026-04-26T06:00:00Z",
                        "last_refresh_status": "Completed",
                    }
                ],
            },
            # Workspace not in approved set: must be skipped.
            {
                "id": str(uuid4()), "name": "Hidden",
                "app_id": "app-2", "app_url": "https://app/hidden",
                "reports": [
                    {"id": "r2", "name": "Should not appear",
                     "report_url": "x", "last_refresh_at": None,
                     "last_refresh_status": "Unknown"}
                ],
            },
            # Workspace in approved set but no published app.
            {
                "id": str(next(iter(approved_workspace_ids))),
                "name": "OrphanWS", "app_id": None, "app_url": None,
                "reports": [
                    {"id": "r3", "name": "No app skipped",
                     "report_url": "x", "last_refresh_at": None,
                     "last_refresh_status": "Unknown"}
                ],
            },
        ],
    }

    rows = build_upsert_rows(fabric_response, approved_workspace_ids,
                             now=datetime(2026, 4, 26, tzinfo=timezone.utc))

    names = {r["report_name"] for r in rows}
    assert names == {"Pipeline"}
