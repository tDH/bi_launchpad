"""Tests for fabric_client.py — all HTTP is mocked with respx."""

from __future__ import annotations

import pytest
import respx
import httpx

import fabric_client as fc


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

TOKEN = "test-token"
_AUTH_HEADER = {"Authorization": f"Bearer {TOKEN}"}


# ---------------------------------------------------------------------------
# list_workspaces
# ---------------------------------------------------------------------------

@respx.mock
def test_list_workspaces_returns_value():
    respx.get(f"{fc._FABRIC_BASE}/workspaces").mock(
        return_value=httpx.Response(200, json={"value": [{"id": "ws1", "displayName": "Sales"}]})
    )
    result = fc.list_workspaces(TOKEN)
    assert result == [{"id": "ws1", "displayName": "Sales"}]


@respx.mock
def test_list_workspaces_empty_value():
    respx.get(f"{fc._FABRIC_BASE}/workspaces").mock(
        return_value=httpx.Response(200, json={"value": []})
    )
    assert fc.list_workspaces(TOKEN) == []


# ---------------------------------------------------------------------------
# list_reports — pagination via continuationToken
# ---------------------------------------------------------------------------

@respx.mock
def test_list_reports_single_page():
    respx.get(f"{fc._FABRIC_BASE}/workspaces/ws1/items").mock(
        return_value=httpx.Response(200, json={"value": [{"id": "r1", "displayName": "Report 1"}]})
    )
    result = fc.list_reports(TOKEN, "ws1")
    assert len(result) == 1
    assert result[0]["id"] == "r1"


@respx.mock
def test_list_reports_follows_continuation_token():
    page1_url = f"{fc._FABRIC_BASE}/workspaces/ws1/items"
    route = respx.get(page1_url)
    # First call returns a continuationToken; second call returns the final page.
    route.side_effect = [
        httpx.Response(200, json={
            "value": [{"id": "r1", "displayName": "Report 1"}],
            "continuationToken": "tok123",
        }),
        httpx.Response(200, json={
            "value": [{"id": "r2", "displayName": "Report 2"}],
        }),
    ]
    result = fc.list_reports(TOKEN, "ws1")
    ids = [r["id"] for r in result]
    assert ids == ["r1", "r2"]
    assert route.call_count == 2


# ---------------------------------------------------------------------------
# 429 retry — one retry honouring Retry-After
# ---------------------------------------------------------------------------

@respx.mock
def test_429_retry_on_list_workspaces(monkeypatch):
    # Patch time.sleep to avoid actual sleeping in tests.
    slept: list[float] = []
    monkeypatch.setattr("fabric_client.time.sleep", lambda s: slept.append(s))

    route = respx.get(f"{fc._FABRIC_BASE}/workspaces")
    route.side_effect = [
        httpx.Response(429, headers={"Retry-After": "5"}, json={}),
        httpx.Response(200, json={"value": [{"id": "ws1"}]}),
    ]
    result = fc.list_workspaces(TOKEN)
    assert result == [{"id": "ws1"}]
    assert slept == [5.0]


@respx.mock
def test_429_no_second_retry(monkeypatch):
    """After the first retry we do NOT retry again — propagate the error."""
    monkeypatch.setattr("fabric_client.time.sleep", lambda s: None)
    route = respx.get(f"{fc._FABRIC_BASE}/workspaces")
    route.side_effect = [
        httpx.Response(429, headers={"Retry-After": "1"}, json={}),
        httpx.Response(429, headers={"Retry-After": "1"}, json={}),
    ]
    with pytest.raises(httpx.HTTPStatusError):
        fc.list_workspaces(TOKEN)


# ---------------------------------------------------------------------------
# build_app_url / build_report_url
# ---------------------------------------------------------------------------

def test_build_app_url_with_app_id():
    url = fc.build_app_url("ws-uuid-123", "app-id-456")
    assert url == "https://app.powerbi.com/groups/me/apps/app-id-456"


def test_build_app_url_without_app_id_falls_back():
    assert fc.build_app_url("ws-uuid-123") == "https://app.powerbi.com/groups/ws-uuid-123/list"
    assert fc.build_app_url("ws-uuid-123", None) == "https://app.powerbi.com/groups/ws-uuid-123/list"


def test_build_report_url_with_app_id():
    url = fc.build_report_url("ws-uuid-123", "rpt-789", "app-id-456")
    assert url == "https://app.powerbi.com/groups/me/apps/app-id-456/reports/rpt-789"


def test_build_report_url_without_app_id_falls_back():
    url = fc.build_report_url("ws-uuid-123", "rpt-789")
    assert url == "https://app.powerbi.com/groups/ws-uuid-123/reports/rpt-789"


# ---------------------------------------------------------------------------
# get_latest_refresh
# ---------------------------------------------------------------------------

@respx.mock
def test_get_latest_refresh_returns_first_entry():
    url = f"{fc._PBI_BASE}/groups/ws1/datasets/ds1/refreshes"
    respx.get(url).mock(return_value=httpx.Response(200, json={"value": [
        {"status": "Completed", "endTime": "2026-05-01T06:00:00Z"},
    ]}))
    result = fc.get_latest_refresh(TOKEN, "ws1", "ds1")
    assert result is not None
    assert result["status"] == "Completed"


@respx.mock
def test_get_latest_refresh_empty_returns_none():
    url = f"{fc._PBI_BASE}/groups/ws1/datasets/ds1/refreshes"
    respx.get(url).mock(return_value=httpx.Response(200, json={"value": []}))
    assert fc.get_latest_refresh(TOKEN, "ws1", "ds1") is None


@respx.mock
def test_get_latest_refresh_404_returns_none():
    url = f"{fc._PBI_BASE}/groups/ws1/datasets/ds1/refreshes"
    respx.get(url).mock(return_value=httpx.Response(404, json={}))
    assert fc.get_latest_refresh(TOKEN, "ws1", "ds1") is None
