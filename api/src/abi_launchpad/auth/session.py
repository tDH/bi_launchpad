from dataclasses import dataclass

from fastapi import HTTPException, Request, status


@dataclass(frozen=True, slots=True)
class CurrentUser:
    email: str
    display_name: str


def set_current_user(request: Request, *, email: str, display_name: str) -> None:
    """Persist user identity in the encrypted session cookie."""
    request.session["user"] = {"email": email, "display_name": display_name}


def clear_current_user(request: Request) -> None:
    request.session.pop("user", None)


def current_user(request: Request) -> CurrentUser:
    """FastAPI dependency: pull the user from session or 401."""
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="not signed in")
    return CurrentUser(email=user["email"], display_name=user["display_name"])
