"""
User model. Passwords are never stored in plaintext -- only bcrypt hashes
(see app.security.password). Role determines RBAC scope (see security/rbac.py).
"""
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import UserRole
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.audit_log import AuditLogEntry
    from app.models.finding import Finding


class User(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole, name="user_role"), nullable=False, default=UserRole.READ_ONLY)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mfa_secret: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    audit_entries: Mapped[List["AuditLogEntry"]] = relationship(
        "AuditLogEntry", back_populates="actor", foreign_keys="AuditLogEntry.actor_id"
    )
    reviewed_findings: Mapped[List["Finding"]] = relationship(
        "Finding", back_populates="reviewer", foreign_keys="Finding.reviewer_id"
    )

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"
