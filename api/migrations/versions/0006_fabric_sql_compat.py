"""Fabric SQL Warehouse schema bootstrap.

Fabric Data Warehouse requires all constraints to be declared NOT ENFORCED.
Standard inline PRIMARY KEY / FOREIGN KEY syntax (used by migrations 0001-0005)
is not supported (error 24584). This migration creates the complete schema using
Fabric-compatible T-SQL.

Usage on Fabric SQL (run these two commands in order):
  # 1. Tell Alembic that 0001-0005 were handled without changing the DB schema:
  python -m alembic stamp a1b2c3d4e5f6
  # 2. Run this migration only:
  python -m alembic upgrade head

On SQLite (dev/test): this migration is a no-op — tables are created by 0001-0005.

Revision ID: f7a3b9c2d1e0
Revises: a1b2c3d4e5f6
Create Date: 2026-05-05 00:00:00.000000
"""

from typing import Sequence, Union

from alembic import op


revision: str = "f7a3b9c2d1e0"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_FABRIC_TABLES = [
    # (statement, description)  — one DDL statement per entry
    (
        """CREATE TABLE [catalog_sync] (
    [report_id]           UNIQUEIDENTIFIER  NOT NULL,
    [workspace_id]        UNIQUEIDENTIFIER  NOT NULL,
    [workspace_name]      VARCHAR(255)     NOT NULL,
    [app_url]             VARCHAR(1024)    NOT NULL,
    [report_name]         VARCHAR(255)     NOT NULL,
    [report_url]          VARCHAR(1024)    NOT NULL,
    [last_refresh_at]     DATETIME2(6)         NULL,
    [last_refresh_status] VARCHAR(32)      NOT NULL,
    [synced_at]           DATETIME2(6)         NOT NULL,
    CONSTRAINT pk_catalog_sync PRIMARY KEY NONCLUSTERED (report_id) NOT ENFORCED
)""",
        "catalog_sync",
    ),
    (
        "CREATE INDEX ix_catalog_sync_workspace_id ON catalog_sync (workspace_id)",
        "idx catalog_sync.workspace_id",
    ),
    (
        """CREATE TABLE [domain_metadata] (
    [workspace_id]        UNIQUEIDENTIFIER NOT NULL,
    [approved]            BIT              NOT NULL,
    [summary]             VARCHAR(MAX)    NULL,
    [banner_image_url]    VARCHAR(1024)   NULL,
    [docs_url]            VARCHAR(1024)   NULL,
    [sharepoint_folder_id] VARCHAR(255)   NULL,
    CONSTRAINT pk_domain_metadata PRIMARY KEY NONCLUSTERED (workspace_id) NOT ENFORCED
)""",
        "domain_metadata",
    ),
    (
        """CREATE TABLE [lineage_sources] (
    [id]            BIGINT IDENTITY NOT NULL,
    [name]          VARCHAR(64)      NOT NULL,
    [icon_url]      VARCHAR(1024)    NULL,
    [display_order] INT               NOT NULL,
    CONSTRAINT pk_lineage_sources PRIMARY KEY NONCLUSTERED (id) NOT ENFORCED,
    CONSTRAINT uq_lineage_sources_name UNIQUE NONCLUSTERED (name) NOT ENFORCED
)""",
        "lineage_sources",
    ),
    (
        """CREATE TABLE [report_metadata] (
    [report_id]            UNIQUEIDENTIFIER NOT NULL,
    [summary]              VARCHAR(MAX)    NULL,
    [documentation_url]    VARCHAR(1024)   NULL,
    [certification_status] VARCHAR(64)     NULL,
    [sharepoint_folder_id] VARCHAR(255)    NULL,
    CONSTRAINT pk_report_metadata PRIMARY KEY NONCLUSTERED (report_id) NOT ENFORCED,
    CONSTRAINT fk_report_metadata_catalog FOREIGN KEY (report_id) REFERENCES catalog_sync(report_id) NOT ENFORCED
)""",
        "report_metadata",
    ),
    (
        """CREATE TABLE [report_lineage] (
    [report_id]         UNIQUEIDENTIFIER NOT NULL,
    [lineage_source_id] INT              NOT NULL,
    CONSTRAINT pk_report_lineage PRIMARY KEY NONCLUSTERED (report_id, lineage_source_id) NOT ENFORCED,
    CONSTRAINT fk_report_lineage_catalog FOREIGN KEY (report_id) REFERENCES catalog_sync(report_id) NOT ENFORCED,
    CONSTRAINT fk_report_lineage_source FOREIGN KEY (lineage_source_id) REFERENCES lineage_sources(id) NOT ENFORCED
)""",
        "report_lineage",
    ),
    (
        """CREATE TABLE [report_videos] (
    [id]            BIGINT IDENTITY NOT NULL,
    [report_id]     UNIQUEIDENTIFIER  NOT NULL,
    [title]         VARCHAR(255)     NOT NULL,
    [embed_url]     VARCHAR(2048)    NOT NULL,
    [display_order] INT               NOT NULL,
    CONSTRAINT pk_report_videos PRIMARY KEY NONCLUSTERED (id) NOT ENFORCED,
    CONSTRAINT fk_report_videos_catalog FOREIGN KEY (report_id) REFERENCES catalog_sync(report_id) NOT ENFORCED
)""",
        "report_videos",
    ),
    (
        """CREATE TABLE [log_events_archive] (
    [user_email]      VARCHAR(255)    NOT NULL,
    [workspace_id]    UNIQUEIDENTIFIER NOT NULL,
    [week_start_date] DATETIME2(6)        NOT NULL,
    [home_view_count] INT              NOT NULL,
    [launch_count]    INT              NOT NULL,
    [first_seen_at]   DATETIME2(6)        NOT NULL,
    [last_seen_at]    DATETIME2(6)        NOT NULL,
    CONSTRAINT pk_log_events_archive PRIMARY KEY NONCLUSTERED (user_email, workspace_id, week_start_date) NOT ENFORCED
)""",
        "log_events_archive",
    ),
    (
        """CREATE TABLE [log_events_daily] (
    [event_id]          BIGINT IDENTITY NOT NULL,
    [event_at]          DATETIME2(6)         NOT NULL,
    [event_type]        VARCHAR(32)      NOT NULL,
    [user_email]        VARCHAR(255)     NOT NULL,
    [user_display_name] VARCHAR(255)     NOT NULL,
    [workspace_id]      UNIQUEIDENTIFIER  NULL,
    [report_id]         UNIQUEIDENTIFIER  NULL,
    [source_page]       VARCHAR(32)      NULL,
    CONSTRAINT pk_log_events_daily PRIMARY KEY NONCLUSTERED (event_id) NOT ENFORCED
)""",
        "log_events_daily",
    ),
    (
        "CREATE INDEX ix_log_events_daily_event_at ON log_events_daily (event_at)",
        "idx log_events_daily.event_at",
    ),
    (
        "CREATE INDEX ix_log_events_daily_user_email ON log_events_daily (user_email)",
        "idx log_events_daily.user_email",
    ),
    (
        """CREATE TABLE [mdp_status_log] (
    [id]             BIGINT IDENTITY NOT NULL,
    [session_name]   VARCHAR(255)     NOT NULL,
    [session_status] VARCHAR(32)      NOT NULL,
    [is_operational] BIT               NOT NULL,
    [built_at]       DATETIME2(6)         NOT NULL,
    CONSTRAINT pk_mdp_status_log PRIMARY KEY NONCLUSTERED (id) NOT ENFORCED
)""",
        "mdp_status_log",
    ),
    (
        "CREATE INDEX ix_mdp_status_log_built_at ON mdp_status_log (built_at)",
        "idx mdp_status_log.built_at",
    ),
    (
        """CREATE TABLE [report_documents] (
    [doc_id]         UNIQUEIDENTIFIER NOT NULL,
    [report_id]      UNIQUEIDENTIFIER NOT NULL,
    [document_name]  VARCHAR(512)    NOT NULL,
    [sharepoint_url] VARCHAR(2048)   NOT NULL,
    [doc_type]       VARCHAR(16)     NOT NULL,
    [modified_at]    DATETIME2(6)        NOT NULL,
    [synced_at]      DATETIME2(6)        NOT NULL,
    CONSTRAINT pk_report_documents PRIMARY KEY NONCLUSTERED (doc_id) NOT ENFORCED,
    CONSTRAINT fk_report_documents_catalog FOREIGN KEY (report_id) REFERENCES catalog_sync(report_id) NOT ENFORCED,
    CONSTRAINT uq_doc_report_url UNIQUE NONCLUSTERED (report_id, sharepoint_url) NOT ENFORCED
)""",
        "report_documents",
    ),
    (
        "CREATE INDEX ix_report_documents_report_id ON report_documents (report_id)",
        "idx report_documents.report_id",
    ),
    (
        "CREATE INDEX ix_report_documents_modified_at ON report_documents (modified_at)",
        "idx report_documents.modified_at",
    ),
]


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "mssql":
        # SQLite (dev/test): migrations 0001-0005 already created the schema.
        return

    for stmt, description in _FABRIC_TABLES:
        op.execute(stmt)


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "mssql":
        return

    for table in [
        "report_documents",
        "report_videos",
        "report_lineage",
        "report_metadata",
        "log_events_daily",
        "log_events_archive",
        "mdp_status_log",
        "lineage_sources",
        "domain_metadata",
        "catalog_sync",
    ]:
        op.execute(f"IF OBJECT_ID(N'[{table}]', N'U') IS NOT NULL DROP TABLE [{table}]")
