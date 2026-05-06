from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base for ORM models."""


def get_engine(url: str) -> AsyncEngine:
    """Build an AsyncEngine, configured for the dialect in the URL.

    - sqlite+aiosqlite://...  — used for local dev and tests; no extra options.
    - mssql+aioodbc://...     — Fabric SQL / SQL Server; pool options added to
                               handle aggressive idle-connection drops.
    - anything else           — raises ValueError rather than silently mis-configuring.
    """
    if url.startswith("sqlite"):
        return create_async_engine(url, future=True)
    if url.startswith("mssql+aioodbc"):
        return create_async_engine(
            url,
            future=True,
            pool_pre_ping=True,
            pool_recycle=300,
            connect_args={"timeout": 30},
        )
    raise ValueError(
        f"Unsupported database URL scheme. Expected 'sqlite' or 'mssql+aioodbc', got: {url!r}"
    )


def get_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


async def session_dependency(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    async with sessionmaker() as session:
        yield session
