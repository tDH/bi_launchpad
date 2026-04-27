from typing import Any

import msal

from abi_launchpad.settings import Settings


def build_msal_app(settings: Settings) -> msal.ConfidentialClientApplication:
    return msal.ConfidentialClientApplication(
        client_id=settings.client_id,
        client_credential=settings.client_secret.get_secret_value(),
        authority=f"https://login.microsoftonline.com/{settings.tenant_id}",
    )


def fabric_scopes() -> list[str]:
    return ["https://api.fabric.microsoft.com/.default"]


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
