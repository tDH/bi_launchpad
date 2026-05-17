from datetime import datetime, timezone
from uuid import UUID, uuid4

import httpx
import pytest
import respx

import fabric_client as fc
from fabric.sync_catalog import build_upsert_rows, fetch_fabric_catalog


def test_build_upsert_rows_filters_unapproved_and_published_only():
    approved_workspace_ids = {uuid4()}
    fabric_response = {
        "workspaces": [
            {
                "id": str(next(iter(approved_workspace_ids))),
                "name": "Sales",
                "app_url": "https://app.powerbi.com/groups/ws1/list",
                "reports": [
                    {
                        "id": "r1", "name": "Pipeline",
                        "report_url": "https://app.powerbi.com/sales/pipeline",
                        "last_refresh_at": "2026-04-26T06:00:00Z",
                        "last_refresh_status": "Completed",
                    }
                ],
            },
            # Workspace not in approved set: must be skipped.
            {
                "id": str(uuid4()), "name": "Hidden",
                "app_url": "https://app.powerbi.com/groups/ws2/list",
                "reports": [
                    {"id": "r2", "name": "Should not appear",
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


# ---------------------------------------------------------------------------
# Integration test: fetch_fabric_catalog over a fully-mocked HTTP layer
# ---------------------------------------------------------------------------

_WS_ID = "aaaaaaaa-0000-0000-0000-000000000001"
_RPT_ID = "bbbbbbbb-0000-0000-0000-000000000002"
_DS_ID = "cccccccc-0000-0000-0000-000000000003"
_TOKEN = "smoke-token"


@respx.mock
def test_fetch_fabric_catalog_end_to_end():
    """Full mock of Fabric/Power BI REST calls; verifies the assembled dict
    matches the shape expected by build_upsert_rows."""

    # 1. List workspaces
    respx.get(f"{fc._FABRIC_BASE}/workspaces").mock(
        return_value=httpx.Response(200, json={"value": [
            {"id": _WS_ID, "displayName": "Finance"},
        ]})
    )

    # 2. List reports in the workspace
    respx.get(f"{fc._FABRIC_BASE}/workspaces/{_WS_ID}/items").mock(
        return_value=httpx.Response(200, json={"value": [
            {
                "id": _RPT_ID,
                "displayName": "P&L Report",
                "datasetId": _DS_ID,
            }
        ]})
    )

    # 3. Get latest refresh for the dataset
    respx.get(f"{fc._PBI_BASE}/groups/{_WS_ID}/datasets/{_DS_ID}/refreshes").mock(
        return_value=httpx.Response(200, json={"value": [
            {"status": "Completed", "endTime": "2026-05-01T06:00:00Z"},
        ]})
    )

    catalog = fetch_fabric_catalog(_TOKEN)

    assert len(catalog["workspaces"]) == 1
    ws = catalog["workspaces"][0]
    assert ws["id"] == _WS_ID
    assert ws["name"] == "Finance"
    # No app_id: falls back to workspace list URL
    assert ws["app_url"] == f"https://app.powerbi.com/groups/{_WS_ID}/list"
    assert len(ws["reports"]) == 1

    rpt = ws["reports"][0]
    assert rpt["id"] == _RPT_ID
    assert rpt["name"] == "P&L Report"
    assert rpt["last_refresh_status"] == "Completed"
    assert rpt["last_refresh_at"] == "2026-05-01T06:00:00Z"
    # No app_id: report_url is constructed from workspace + report IDs
    assert rpt["report_url"] == f"https://app.powerbi.com/groups/{_WS_ID}/reports/{_RPT_ID}"


@respx.mock
def test_fetch_fabric_catalog_empty_workspace_included():
    """Workspaces with no reports are still included (app URL is always deterministic)."""
    respx.get(f"{fc._FABRIC_BASE}/workspaces").mock(
        return_value=httpx.Response(200, json={"value": [
            {"id": _WS_ID, "displayName": "Empty WS"},
        ]})
    )
    respx.get(f"{fc._FABRIC_BASE}/workspaces/{_WS_ID}/items").mock(
        return_value=httpx.Response(200, json={"value": []})
    )
    catalog = fetch_fabric_catalog(_TOKEN)
    assert len(catalog["workspaces"]) == 1
    assert catalog["workspaces"][0]["reports"] == []


@respx.mock
def test_fetch_fabric_catalog_unknown_refresh_status():
    """Unrecognised Power BI refresh status strings map to 'Unknown'."""
    respx.get(f"{fc._FABRIC_BASE}/workspaces").mock(
        return_value=httpx.Response(200, json={"value": [
            {"id": _WS_ID, "displayName": "Ops"},
        ]})
    )
    respx.get(f"{fc._FABRIC_BASE}/workspaces/{_WS_ID}/items").mock(
        return_value=httpx.Response(200, json={"value": [
            {"id": _RPT_ID, "displayName": "Ops Dash", "datasetId": _DS_ID}
        ]})
    )
    respx.get(f"{fc._PBI_BASE}/groups/{_WS_ID}/datasets/{_DS_ID}/refreshes").mock(
        return_value=httpx.Response(200, json={"value": [
            {"status": "SomeNewStatus", "endTime": "2026-05-01T06:00:00Z"},
        ]})
    )
    catalog = fetch_fabric_catalog(_TOKEN)
    assert catalog["workspaces"][0]["reports"][0]["last_refresh_status"] == "Unknown"


_APP_ID = "52839a2b-dbb6-42a8-a403-c66594510c6c"


@respx.mock
def test_fetch_fabric_catalog_with_app_ids_builds_app_deep_links():
    """When app_ids are supplied, app_url and report_url use the app deep-link."""
    respx.get(f"{fc._FABRIC_BASE}/workspaces").mock(
        return_value=httpx.Response(200, json={"value": [
            {"id": _WS_ID, "displayName": "Finance"},
        ]})
    )
    respx.get(f"{fc._FABRIC_BASE}/workspaces/{_WS_ID}/items").mock(
        return_value=httpx.Response(200, json={"value": [
            {"id": _RPT_ID, "displayName": "P&L", "datasetId": None}
        ]})
    )

    catalog = fetch_fabric_catalog(_TOKEN, app_ids={_WS_ID.lower(): _APP_ID})

    ws = catalog["workspaces"][0]
    assert ws["app_url"] == f"https://app.powerbi.com/groups/me/apps/{_APP_ID}"
    rpt = ws["reports"][0]
    assert rpt["report_url"] == (
        f"https://app.powerbi.com/groups/me/apps/{_APP_ID}/reports/{_RPT_ID}"
    )
