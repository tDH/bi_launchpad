from fastapi import Depends, FastAPI, Request
from starlette.middleware.sessions import SessionMiddleware
from starlette.testclient import TestClient

from abi_launchpad.auth.session import CurrentUser, current_user, set_current_user


def build_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(SessionMiddleware, secret_key="x" * 32, https_only=False)

    @app.post("/login")
    def login(request: Request):
        set_current_user(request, email="me@example.com", display_name="Me")
        return {"ok": True}

    @app.get("/whoami")
    def whoami(user: CurrentUser = Depends(current_user)):
        return {"email": user.email, "display_name": user.display_name}

    return app


def test_session_round_trip():
    client = TestClient(build_app())
    client.post("/login")
    response = client.get("/whoami")
    assert response.status_code == 200
    assert response.json() == {"email": "me@example.com", "display_name": "Me"}
