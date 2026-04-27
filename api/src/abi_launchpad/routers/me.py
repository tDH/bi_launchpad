from fastapi import APIRouter, Depends

from abi_launchpad.auth.session import CurrentUser, current_user

router = APIRouter(prefix="/api/me", tags=["me"])


@router.get("")
def whoami(user: CurrentUser = Depends(current_user)) -> dict[str, str]:
    return {"email": user.email, "display_name": user.display_name}
