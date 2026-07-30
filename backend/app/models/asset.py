"""
Asset model -- inventory entries within a project (a host, discovered
either manually or from scan output).
"""
import uuid
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.finding import Finding
    from app.models.project import Project
    from app.models.scan_job import ScanJob


class Asset(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "assets"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True, index=True)
    hostname: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    operating_system: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    open_ports: Mapped[Optional[list]] = mapped_column(ARRAY(Integer), nullable=True)
    services: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, comment="port -> {service, version, banner}"
    )
    criticality: Mapped[int] = mapped_column(
        Integer, default=3, comment="1 (low) - 5 (critical), used in prioritization score"
    )
    risk_score: Mapped[Optional[float]] = mapped_column(nullable=True)

    project: Mapped["Project"] = relationship("Project", back_populates="assets")
    findings: Mapped[List["Finding"]] = relationship("Finding", back_populates="asset")
    scan_jobs: Mapped[List["ScanJob"]] = relationship(
        "ScanJob", secondary="scan_job_assets", back_populates="assets"
    )

    def __repr__(self) -> str:
        return f"<Asset {self.hostname or self.ip_address}>"
