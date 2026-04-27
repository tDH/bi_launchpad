import pytest
from sqlalchemy import text

from abi_launchpad.db import get_engine


@pytest.mark.asyncio
async def test_engine_connects_and_runs_select_1(sqlite_url):
    engine = get_engine(sqlite_url)
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT 1"))
        assert result.scalar() == 1
