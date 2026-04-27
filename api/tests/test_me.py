from fastapi.testclient import TestClient

from abi_launchpad.main import app


def test_me_returns_401_when_not_signed_in():
    client = TestClient(app)
    response = client.get("/api/me")
    assert response.status_code == 401


def test_me_returns_user_when_signed_in(authed_client):
    response = authed_client.get("/api/me")
    assert response.status_code == 200
    assert response.json() == {"email": "me@example.com", "display_name": "Me Example"}
