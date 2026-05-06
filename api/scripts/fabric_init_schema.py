"""One-shot schema bootstrap for Fabric SQL Warehouse.

Fabric Warehouse does not support inline PRIMARY KEY in CREATE TABLE
(error 24584). Alembic itself hits this error when creating its own
alembic_version table, so standard `alembic upgrade head` and
`alembic stamp` both fail.

This script:
  1. Connects directly via pyodbc (no SQLAlchemy/Alembic DDL layer).
  2. Creates all application tables with NOT ENFORCED constraints.
  3. Creates the alembic_version table with NOT ENFORCED.
  4. Inserts the head revision so Alembic treats the DB as fully migrated.

Run once on the target Fabric SQL Warehouse:

    cd api
    python scripts/fabric_init_schema.py

Reads FABRIC_SQL_CONN from api/.env (same as the rest of the app).
Safe to re-run — all CREATE TABLE statements use IF NOT EXISTS guards.

HEAD_REVISION must match the latest revision in migrations/versions/.
"""

from __future__ import annotations

import os
import sys

# The latest Alembic revision ID — update if new migrations are added.
HEAD_REVISION = "f7a3b9c2d1e0"

_DDL = [
    # alembic version tracking
    """IF OBJECT_ID(N'alembic_version', N'U') IS NULL
    CREATE TABLE [alembic_version] ([version_num] VARCHAR(32) NOT NULL)""",
    """IF OBJECT_ID(N'alembic_version', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('alembic_version') AND name = 'pk_alembic_version'
    )
    ALTER TABLE [alembic_version]
    ADD CONSTRAINT pk_alembic_version PRIMARY KEY NONCLUSTERED (version_num) NOT ENFORCED""",

    # catalog_sync
    """IF OBJECT_ID(N'catalog_sync', N'U') IS NULL
    CREATE TABLE [catalog_sync] (
        [report_id]           UNIQUEIDENTIFIER  NOT NULL,
        [workspace_id]        UNIQUEIDENTIFIER  NOT NULL,
        [workspace_name]      VARCHAR(255)     NOT NULL,
        [app_url]             VARCHAR(1024)    NOT NULL,
        [report_name]         VARCHAR(255)     NOT NULL,
        [report_url]          VARCHAR(1024)    NOT NULL,
        [last_refresh_at]     DATETIME2(6)         NULL,
        [last_refresh_status] VARCHAR(32)      NOT NULL,
        [synced_at]           DATETIME2(6)         NOT NULL
    )""",
    """IF OBJECT_ID(N'catalog_sync', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('catalog_sync') AND name = 'pk_catalog_sync'
    )
    ALTER TABLE [catalog_sync]
    ADD CONSTRAINT pk_catalog_sync PRIMARY KEY NONCLUSTERED (report_id) NOT ENFORCED""",

    # domain_metadata
    """IF OBJECT_ID(N'domain_metadata', N'U') IS NULL
    CREATE TABLE [domain_metadata] (
        [workspace_id]         UNIQUEIDENTIFIER NOT NULL,
        [approved]             BIT              NOT NULL,
        [summary]              VARCHAR(MAX)    NULL,
        [banner_image_url]     VARCHAR(1024)   NULL,
        [docs_url]             VARCHAR(1024)   NULL,
        [sharepoint_folder_id] VARCHAR(255)    NULL
    )""",
    """IF OBJECT_ID(N'domain_metadata', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('domain_metadata') AND name = 'pk_domain_metadata'
    )
    ALTER TABLE [domain_metadata]
    ADD CONSTRAINT pk_domain_metadata PRIMARY KEY NONCLUSTERED (workspace_id) NOT ENFORCED""",

    # lineage_sources
    """IF OBJECT_ID(N'lineage_sources', N'U') IS NULL
    CREATE TABLE [lineage_sources] (
        [id]            BIGINT IDENTITY NOT NULL,
        [name]          VARCHAR(64)      NOT NULL,
        [icon_url]      VARCHAR(1024)    NULL,
        [display_order] INT               NOT NULL
    )""",
    """IF OBJECT_ID(N'lineage_sources', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('lineage_sources') AND name = 'pk_lineage_sources'
    )
    ALTER TABLE [lineage_sources]
    ADD CONSTRAINT pk_lineage_sources PRIMARY KEY NONCLUSTERED (id) NOT ENFORCED""",
    """IF OBJECT_ID(N'lineage_sources', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('lineage_sources') AND name = 'uq_lineage_sources_name'
    )
    ALTER TABLE [lineage_sources]
    ADD CONSTRAINT uq_lineage_sources_name UNIQUE NONCLUSTERED (name) NOT ENFORCED""",

    # report_metadata
    """IF OBJECT_ID(N'report_metadata', N'U') IS NULL
    CREATE TABLE [report_metadata] (
        [report_id]            UNIQUEIDENTIFIER NOT NULL,
        [summary]              VARCHAR(MAX)    NULL,
        [documentation_url]    VARCHAR(1024)   NULL,
        [certification_status] VARCHAR(64)     NULL,
        [sharepoint_folder_id] VARCHAR(255)    NULL
    )""",
    """IF OBJECT_ID(N'report_metadata', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('report_metadata') AND name = 'pk_report_metadata'
    )
    ALTER TABLE [report_metadata]
    ADD CONSTRAINT pk_report_metadata PRIMARY KEY NONCLUSTERED (report_id) NOT ENFORCED""",
    """IF OBJECT_ID(N'report_metadata', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.foreign_keys WHERE name = 'fk_report_metadata_catalog'
    )
    ALTER TABLE [report_metadata]
    ADD CONSTRAINT fk_report_metadata_catalog
        FOREIGN KEY (report_id) REFERENCES catalog_sync(report_id) NOT ENFORCED""",

    # report_lineage
    """IF OBJECT_ID(N'report_lineage', N'U') IS NULL
    CREATE TABLE [report_lineage] (
        [report_id]         UNIQUEIDENTIFIER NOT NULL,
        [lineage_source_id] BIGINT           NOT NULL
    )""",
    """IF OBJECT_ID(N'report_lineage', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('report_lineage') AND name = 'pk_report_lineage'
    )
    ALTER TABLE [report_lineage]
    ADD CONSTRAINT pk_report_lineage PRIMARY KEY NONCLUSTERED (report_id, lineage_source_id) NOT ENFORCED""",
    """IF OBJECT_ID(N'report_lineage', N'U') IS NOT NULL
    AND NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'fk_report_lineage_catalog')
    ALTER TABLE [report_lineage]
    ADD CONSTRAINT fk_report_lineage_catalog
        FOREIGN KEY (report_id) REFERENCES catalog_sync(report_id) NOT ENFORCED""",
    """IF OBJECT_ID(N'report_lineage', N'U') IS NOT NULL
    AND NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'fk_report_lineage_source')
    ALTER TABLE [report_lineage]
    ADD CONSTRAINT fk_report_lineage_source
        FOREIGN KEY (lineage_source_id) REFERENCES lineage_sources(id) NOT ENFORCED""",

    # report_videos
    """IF OBJECT_ID(N'report_videos', N'U') IS NULL
    CREATE TABLE [report_videos] (
        [id]            BIGINT IDENTITY NOT NULL,
        [report_id]     UNIQUEIDENTIFIER  NOT NULL,
        [title]         VARCHAR(255)     NOT NULL,
        [embed_url]     VARCHAR(2048)    NOT NULL,
        [display_order] INT               NOT NULL
    )""",
    """IF OBJECT_ID(N'report_videos', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('report_videos') AND name = 'pk_report_videos'
    )
    ALTER TABLE [report_videos]
    ADD CONSTRAINT pk_report_videos PRIMARY KEY NONCLUSTERED (id) NOT ENFORCED""",
    """IF OBJECT_ID(N'report_videos', N'U') IS NOT NULL
    AND NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'fk_report_videos_catalog')
    ALTER TABLE [report_videos]
    ADD CONSTRAINT fk_report_videos_catalog
        FOREIGN KEY (report_id) REFERENCES catalog_sync(report_id) NOT ENFORCED""",

    # log_events_archive
    """IF OBJECT_ID(N'log_events_archive', N'U') IS NULL
    CREATE TABLE [log_events_archive] (
        [user_email]      VARCHAR(255)    NOT NULL,
        [workspace_id]    UNIQUEIDENTIFIER NOT NULL,
        [week_start_date] DATETIME2(6)        NOT NULL,
        [home_view_count] INT              NOT NULL,
        [launch_count]    INT              NOT NULL,
        [first_seen_at]   DATETIME2(6)        NOT NULL,
        [last_seen_at]    DATETIME2(6)        NOT NULL
    )""",
    """IF OBJECT_ID(N'log_events_archive', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('log_events_archive') AND name = 'pk_log_events_archive'
    )
    ALTER TABLE [log_events_archive]
    ADD CONSTRAINT pk_log_events_archive
        PRIMARY KEY NONCLUSTERED (user_email, workspace_id, week_start_date) NOT ENFORCED""",

    # log_events_daily
    """IF OBJECT_ID(N'log_events_daily', N'U') IS NULL
    CREATE TABLE [log_events_daily] (
        [event_id]          BIGINT IDENTITY NOT NULL,
        [event_at]          DATETIME2(6)         NOT NULL,
        [event_type]        VARCHAR(32)      NOT NULL,
        [user_email]        VARCHAR(255)     NOT NULL,
        [user_display_name] VARCHAR(255)     NOT NULL,
        [workspace_id]      UNIQUEIDENTIFIER  NULL,
        [report_id]         UNIQUEIDENTIFIER  NULL,
        [source_page]       VARCHAR(32)      NULL
    )""",
    """IF OBJECT_ID(N'log_events_daily', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('log_events_daily') AND name = 'pk_log_events_daily'
    )
    ALTER TABLE [log_events_daily]
    ADD CONSTRAINT pk_log_events_daily PRIMARY KEY NONCLUSTERED (event_id) NOT ENFORCED""",

    # mdp_status_log
    """IF OBJECT_ID(N'mdp_status_log', N'U') IS NULL
    CREATE TABLE [mdp_status_log] (
        [id]             BIGINT IDENTITY NOT NULL,
        [session_name]   VARCHAR(255)     NOT NULL,
        [session_status] VARCHAR(32)      NOT NULL,
        [is_operational] BIT               NOT NULL,
        [built_at]       DATETIME2(6)         NOT NULL
    )""",
    """IF OBJECT_ID(N'mdp_status_log', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('mdp_status_log') AND name = 'pk_mdp_status_log'
    )
    ALTER TABLE [mdp_status_log]
    ADD CONSTRAINT pk_mdp_status_log PRIMARY KEY NONCLUSTERED (id) NOT ENFORCED""",

    # report_documents
    """IF OBJECT_ID(N'report_documents', N'U') IS NULL
    CREATE TABLE [report_documents] (
        [doc_id]         UNIQUEIDENTIFIER NOT NULL,
        [report_id]      UNIQUEIDENTIFIER NOT NULL,
        [document_name]  VARCHAR(512)    NOT NULL,
        [sharepoint_url] VARCHAR(2048)   NOT NULL,
        [doc_type]       VARCHAR(16)     NOT NULL,
        [modified_at]    DATETIME2(6)        NOT NULL,
        [synced_at]      DATETIME2(6)        NOT NULL
    )""",
    """IF OBJECT_ID(N'report_documents', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('report_documents') AND name = 'pk_report_documents'
    )
    ALTER TABLE [report_documents]
    ADD CONSTRAINT pk_report_documents PRIMARY KEY NONCLUSTERED (doc_id) NOT ENFORCED""",
    """IF OBJECT_ID(N'report_documents', N'U') IS NOT NULL
    AND NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'fk_report_documents_catalog')
    ALTER TABLE [report_documents]
    ADD CONSTRAINT fk_report_documents_catalog
        FOREIGN KEY (report_id) REFERENCES catalog_sync(report_id) NOT ENFORCED""",
    """IF OBJECT_ID(N'report_documents', N'U') IS NOT NULL
    AND NOT EXISTS (
        SELECT 1 FROM sys.key_constraints
        WHERE parent_object_id = OBJECT_ID('report_documents') AND name = 'uq_doc_report_url'
    )
    ALTER TABLE [report_documents]
    ADD CONSTRAINT uq_doc_report_url UNIQUE NONCLUSTERED (report_id, sharepoint_url) NOT ENFORCED""",
]


