from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient


def test_login_redirects_to_microsoft(monkeypatch):
    mock_msal_app = MagicMock()
    mock_msal_app.get_authorization_request_url.return_value = (
        "https://login.microsoftonline.com/fake/oauth2/v2.0/authorize?foo=bar"
    )
    monkeypatch.setattr(
        "abi_launchpad.routers.auth.build_msal_app",
        lambda _settings: mock_msal_app,
    )

    from abi_launchpad.main import app

    client = TestClient(app)
    response = client.get("/api/auth/login", follow_redirects=False)
    assert response.status_code in (302, 307)
    assert "login.microsoftonline.com" in response.headers["location"]


def test_logout_clears_session_and_redirects_home():
    from abi_launchpad.main import app

    client = TestClient(app)
    response = client.get("/api/auth/logout", follow_redirects=False)
    assert response.status_code in (302, 307)
    assert response.headers["location"] == "/"
