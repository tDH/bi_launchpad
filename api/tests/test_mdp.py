from datetime import datetime, timezone

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import MdpStatusLog


@pytest.fixture
async def mdp_rows(test_session: AsyncSession):
    test_session.add_all([
        MdpStatusLog(
            session_name="Fluffy Badger",
            session_status="Successful",
            is_operational=True,
            built_at=datetime(2026, 4, 26, 23, 30, tzinfo=timezone.utc),
        ),
        MdpStatusLog(
            session_name="Funky Monkey",
            session_status="Warning",
            is_operational=True,
            built_at=datetime(2026, 4, 27, 23, 30, tzinfo=timezone.utc),
        ),
    ])
    await test_session.commit()
    return test_session


async def test_mdp_status_empty(authed_client_with_db):
    response = authed_client_with_db.get("/api/mdp/status")
    assert response.status_code == 200
    assert response.json() is None


async def test_mdp_status_returns_latest(authed_client_with_db, mdp_rows):
    response = authed_client_with_db.get("/api/mdp/status")
    assert response.status_code == 200
    body = response.json()
    assert body["session_name"] == "Funky Monkey"
    assert body["session_status"] == "Warning"
    assert body["is_operational"] is True


async def test_mdp_status_requires_auth():
    from fastapi.testclient import TestClient
    from abi_launchpad.main import app
    client = TestClient(app)
    response = client.get("/api/mdp/status")
    assert response.status_code == 401
