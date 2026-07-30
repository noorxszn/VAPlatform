"""
ScanJob: a single orchestrated execution of one tool against allowlisted
targets, dispatched via Celery. RawToolOutput stores the tool's native
output (XML/JSON) verbatim for audit/reparse purposes, separate from the
normalized Finding records that get parsed out of it.
"""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String, Table, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import ScanJobStatus, ScanTool
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.asset import Asset
    from app.models.project import Project
    from app.models.user import User

# Many-to-many: a scan job can target/produce multiple assets
scan_job_assets = Table(
    "scan_job_assets",
    Base.metadata,
    Column("scan_job_id", UUID(as_uuid=True), ForeignKey("scan_jobs.id", ondelete="CASCADE"), primary_key=True),
    Column("asset_id", UUID(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"), primary_key=True),
)


class ScanJob(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "scan_jobs"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    initiated_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    tool: Mapped[ScanTool] = mapped_column(Enum(ScanTool, name="scan_tool"), nullable=False)
    profile_name: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="Named safe scan profile, e.g. 'safe-discovery', 'passive-web'"
    )
    target_spec: Mapped[str] = mapped_column(Text, nullable=False, comment="Resolved, allowlist-validated targets")

    status: Mapped[ScanJobStatus] = mapped_column(
        Enum(ScanJobStatus, name="scan_job_status"), nullable=False, default=ScanJobStatus.QUEUED
    )
    celery_task_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=900, nullable=False)

    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    log_output: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship("Project", back_populates="scan_jobs")
    initiated_by: Mapped["User"] = relationship("User", foreign_keys=[initiated_by_id])
    assets: Mapped[List["Asset"]] = relationship(
        "Asset", secondary=scan_job_assets, back_populates="scan_jobs"
    )
    raw_outputs: Mapped[List["RawToolOutput"]] = relationship(
        "RawToolOutput", back_populates="scan_job", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<ScanJob {self.tool} {self.status}>"


class RawToolOutput(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Verbatim tool output, retained for audit + re-parsing without a re-scan."""
    __tablename__ = "raw_tool_outputs"

    scan_job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("scan_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    format: Mapped[str] = mapped_column(String(20), nullable=False, comment="xml | json | csv")
    storage_ref: Mapped[str] = mapped_column(
        String(500), nullable=False, comment="Path/URI to the stored raw output blob"
    )
    parser_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    parsed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    scan_job: Mapped["ScanJob"] = relationship("ScanJob", back_populates="raw_outputs")

    def __repr__(self) -> str:
        return f"<RawToolOutput {self.format} for job={self.scan_job_id}>"