def _build_odbc_conn_str(sqlalchemy_url: str) -> str:
    """Convert the SQLAlchemy mssql+aioodbc URL to a raw pyodbc connection string.

    Input:  mssql+aioodbc://@server/database?driver=...&authentication=...
    Output: SERVER=server;DATABASE=database;DRIVER={...};Authentication=...
    """
    from urllib.parse import parse_qs, urlparse, unquote

    parsed = urlparse(sqlalchemy_url)
    server = parsed.hostname or ""
    database = parsed.path.lstrip("/")
    params = {k: v[0] for k, v in parse_qs(parsed.query).items()}

    driver = unquote(params.get("driver", "ODBC Driver 18 for SQL Server"))
    auth = params.get("authentication", "ActiveDirectoryInteractive")

    return (
        f"SERVER={server};"
        f"DATABASE={database};"
        f"DRIVER={{{driver}}};"
        f"Authentication={auth};"
        "Encrypt=yes;"
        "TrustServerCertificate=no;"
    )


def main() -> None:
    # Load FABRIC_SQL_CONN from api/.env if not already in the environment.
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, val = line.partition("=")
                    os.environ.setdefault(key.strip(), val.strip())

    sql_url = os.environ.get("FABRIC_SQL_CONN", "")
    if not sql_url or sql_url.startswith("sqlite"):
        print("FABRIC_SQL_CONN is not set or points at SQLite — nothing to do.")
        sys.exit(0)

    import pyodbc

    conn_str = _build_odbc_conn_str(sql_url)
    print(f"Connecting to Fabric SQL Warehouse...")
    print(f"  Server:   {conn_str.split(';')[0]}")
    print(f"  Database: {conn_str.split(';')[1]}")
    print("(A browser window may open for Entra authentication.)\n")

    with pyodbc.connect(conn_str, autocommit=False) as cn:
        cur = cn.cursor()

        for stmt in _DDL:
            label = stmt.strip().splitlines()[0][:80]
            print(f"  {label} ...")
            cur.execute(stmt)

        # Stamp the head revision so Alembic sees the DB as fully migrated.
        cur.execute(
            "IF NOT EXISTS (SELECT 1 FROM alembic_version WHERE version_num = ?) "
            "INSERT INTO alembic_version (version_num) VALUES (?)",
            HEAD_REVISION,
            HEAD_REVISION,
        )
        cn.commit()

    print(f"\nDone. alembic_version set to {HEAD_REVISION}.")
    print("You can now run `alembic upgrade head` for future migrations (it will be a no-op today).")


if __name__ == "__main__":
    main()
