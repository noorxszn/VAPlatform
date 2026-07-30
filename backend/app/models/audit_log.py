"""
AuditLogEntry: append-only record of every consequential action in the
system. Rows are never updated or deleted by application code -- the
repository layer only ever INSERTs here (see repositories/audit_repository.py).
"""
import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import AuditAction
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class AuditLogEntry(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "audit_log_entries"

    actor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True,
        comment="Null for system-initiated actions"
    )
    action: Mapped[AuditAction] = mapped_column(Enum(AuditAction, name="audit_action"), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False, comment="e.g. 'finding', 'project'")
    entity_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    details: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, comment="Structured context, e.g. {from_status, to_status, reason}"
    )
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)

    actor: Mapped[Optional["User"]] = relationship("User", back_populates="audit_entries", foreign_keys=[actor_id])

    def __repr__(self) -> str:
        return f"<AuditLogEntry {self.action} {self.entity_type}={self.entity_id}>"
