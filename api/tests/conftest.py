import os

import pytest

# Set env vars at module load time so Settings() works when abi_launchpad.main
# is first imported (app = create_app() runs at import time).
os.environ.setdefault("TENANT_ID", "tenant")
os.environ.setdefault("CLIENT_ID", "client")
os.environ.setdefault("CLIENT_SECRET", "secret")
os.environ.setdefault("REDIRECT_URI", "http://localhost:8000/api/auth/callback")
os.environ.setdefault("FABRIC_SQL_CONN", "Driver=ODBC;Server=test")
os.environ.setdefault("BACKEND_ORIGIN", "http://localhost:8000")
os.environ.setdefault("FRONTEND_ORIGIN", "http://localhost:5173")
os.environ.setdefault("SESSION_SECRET", "x" * 32)
os.environ.setdefault("DISABLE_SCHEDULER", "1")


@pytest.fixture
def sqlite_url() -> str:
    """In-memory SQLite for fast unit tests."""
    return "sqlite+aiosqlite:///:memory:"


@pytest.fixture(autouse=True)
def fake_env(monkeypatch):
    monkeypatch.setenv("TENANT_ID", "tenant")
    monkeypatch.setenv("CLIENT_ID", "client")
    monkeypatch.setenv("CLIENT_SECRET", "secret")
    monkeypatch.setenv("REDIRECT_URI", "http://localhost:8000/api/auth/callback")
    monkeypatch.setenv("FABRIC_SQL_CONN", "Driver=ODBC;Server=test")
    monkeypatch.setenv("BACKEND_ORIGIN", "http://localhost:8000")
    monkeypatch.setenv("FRONTEND_ORIGIN", "http://localhost:5173")
    monkeypatch.setenv("SESSION_SECRET", "x" * 32)
    monkeypatch.setenv("DEV_AUTO_LOGIN_EMAIL", "")
    monkeypatch.setenv("DEV_AUTO_LOGIN_NAME", "")
    from abi_launchpad.settings import get_settings
    get_settings.cache_clear()


@pytest.fixture
def authed_client():
    from fastapi.testclient import TestClient

    from abi_launchpad.auth.session import CurrentUser, current_user
    from abi_launchpad.main import app

    def override_current_user():
        return CurrentUser(email="me@example.com", display_name="Me Example")

    app.dependency_overrides[current_user] = override_current_user
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(current_user, None)


@pytest.fixture
async def test_engine():
    from sqlalchemy.ext.asyncio import create_async_engine
    from abi_launchpad.db import Base

    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def test_session(test_engine):
    from sqlalchemy.ext.asyncio import async_sessionmaker

    sessionmaker = async_sessionmaker(test_engine, expire_on_commit=False)
    async with sessionmaker() as session:
        yield session


@pytest.fixture
def authed_client_with_db(test_session, authed_client):
    """Override the DB dependency to use the in-memory test engine."""
    from abi_launchpad.main import app
    from abi_launchpad.dependencies import get_session

    async def _override():
        yield test_session

    app.dependency_overrides[get_session] = _override
    yield authed_client
    app.dependency_overrides.pop(get_session, None)
