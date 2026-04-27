from slowapi import Limiter
from slowapi.util import get_remote_address


def _user_key(request):
    user = request.session.get("user") if hasattr(request, "session") else None
    return user["email"] if user else get_remote_address(request)


limiter = Limiter(key_func=_user_key)
