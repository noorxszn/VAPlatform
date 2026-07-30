"""
Evidence: supporting material an analyst attaches to a Finding during
verification (screenshots, request/response captures, free-text notes).
This is distinct from REArtifact, which captures reverse-engineering-
specific evidence with its own stricter schema.
"""
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.finding import Finding
    from app.models.user import User

import enum


class EvidenceType(str, enum.Enum):
    SCREENSHOT = "screenshot"
    REQUEST_RESPONSE = "request_response"
    COMMAND_OUTPUT = "command_output"
    NOTE = "note"
    ATTACHMENT = "attachment"


class Evidence(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "evidence"

    finding_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    added_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    evidence_type: Mapped[EvidenceType] = mapped_column(Enum(EvidenceType, name="evidence_type"), nullable=False)
    storage_ref: Mapped[str] = mapped_column(
        String(500), nullable=True, comment="Path/URI for file-based evidence (screenshots, attachments)"
    )
    content: Mapped[str] = mapped_column(Text, nullable=True, comment="Inline text for notes/command output")

    finding: Mapped["Finding"] = relationship("Finding", back_populates="evidence_items")
    added_by: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return f"<Evidence {self.evidence_type} for finding={self.finding_id}>"
