"""
RetestRun: records a single retest cycle -- re-running a scan profile
against the same/remediated asset and comparing against a stored baseline
scan job. Per-finding results are reflected on Finding.retest_status /
Finding.baseline_finding_id; this table tracks the run itself.
"""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.scan_job import ScanJob
    from app.models.user import User


class RetestRun(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "retest_runs"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    baseline_scan_job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("scan_jobs.id"), nullable=False)
    current_scan_job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("scan_jobs.id"), nullable=False)
    initiated_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    resolved_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    still_open_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    new_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["Project"] = relationship("Project")
    baseline_scan_job: Mapped["ScanJob"] = relationship("ScanJob", foreign_keys=[baseline_scan_job_id])
    current_scan_job: Mapped["ScanJob"] = relationship("ScanJob", foreign_keys=[current_scan_job_id])
    initiated_by: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return f"<RetestRun project={self.project_id} resolved={self.resolved_count} new={self.new_count}>"
