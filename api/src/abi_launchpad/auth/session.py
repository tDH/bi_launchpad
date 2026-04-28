from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request, status

from abi_launchpad.settings import Settings, get_settings


@dataclass(frozen=True, slots=True)
class CurrentUser:
    email: str
    display_name: str


def set_current_user(request: Request, *, email: str, display_name: str) -> None:
    """Persist user identity in the encrypted session cookie."""
    request.session["user"] = {"email": email, "display_name": display_name}


def clear_current_user(request: Request) -> None:
    request.session.pop("user", None)


def current_user(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> CurrentUser:
    """FastAPI dependency: pull the user from session or 401.
    When DEV_AUTO_LOGIN_EMAIL is set, bypass Entra and return that user."""
    if settings.dev_auto_login_email:
        return CurrentUser(
            email=settings.dev_auto_login_email,
            display_name=settings.dev_auto_login_name or settings.dev_auto_login_email,
        )
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="not signed in")
    return CurrentUser(email=user["email"], display_name=user["display_name"])
