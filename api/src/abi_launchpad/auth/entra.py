from typing import Any

import msal
from fastapi import Request

from abi_launchpad.settings import Settings

# Session key used to persist the serialised MSAL token cache.
_MSAL_CACHE_SESSION_KEY = "msal_token_cache"


def build_msal_app(
    settings: Settings,
    token_cache: msal.SerializableTokenCache | None = None,
) -> msal.ConfidentialClientApplication:
    return msal.ConfidentialClientApplication(
        client_id=settings.client_id,
        client_credential=settings.client_secret.get_secret_value(),
        authority=f"https://login.microsoftonline.com/{settings.tenant_id}",
        token_cache=token_cache,
    )


def login_scopes() -> list[str]:
    """Scopes requested during the initial SSO login (identity only)."""
    return ["User.Read"]


def fabric_scopes() -> list[str]:
    """Scopes used for the OBO exchange to call Fabric REST APIs."""
    return ["https://api.fabric.microsoft.com/Item.Read.All"]


def _load_cache(request: Request) -> msal.SerializableTokenCache:
    """Re-hydrate the MSAL token cache from the session store."""
    cache = msal.SerializableTokenCache()
    serialised = request.session.get(_MSAL_CACHE_SESSION_KEY)
    if serialised:
        cache.deserialize(serialised)
    return cache


def _save_cache(request: Request, cache: msal.SerializableTokenCache) -> None:
    """Persist the MSAL token cache back to the session if it changed."""
    if cache.has_state_changed:
        request.session[_MSAL_CACHE_SESSION_KEY] = cache.serialize()


def acquire_token_on_behalf_of(
    app: msal.ConfidentialClientApplication,
    user_assertion: str,
    scopes: list[str],
) -> dict[str, Any]:
    """Exchange the user's id token for a Fabric access token (OBO)."""
    result = app.acquire_token_on_behalf_of(user_assertion=user_assertion, scopes=scopes)
    if "access_token" not in result:
        raise RuntimeError(f"OBO token acquisition failed: {result.get('error_description')}")
    return result


def get_obo_token(request: Request, settings: Settings) -> str:
    """Return a valid OBO access token for the current user.

    Attempts a silent cache hit first; falls back to a full OBO exchange if
    the cache is cold or the cached token is expired. Persists the updated
    cache to the session on every call so subsequent requests are fast.

    Raises RuntimeError if the session holds no user_assertion (i.e. the user
    has not completed the Entra login flow).
    """
    user_assertion: str | None = request.session.get("user_assertion")
    if not user_assertion:
        raise RuntimeError("No user assertion in session — user must log in via Entra first.")

    scopes = fabric_scopes()
    cache = _load_cache(request)
    app = build_msal_app(settings, token_cache=cache)

    # Prefer a cached token to avoid a round-trip to Entra on every request.
    # acquire_token_silent returns None if nothing useful is in the cache.
    accounts = app.get_accounts()
    silent_result: dict[str, Any] | None = None
    if accounts:
        silent_result = app.acquire_token_silent(scopes, account=accounts[0])

    if silent_result and "access_token" in silent_result:
        _save_cache(request, cache)
        return silent_result["access_token"]

    # Cache miss — perform a full OBO exchange.
    result = acquire_token_on_behalf_of(app, user_assertion, scopes)
    _save_cache(request, cache)
    return result["access_token"]
