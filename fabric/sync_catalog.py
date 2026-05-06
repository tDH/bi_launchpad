from datetime import datetime
from typing import Any
from uuid import UUID

import fabric_client as _client


def build_upsert_rows(
    fabric_response: dict[str, Any],
    approved_workspace_ids: set[UUID],
    *,
    now: datetime,
) -> list[dict[str, Any]]:
    """Flatten the Fabric REST response into rows ready for `catalog_sync`.
    Skips unapproved workspaces."""
    rows: list[dict[str, Any]] = []
    for ws in fabric_response.get("workspaces", []):
        ws_id = UUID(ws["id"])
        if ws_id not in approved_workspace_ids:
            continue
        for report in ws.get("reports", []):
            rows.append({
                "report_id": report["id"],
                "workspace_id": str(ws_id),
                "workspace_name": ws["name"],
                "app_url": ws["app_url"],
                "report_name": report["name"],
                "report_url": report["report_url"],
                "last_refresh_at": report.get("last_refresh_at"),
                "last_refresh_status": report.get("last_refresh_status", "Unknown"),
                "synced_at": now.isoformat(),
            })
    return rows


# Mapping from Power BI refresh status strings to the four-value enum the UI uses.
_REFRESH_STATUS_MAP: dict[str, str] = {
    "Completed": "Completed",
    "Failed": "Failed",
    "Disabled": "Unknown",
    "Unknown": "Unknown",
}


def fetch_fabric_catalog(access_token: str) -> dict[str, Any]:
    """Live call to the Fabric REST and Power BI REST APIs.

    Returns the bag-of-workspaces shape consumed by `build_upsert_rows`:

        {
          "workspaces": [
            {
              "id": "<uuid>",
              "name": "<workspace name>",
              "app_id": "<app id or None>",
              "app_url": "<app home URL or None>",
              "reports": [
                {
                  "id": "<report id>",
                  "name": "<report name>",
                  "report_url": "<direct report URL>",
                  "last_refresh_at": "<ISO8601 or None>",
                  "last_refresh_status": "Completed|Failed|Unknown",
                },
                ...
              ],
            },
            ...
          ]
        }
    """
    raw_workspaces = _client.list_workspaces(access_token)
    workspaces: list[dict[str, Any]] = []

    for ws in raw_workspaces:
        workspace_id: str = ws["id"]

        app_url: str = _client.get_workspace_app_url(workspace_id)

        raw_reports = _client.list_reports(access_token, workspace_id)
        reports: list[dict[str, Any]] = []

        for rpt in raw_reports:
            report_id: str = rpt["id"]
            dataset_id: str | None = rpt.get("datasetId")

            last_refresh_at: str | None = None
            last_refresh_status: str = "Unknown"

            if dataset_id:
                refresh = _client.get_latest_refresh(access_token, workspace_id, dataset_id)
                if refresh:
                    last_refresh_at = refresh.get("endTime")
                    raw_status: str = refresh.get("status", "Unknown")
                    last_refresh_status = _REFRESH_STATUS_MAP.get(raw_status, "Unknown")

            # The Power BI REST report object exposes a webUrl field.
            report_url: str = rpt.get("webUrl", "")

            reports.append({
                "id": report_id,
                "name": rpt["displayName"],
                "report_url": report_url,
                "last_refresh_at": last_refresh_at,
                "last_refresh_status": last_refresh_status,
            })

        workspaces.append({
            "id": workspace_id,
            "name": ws.get("displayName", ""),
            "app_url": app_url,
            "reports": reports,
        })

    return {"workspaces": workspaces}


def upsert_catalog_sync(rows: list[dict[str, Any]], conn_str: str) -> None:
    """Replace-all strategy: simplest correct nightly behaviour.

    DELETE and INSERT run inside a single explicit transaction so a partial
    failure (e.g. mid-executemany network drop) does not leave an empty catalog.
    """
    import pyodbc  # type: ignore[import]

    with pyodbc.connect(conn_str, autocommit=False) as cn:
        cur = cn.cursor()
        try:
            cur.execute("DELETE FROM catalog_sync;")
            cur.executemany(
                """INSERT INTO catalog_sync
                   (report_id, workspace_id, workspace_name, app_url, report_name, report_url,
                    last_refresh_at, last_refresh_status, synced_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (
                        r["report_id"], r["workspace_id"], r["workspace_name"], r["app_url"],
                        r["report_name"], r["report_url"], r["last_refresh_at"],
                        r["last_refresh_status"], r["synced_at"],
                    )
                    for r in rows
                ],
            )
            cn.commit()
        except Exception:
            cn.rollback()
            raise
