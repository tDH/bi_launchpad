"""Thin HTTP client over the Fabric REST and Power BI REST APIs.

Uses httpx.Client (sync) — the notebook runtime is synchronous.

Endpoints used:
  Fabric REST:   https://api.fabric.microsoft.com/v1/
  Power BI REST: https://api.powerbi.com/v1.0/myorg/

All functions are pure: no global state, no side effects beyond HTTP calls.
"""

from __future__ import annotations

import time
from typing import Any

import httpx

_FABRIC_BASE = "https://api.fabric.microsoft.com/v1"
_PBI_BASE = "https://api.powerbi.com/v1.0/myorg"

# Default timeout in seconds for each individual HTTP call.
_TIMEOUT = 30.0


def _get(client: httpx.Client, url: str, params: dict[str, Any] | None = None) -> Any:
    """GET with one retry on 429, honouring Retry-After."""
    resp = client.get(url, params=params, timeout=_TIMEOUT)
    if resp.status_code == 429:
        retry_after = int(resp.headers.get("Retry-After", "10"))
        time.sleep(retry_after)
        resp = client.get(url, params=params, timeout=_TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def list_workspaces(token: str) -> list[dict[str, Any]]:
    """Return all workspaces visible to the token holder."""
    headers = {"Authorization": f"Bearer {token}"}
    with httpx.Client(headers=headers) as client:
        data = _get(client, f"{_FABRIC_BASE}/workspaces")
    return data.get("value", [])


def list_reports(token: str, workspace_id: str) -> list[dict[str, Any]]:
    """Return all Report items in a workspace, following continuationToken pagination."""
    headers = {"Authorization": f"Bearer {token}"}
    reports: list[dict[str, Any]] = []
    url = f"{_FABRIC_BASE}/workspaces/{workspace_id}/items"
    params: dict[str, Any] = {"type": "Report"}

    with httpx.Client(headers=headers) as client:
        while True:
            data = _get(client, url, params=params)
            reports.extend(data.get("value", []))
            continuation = data.get("continuationToken")
            if not continuation:
                break
            # The continuation token is passed as a query param on the same URL.
            params = {"continuationToken": continuation}

    return reports


def build_app_url(workspace_id: str, app_id: str | None = None) -> str:
    """Return the Power BI App home URL for a workspace.

    If app_id is provided, uses the /groups/me/apps/{app_id} pattern which
    Power BI resolves correctly regardless of the underlying workspace ID.
    Falls back to the workspace list page when app_id is not yet known.
    """
    if app_id:
        return f"https://app.powerbi.com/groups/me/apps/{app_id}"
    return f"https://app.powerbi.com/groups/{workspace_id}/list"


def build_report_url(workspace_id: str, report_id: str, app_id: str | None = None) -> str:
    """Return the direct URL for a specific report.

    If app_id is provided, links through the published app using the
    /groups/me/apps/{app_id}/reports/{report_id} pattern.
    Falls back to the direct workspace report URL when app_id is not known.
    """
    if app_id:
        return f"https://app.powerbi.com/groups/me/apps/{app_id}/reports/{report_id}"
    return f"https://app.powerbi.com/groups/{workspace_id}/reports/{report_id}"


def get_latest_refresh(
    token: str, workspace_id: str, dataset_id: str
) -> dict[str, Any] | None:
    """Return the most-recent refresh entry for a dataset, or None.

    Uses the Power BI REST API. Returns None if the dataset has no refresh history
    or if the workspace/dataset combination returns 404.
    """
    headers = {"Authorization": f"Bearer {token}"}
    url = f"{_PBI_BASE}/groups/{workspace_id}/datasets/{dataset_id}/refreshes"
    try:
        with httpx.Client(headers=headers) as client:
            data = _get(client, url, params={"$top": "1"})
        entries = data.get("value", [])
        return entries[0] if entries else None
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            return None
        raise
