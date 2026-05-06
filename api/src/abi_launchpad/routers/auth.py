import secrets
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse

from abi_launchpad.auth.entra import build_msal_app, fabric_scopes, login_scopes
from abi_launchpad.auth.session import clear_current_user, set_current_user
from abi_launchpad.settings import Settings, get_settings

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/login")
def login(request: Request, settings: Settings = Depends(get_settings)) -> RedirectResponse:
    state = secrets.token_urlsafe(32)
    request.session["oauth_state"] = state

    app_msal = build_msal_app(settings)
    auth_url = app_msal.get_authorization_request_url(
        scopes=login_scopes(),
        redirect_uri=settings.redirect_uri,
        state=state,
    )
    return RedirectResponse(auth_url, status_code=302)


@router.get("/callback")
def callback(
    request: Request,
    code: str,
    state: str,
    settings: Settings = Depends(get_settings),
) -> RedirectResponse:
    expected = request.session.pop("oauth_state", None)
    if not expected or expected != state:
        raise HTTPException(status_code=400, detail="state mismatch")

    app_msal = build_msal_app(settings)
    result: dict[str, Any] = app_msal.acquire_token_by_authorization_code(
        code=code,
        scopes=login_scopes(),
        redirect_uri=settings.redirect_uri,
    )
    if "id_token_claims" not in result:
        raise HTTPException(status_code=400, detail="token acquisition failed")

    claims = result["id_token_claims"]
    set_current_user(
        request,
        email=claims.get("preferred_username") or claims["email"],
        display_name=claims.get("name") or claims.get("preferred_username"),
    )
    # Cache the user assertion so OBO calls can run during this session.
    request.session["user_assertion"] = result["id_token"]
    return RedirectResponse("/", status_code=302)


@router.get("/logout")
def logout(request: Request) -> RedirectResponse:
    clear_current_user(request)
    request.session.clear()
    return RedirectResponse("/", status_code=302)
