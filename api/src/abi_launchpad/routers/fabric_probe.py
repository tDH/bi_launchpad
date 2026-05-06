"""Fabric probe endpoint — validates the full BFF → Entra OBO → Fabric auth chain.

This endpoint exists ONLY to verify that the OBO token path works against the
live tenant. It is not consumed by the SPA and should not be exposed to general
users. Gate it with ENABLE_FABRIC_PROBE=true in .env on the verification machine.
"""

from __future__ import annotations

from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status

from abi_launchpad.auth.entra import get_obo_token
from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.settings import Settings, get_settings

router = APIRouter(prefix="/api/fabric", tags=["fabric-probe"])

_FABRIC_WHOAMI_URL = "https://api.fabric.microsoft.com/v1/users/me"


def _require_probe_enabled(settings: Settings = Depends(get_settings)) -> None:
    """Dependency that aborts with 404 when the feature flag is off.

    Returning 404 (rather than 403) means the endpoint is invisible to anyone
    who hasn't enabled it — it doesn't advertise its own existence.
    """
    if not settings.enable_fabric_probe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found")


@router.get(
    "/whoami",
    dependencies=[Depends(_require_probe_enabled)],
    summary="Validate OBO auth chain (admin verification only)",
)
def fabric_whoami(
    request: Request,
    user: CurrentUser = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Call GET /v1/users/me on the Fabric REST API using the current user's OBO token.

    Returns the Fabric-side identity for the logged-in user. A 200 response
    confirms the full auth chain is working end-to-end.

    Typical failures:
    - 401 from Fabric: the OBO exchange is broken (wrong scope, bad credentials).
    - 403/AADSTS65001: admin consent for the Fabric scope has not been granted.
    """
    try:
        token = get_obo_token(request, settings)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    try:
        resp = httpx.get(
            _FABRIC_WHOAMI_URL,
            headers={"Authorization": f"Bearer {token}"},
            timeout=15.0,
        )
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=f"Fabric API returned {exc.response.status_code}: {exc.response.text[:200]}",
        ) from exc

    return {
        "launchpad_user": {"email": user.email, "display_name": user.display_name},
        "fabric_identity": resp.json(),
    }
