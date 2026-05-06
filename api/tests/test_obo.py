"""Tests for the OBO token-cache path and the fabric_probe endpoint.

Unit tests mock MSAL so no network calls occur. The live integration test
is marked with pytest.mark.live and is skipped by default — run it on a
machine with real Entra credentials and ENABLE_FABRIC_PROBE=true:

    pytest -m live api/tests/test_obo.py -v
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from starlette.testclient import TestClient as StarletteTestClient

from abi_launchpad.auth.entra import get_obo_token
from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.main import create_app
from abi_launchpad.settings import get_settings


# ---------------------------------------------------------------------------
# Unit tests — MSAL is mocked, no network calls
# ---------------------------------------------------------------------------


class _FakeRequest:
    """Minimal Request-like stub that supports session read/write."""

    def __init__(self, session: dict | None = None) -> None:
        self.session: dict = session or {}


def _make_settings():
    from abi_launchpad.settings import Settings
    return Settings(
        tenant_id="tenant",
        client_id="client",
        client_secret="secret",
        redirect_uri="http://localhost/callback",
        fabric_sql_conn="sqlite+aiosqlite:///:memory:",
        backend_origin="http://localhost:8000",
        frontend_origin="http://localhost:5173",
        session_secret="x" * 32,
    )


def test_get_obo_token_uses_silent_cache_when_available():
    """When the MSAL cache has a valid token, acquire_token_silent is used
    and acquire_token_on_behalf_of is NOT called."""
    settings = _make_settings()
    request = _FakeRequest({"user_assertion": "id-token-abc"})

    mock_cache = MagicMock()
    mock_cache.has_state_changed = False

    mock_app = MagicMock()
    mock_app.get_accounts.return_value = [{"username": "user@example.com"}]
    mock_app.acquire_token_silent.return_value = {"access_token": "cached-token"}

    with patch("abi_launchpad.auth.entra.msal.SerializableTokenCache", return_value=mock_cache), \
         patch("abi_launchpad.auth.entra.build_msal_app", return_value=mock_app):
        token = get_obo_token(request, settings)

    assert token == "cached-token"
    mock_app.acquire_token_on_behalf_of.assert_not_called()


def test_get_obo_token_falls_back_to_obo_on_cache_miss():
    """When the silent cache returns no token, the full OBO exchange is used."""
    settings = _make_settings()
    request = _FakeRequest({"user_assertion": "id-token-abc"})

    mock_cache = MagicMock()
    mock_cache.has_state_changed = True
    mock_cache.serialize.return_value = '{"cached": true}'

    mock_app = MagicMock()
    mock_app.get_accounts.return_value = []  # no accounts → silent returns None
    mock_app.acquire_token_silent.return_value = None
    mock_app.acquire_token_on_behalf_of.return_value = {"access_token": "obo-token"}

    with patch("abi_launchpad.auth.entra.msal.SerializableTokenCache", return_value=mock_cache), \
         patch("abi_launchpad.auth.entra.build_msal_app", return_value=mock_app):
        token = get_obo_token(request, settings)

    assert token == "obo-token"
    mock_app.acquire_token_on_behalf_of.assert_called_once_with(
        user_assertion="id-token-abc",
        scopes=["https://api.fabric.microsoft.com/Item.Read.All"],
    )
    # Cache should be persisted to the session when has_state_changed is True.
    assert "msal_token_cache" in request.session


def test_get_obo_token_raises_without_user_assertion():
    """No user_assertion in session → RuntimeError before any MSAL call."""
    settings = _make_settings()
    request = _FakeRequest({})  # empty session — no login

    with pytest.raises(RuntimeError, match="No user assertion"):
        get_obo_token(request, settings)


# ---------------------------------------------------------------------------
# fabric_probe endpoint — feature-flag tests
# ---------------------------------------------------------------------------


def _make_probe_client(*, enable_probe: bool, monkeypatch) -> TestClient:
    monkeypatch.setenv("ENABLE_FABRIC_PROBE", "true" if enable_probe else "false")
    get_settings.cache_clear()
    app = create_app()
    app.dependency_overrides[current_user] = lambda: CurrentUser(
        email="me@example.com", display_name="Me"
    )
    return TestClient(app, raise_server_exceptions=False)


def test_fabric_probe_returns_404_when_flag_off(monkeypatch, fake_env):
    client = _make_probe_client(enable_probe=False, monkeypatch=monkeypatch)
    response = client.get("/api/fabric/whoami")
    assert response.status_code == 404


def test_fabric_probe_returns_401_without_session_assertion(monkeypatch, fake_env):
    """Flag is on but the session has no user_assertion → 401."""
    monkeypatch.setenv("ENABLE_FABRIC_PROBE", "true")
    get_settings.cache_clear()
    app = create_app()
    # Override current_user but do NOT set a session — get_obo_token will raise.
    app.dependency_overrides[current_user] = lambda: CurrentUser(
        email="me@example.com", display_name="Me"
    )

    mock_cache = MagicMock()
    mock_cache.has_state_changed = False
    mock_app = MagicMock()
    mock_app.get_accounts.return_value = []
    mock_app.acquire_token_silent.return_value = None
    mock_app.acquire_token_on_behalf_of.return_value = {"error_description": "no assertion"}

    with patch("abi_launchpad.auth.entra.msal.SerializableTokenCache", return_value=mock_cache), \
         patch("abi_launchpad.auth.entra.build_msal_app", return_value=mock_app):
        client = TestClient(app, raise_server_exceptions=False)
        response = client.get("/api/fabric/whoami")

    assert response.status_code == 401


# ---------------------------------------------------------------------------
# Live integration test — requires real Entra credentials
# ---------------------------------------------------------------------------

pytestmark_live = pytest.mark.live


@pytest.mark.live
def test_fabric_whoami_live():
    """Calls GET /api/fabric/whoami against a running local server with real Entra SSO.

    Skip this test in CI. Run it manually on the verified machine after a real
    browser login flow has been completed:

        pytest -m live api/tests/test_obo.py::test_fabric_whoami_live -v
    """
    import httpx as _httpx

    resp = _httpx.get("http://localhost:8000/api/fabric/whoami")
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    body = resp.json()
    assert "fabric_identity" in body
