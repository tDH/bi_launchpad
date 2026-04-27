from sqlalchemy.ext.asyncio import create_async_engine

from abi_launchpad.db import Base
from abi_launchpad.models import (
    CatalogSync,
    DomainMetadata,
    LineageSource,
    LogEventArchive,
    LogEventDaily,
    ReportLineage,
    ReportMetadata,
    ReportVideo,
)


async def test_models_create_against_sqlite(sqlite_url):
    engine = create_async_engine(sqlite_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    expected_tables = {
        "catalog_sync",
        "domain_metadata",
        "report_metadata",
        "lineage_sources",
        "report_lineage",
        "report_videos",
        "log_events_daily",
        "log_events_archive",
    }

    async with engine.connect() as conn:
        names = {row[0] for row in (await conn.exec_driver_sql(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )).fetchall()}
    assert expected_tables.issubset(names)
