import os

from abi_launchpad.settings import Settings


def test_settings_load_from_env(monkeypatch):
    monkeypatch.setenv("TENANT_ID", "t-123")
    monkeypatch.setenv("CLIENT_ID", "c-123")
    monkeypatch.setenv("CLIENT_SECRET", "secret")
    monkeypatch.setenv("REDIRECT_URI", "http://localhost:8000/api/auth/callback")
    monkeypatch.setenv("FABRIC_SQL_CONN", "Driver=ODBC;Server=...")
    monkeypatch.setenv("BACKEND_ORIGIN", "http://localhost:8000")
    monkeypatch.setenv("FRONTEND_ORIGIN", "http://localhost:5173")
    monkeypatch.setenv("SESSION_SECRET", "x" * 32)

    s = Settings()

    assert s.tenant_id == "t-123"
    assert s.frontend_origin == "http://localhost:5173"
    assert s.session_secret.get_secret_value() == "x" * 32
