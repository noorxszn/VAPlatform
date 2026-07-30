"""
Finding: the normalized, deduplicated output of the pipeline. Everything
else (evidence, enrichment, RE artifacts, retest comparisons) attaches to
a Finding. Status transitions are restricted to the FindingStatus enum and
every transition is expected to be paired with an AuditLogEntry.
"""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import JSON, Boolean, DateTime, Enum, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import FindingSeverity, FindingStatus, RetestStatus
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.artifact import REArtifact
    from app.models.asset import Asset
    from app.models.enrichment import Enrichment
    from app.models.evidence import Evidence
    from app.models.scan_job import RawToolOutput
    from app.models.user import User


class Finding(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "findings"

    asset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    raw_output_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("raw_tool_outputs.id"), nullable=True
    )

    # --- Identification ---
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    port: Mapped[Optional[int]] = mapped_column(nullable=True)
    protocol: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    endpoint: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    source_tool: Mapped[str] = mapped_column(String(50), nullable=False)
    source_rule_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # --- Classification ---
    cve_id: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)
    cwe_id: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    cvss_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cvss_vector: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # --- Workflow ---
    status: Mapped[FindingStatus] = mapped_column(
        Enum(FindingStatus, name="finding_status"), nullable=False, default=FindingStatus.PENDING, index=True
    )
    severity: Mapped[FindingSeverity] = mapped_column(
        Enum(FindingSeverity, name="finding_severity"), nullable=False, default=FindingSeverity.MEDIUM
    )
    reviewer_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    priority_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    priority_explanation: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Human-readable breakdown of how priority_score was computed"
    )
    override_reason: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Mandatory when severity/priority is manually overridden"
    )
    is_duplicate_of_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("findings.id"), nullable=True,
        comment="Set when this finding was merged into another as a duplicate"
    )

    # --- Retest ---
    retest_status: Mapped[RetestStatus] = mapped_column(
        Enum(RetestStatus, name="retest_status"), nullable=False, default=RetestStatus.NOT_RETESTED
    )
    baseline_finding_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("findings.id"), nullable=True
    )

    # --- Reporting ---
    included_in_report: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    references: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

    asset: Mapped["Asset"] = relationship("Asset", back_populates="findings")
    reviewer: Mapped[Optional["User"]] = relationship(
        "User", back_populates="reviewed_findings", foreign_keys=[reviewer_id]
    )
    raw_output: Mapped[Optional["RawToolOutput"]] = relationship("RawToolOutput")
    evidence_items: Mapped[List["Evidence"]] = relationship(
        "Evidence", back_populates="finding", cascade="all, delete-orphan"
    )
    enrichment: Mapped[Optional["Enrichment"]] = relationship(
        "Enrichment", back_populates="finding", uselist=False, cascade="all, delete-orphan"
    )
    re_artifacts: Mapped[List["REArtifact"]] = relationship(
        "REArtifact", back_populates="finding", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Finding {self.title} [{self.status}]>"
