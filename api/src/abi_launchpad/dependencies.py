from collections.abc import AsyncIterator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from abi_launchpad.db import get_engine, get_sessionmaker
from abi_launchpad.settings import Settings, get_settings


_sessionmaker: async_sessionmaker[AsyncSession] | None = None


def _ensure_sessionmaker(settings: Settings) -> async_sessionmaker[AsyncSession]:
    global _sessionmaker
    if _sessionmaker is None:
        engine = get_engine(settings.fabric_sql_conn.get_secret_value())
        _sessionmaker = get_sessionmaker(engine)
    return _sessionmaker


async def get_session(
    settings: Settings = Depends(get_settings),
) -> AsyncIterator[AsyncSession]:
    sm = _ensure_sessionmaker(settings)
    async with sm() as session:
        yield session
