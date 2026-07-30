"""
REArtifact: reverse-engineering evidence attached to a Finding.

IMPORTANT SCOPE NOTE (see proposal Section 8):
This model stores only observational evidence -- hashes, static-analysis
notes, extracted strings/symbols, and sandbox *observation* logs. It has
no field for storing runnable exploit code or payloads, and the service
layer that writes to this table must never populate one. Dynamic analysis
is sandbox-only and `sandbox_isolation_confirmed` must be True before any
dynamic session evidence is accepted -- the API layer enforces a hard
fail-closed check on this flag (see services/re_workspace_service.py).
"""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import REConclusion
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.finding import Finding
    from app.models.user import User


class REArtifact(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "re_artifacts"

    finding_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    collected_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # --- Identity ---
    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_asset_description: Mapped[str] = mapped_column(
        String(500), nullable=False,
        comment="Which authorized lab asset this artifact was collected from, and how"
    )
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    storage_ref: Mapped[str] = mapped_column(
        String(500), nullable=False, comment="Read-only evidence storage path for the artifact itself"
    )

    # --- Static analysis ---
    static_analysis_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    functions_reviewed: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    extracted_strings_ref: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    extracted_symbols: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    flagged_dangerous_calls: Mapped[Optional[list]] = mapped_column(
        JSONB, nullable=True, comment="e.g. unchecked strcpy, format-string sinks -- for remediation notes"
    )

    # --- Controlled dynamic analysis (sandbox only) ---
    dynamic_analysis_performed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sandbox_isolation_confirmed: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False,
        comment="MUST be True before any dynamic evidence is accepted; enforced fail-closed in the service layer"
    )
    sandbox_session_log_ref: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    sandbox_observed_behavior: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sandbox_screenshots_ref: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)

    # --- Analyst conclusion ---
    conclusion: Mapped[REConclusion] = mapped_column(
        Enum(REConclusion, name="re_conclusion"), nullable=False, default=REConclusion.NOT_YET_ANALYZED
    )
    conclusion_reasoning: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    suspected_vulnerability_class: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, comment="e.g. buffer overflow, unsafe deserialization, hardcoded credential"
    )

    finding: Mapped["Finding"] = relationship("Finding", back_populates="re_artifacts")
    collected_by: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return f"<REArtifact {self.filename} conclusion={self.conclusion}>"
