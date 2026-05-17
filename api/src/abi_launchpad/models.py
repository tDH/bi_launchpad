from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from abi_launchpad.db import Base


class CatalogSync(Base):
    """Synced from Fabric every night. Treat as read-only from the API."""

    __tablename__ = "catalog_sync"

    report_id: Mapped[UUID] = mapped_column(primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(index=True)
    workspace_name: Mapped[str] = mapped_column(String(255))
    app_url: Mapped[str] = mapped_column(String(1024))
    report_name: Mapped[str] = mapped_column(String(255))
    report_url: Mapped[str] = mapped_column(String(1024))
    last_refresh_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_refresh_status: Mapped[str] = mapped_column(String(32))
    synced_at: Mapped[datetime] = mapped_column(DateTime)


class DomainMetadata(Base):
    __tablename__ = "domain_metadata"

    workspace_id: Mapped[UUID] = mapped_column(primary_key=True)
    approved: Mapped[bool] = mapped_column(Boolean, default=False)
    summary: Mapped[str | None] = mapped_column(Text)
    banner_image_url: Mapped[str | None] = mapped_column(String(1024))
    docs_url: Mapped[str | None] = mapped_column(String(1024))
    sharepoint_folder_id: Mapped[str | None] = mapped_column(String(255))
    app_id: Mapped[str | None] = mapped_column(String(255))


class ReportMetadata(Base):
    __tablename__ = "report_metadata"

    report_id: Mapped[UUID] = mapped_column(
        ForeignKey("catalog_sync.report_id"), primary_key=True
    )
    summary: Mapped[str | None] = mapped_column(Text)
    documentation_url: Mapped[str | None] = mapped_column(String(1024))
    certification_status: Mapped[str | None] = mapped_column(String(64))
    sharepoint_folder_id: Mapped[str | None] = mapped_column(String(255))


class LineageSource(Base):
    __tablename__ = "lineage_sources"
    __table_args__ = {"implicit_returning": False}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)
    icon_url: Mapped[str | None] = mapped_column(String(1024))
    display_order: Mapped[int] = mapped_column(Integer, default=0)


class ReportLineage(Base):
    __tablename__ = "report_lineage"

    report_id: Mapped[UUID] = mapped_column(
        ForeignKey("catalog_sync.report_id"), primary_key=True
    )
    lineage_source_id: Mapped[int] = mapped_column(
        ForeignKey("lineage_sources.id"), primary_key=True
    )

    source: Mapped[LineageSource] = relationship()


class ReportVideo(Base):
    __tablename__ = "report_videos"
    __table_args__ = {"implicit_returning": False}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[UUID] = mapped_column(ForeignKey("catalog_sync.report_id"))
    title: Mapped[str] = mapped_column(String(255))
    embed_url: Mapped[str] = mapped_column(String(2048))
    display_order: Mapped[int] = mapped_column(Integer, default=0)


class ReportDocument(Base):
    __tablename__ = "report_documents"

    doc_id: Mapped[UUID] = mapped_column(primary_key=True)
    report_id: Mapped[UUID] = mapped_column(
        ForeignKey("catalog_sync.report_id"), index=True
    )
    document_name: Mapped[str] = mapped_column(String(512))
    sharepoint_url: Mapped[str] = mapped_column(String(2048))
    doc_type: Mapped[str] = mapped_column(String(16))  # docx | pptx | xlsx | pdf | other
    modified_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime)

    __table_args__ = (
        UniqueConstraint("report_id", "sharepoint_url", name="uq_doc_report_url"),
    )


class LogEventDaily(Base):
    __tablename__ = "log_events_daily"
    __table_args__ = {"implicit_returning": False}

    event_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    event_type: Mapped[str] = mapped_column(String(32))  # 'home_view' | 'launch_click'
    user_email: Mapped[str] = mapped_column(String(255), index=True)
    user_display_name: Mapped[str] = mapped_column(String(255))
    workspace_id: Mapped[UUID | None] = mapped_column()
    report_id: Mapped[UUID | None] = mapped_column()
    source_page: Mapped[str | None] = mapped_column(String(32))


class MdpStatusLog(Base):
    __tablename__ = "mdp_status_log"
    __table_args__ = {"implicit_returning": False}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_name: Mapped[str] = mapped_column(String(255))
    session_status: Mapped[str] = mapped_column(String(32))  # Successful | Warning
    is_operational: Mapped[bool] = mapped_column(Boolean)
    built_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class LogEventArchive(Base):
    __tablename__ = "log_events_archive"

    user_email: Mapped[str] = mapped_column(String(255), primary_key=True)
    workspace_id: Mapped[UUID | None] = mapped_column(primary_key=True)
    week_start_date: Mapped[datetime] = mapped_column(DateTime, primary_key=True)
    home_view_count: Mapped[int] = mapped_column(Integer, default=0)
    launch_count: Mapped[int] = mapped_column(Integer, default=0)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime)
