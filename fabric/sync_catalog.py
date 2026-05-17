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


def fetch_fabric_catalog(
    access_token: str,
    app_ids: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Live call to the Fabric REST and Power BI REST APIs.

    app_ids: optional mapping of workspace_id (lowercase UUID string) → Power BI
    App ID.  When provided, app_url and report_url are built as app deep-links.
    Obtain this mapping by calling load_app_ids() before this function.

    Returns the bag-of-workspaces shape consumed by `build_upsert_rows`:

        {
          "workspaces": [
            {
              "id": "<uuid>",
              "name": "<workspace name>",
              "app_url": "<app home URL>",
              "reports": [
                {
                  "id": "<report id>",
                  "name": "<report name>",
                  "report_url": "<report URL>",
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
    _app_ids: dict[str, str] = app_ids or {}
    raw_workspaces = _client.list_workspaces(access_token)
    workspaces: list[dict[str, Any]] = []

    for ws in raw_workspaces:
        workspace_id: str = ws["id"]
        app_id: str | None = _app_ids.get(workspace_id.lower())

        app_url: str = _client.build_app_url(workspace_id, app_id)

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

            # Fabric REST items API does not expose webUrl — construct from IDs.
            report_url: str = _client.build_report_url(workspace_id, report_id, app_id)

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


def load_app_ids(conn_str: str) -> dict[str, str]:
    """Read workspace_id → app_id mappings from domain_metadata.

    Returns only rows where app_id is non-NULL.
    conn_str must be a plain pyodbc connection string (not a SQLAlchemy URL).
    Call this before fetch_fabric_catalog and pass the result as app_ids.
    """
    import pyodbc  # type: ignore[import]

    result: dict[str, str] = {}
    with pyodbc.connect(conn_str, autocommit=True) as cn:
        cur = cn.cursor()
        cur.execute(
            "SELECT workspace_id, app_id FROM domain_metadata WHERE app_id IS NOT NULL"
        )
        for row in cur.fetchall():
            ws_id = str(row[0]).lower().strip("{}")
            result[ws_id] = str(row[1])
    return result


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
