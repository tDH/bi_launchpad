from fastapi import FastAPI
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
from starlette.middleware.sessions import SessionMiddleware

from abi_launchpad.limits import limiter
from abi_launchpad.middleware.security_headers import SecurityHeadersMiddleware
from abi_launchpad.routers import auth, catalog, domain, launch, log, me
from abi_launchpad.settings import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="ABI Launchpad API")

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret.get_secret_value(),
        https_only=False,  # set True in prod via env override
        same_site="lax",
        max_age=60 * 60 * 8,  # 8 hours
    )

    app.include_router(auth.router)
    app.include_router(catalog.router)
    app.include_router(domain.router)
    app.include_router(launch.router)
    app.include_router(log.router)
    app.include_router(me.router)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
