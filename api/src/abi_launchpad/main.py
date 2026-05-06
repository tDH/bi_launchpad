import os
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import FastAPI
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
from starlette.middleware.sessions import SessionMiddleware

from abi_launchpad.jobs.rollup import roll_up_week
from abi_launchpad.limits import limiter
from abi_launchpad.middleware.security_headers import SecurityHeadersMiddleware
from abi_launchpad.routers import auth, catalog, documents, domain, fabric_probe, launch, log, mdp, me
from abi_launchpad.settings import get_settings


def _previous_monday(now: datetime) -> datetime:
    """Return Monday 00:00 UTC of the week that just ended (run on Sunday)."""
    days_since_monday = now.weekday()  # Sunday = 6
    monday = now - timedelta(days=days_since_monday + 7)
    return monday.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=timezone.utc)


async def _run_rollup_now():
    from abi_launchpad.dependencies import _ensure_sessionmaker  # noqa: PLC0415
    sm = _ensure_sessionmaker(get_settings())
    async with sm() as session:
        await roll_up_week(session, week_start=_previous_monday(datetime.now(timezone.utc)))


def _start_scheduler(app: FastAPI) -> None:
    settings = get_settings()
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        _run_rollup_now,
        CronTrigger(
            day_of_week="sun",
            hour=settings.rollup_cron_hour,
            minute=settings.rollup_cron_minute,
        ),
        id="weekly_rollup",
    )
    scheduler.start()
    app.state.scheduler = scheduler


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
    app.include_router(documents.router)
    app.include_router(domain.router)
    app.include_router(fabric_probe.router)
    app.include_router(launch.router)
    app.include_router(log.router)
    app.include_router(mdp.router)
    app.include_router(me.router)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    if not os.getenv("DISABLE_SCHEDULER"):
        _start_scheduler(app)

    return app


app = create_app()
