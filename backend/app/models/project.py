"""
Project + AllowlistEntry models.

A Project scopes everything else: assets, scan jobs, findings all hang off
a project. AllowlistEntry is the hard scope boundary -- pre-scan validation
checks every requested target against these entries before any tool runs.
"""
import uuid
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.asset import Asset
    from app.models.scan_job import ScanJob


class Project(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    authorization_reference: Mapped[str] = mapped_column(
        String(500), nullable=False,
        comment="Reference to the signed authorization/engagement letter for this assessment"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    allowlist_entries: Mapped[List["AllowlistEntry"]] = relationship(
        "AllowlistEntry", back_populates="project", cascade="all, delete-orphan"
    )
    assets: Mapped[List["Asset"]] = relationship(
        "Asset", back_populates="project", cascade="all, delete-orphan"
    )
    scan_jobs: Mapped[List["ScanJob"]] = relationship(
        "ScanJob", back_populates="project", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Project {self.name}>"


class AllowlistEntry(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    A single authorized target or exclusion within a project's scope.
    `is_exclusion=True` entries carve out sub-ranges/hosts that must NOT
    be scanned even if they fall inside a broader allowlisted range.
    """
    __tablename__ = "allowlist_entries"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target: Mapped[str] = mapped_column(
        String(255), nullable=False,
        comment="CIDR, IP, hostname, or URL pattern"
    )
    is_exclusion: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship("Project", back_populates="allowlist_entries")

    def __repr__(self) -> str:
        kind = "EXCLUSION" if self.is_exclusion else "ALLOW"
        return f"<AllowlistEntry {kind} {self.target}>"
