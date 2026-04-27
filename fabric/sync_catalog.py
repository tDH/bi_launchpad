from datetime import datetime
from typing import Any
from uuid import UUID


def build_upsert_rows(
    fabric_response: dict[str, Any],
    approved_workspace_ids: set[UUID],
    *,
    now: datetime,
) -> list[dict[str, Any]]:
    """Flatten the Fabric REST response into rows ready for `catalog_sync`.
    Skips unapproved workspaces and workspaces without a published Power BI App."""
    rows: list[dict[str, Any]] = []
    for ws in fabric_response.get("workspaces", []):
        ws_id = UUID(ws["id"])
        if ws_id not in approved_workspace_ids:
            continue
        if not ws.get("app_id") or not ws.get("app_url"):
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


def fetch_fabric_catalog(access_token: str) -> dict[str, Any]:
    """Live call to the Fabric REST API. Stub the actual endpoint paths to your tenant.

    The minimum needed:
      - GET /v1/workspaces
      - GET /v1/workspaces/{id}/items?type=Report
      - GET /v1/workspaces/{id}/apps
      - For each report: most recent refresh status

    Returns the bag-of-workspaces shape consumed by `build_upsert_rows`.
    """
    raise NotImplementedError(
        "Fill in once you have a confirmed list of Fabric REST endpoints for your tenant. "
        "Until then, run sync end-to-end against a hand-crafted JSON fixture."
    )


def upsert_catalog_sync(rows: list[dict[str, Any]], conn_str: str) -> None:
    """Replace-all strategy: simplest correct nightly behaviour."""
    import pyodbc  # type: ignore[import]

    with pyodbc.connect(conn_str) as cn:
        cur = cn.cursor()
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
