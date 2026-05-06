"""Service-principal token acquisition for the nightly Fabric sync notebook.

The notebook authenticates as the app registration directly using
client_credentials (no user in the loop). This is appropriate for scheduled
headless jobs. The FastAPI backend uses OBO for live per-user calls — that
is a separate concern and lives in api/src/abi_launchpad/auth/entra.py.
"""

from __future__ import annotations

import msal


def acquire_app_token(tenant_id: str, client_id: str, client_secret: str) -> str:
    """Acquire an access token via the client_credentials grant (service principal).

    The token covers both the Fabric REST API and the Power BI REST API —
    both surfaces accept a Fabric-scoped token for read scenarios.

    Raises RuntimeError if token acquisition fails so callers get an explicit
    error rather than silently receiving an empty catalog.
    """
    app = msal.ConfidentialClientApplication(
        client_id,
        authority=f"https://login.microsoftonline.com/{tenant_id}",
        client_credential=client_secret,
    )
    result = app.acquire_token_for_client(
        scopes=["https://api.fabric.microsoft.com/.default"]
    )
    if "access_token" not in result:
        raise RuntimeError(
            f"Service-principal token acquisition failed: {result.get('error_description')}"
        )
    return result["access_token"]
