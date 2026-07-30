"""
Enrichment: cached third-party vulnerability intelligence (NVD, CISA KEV,
FIRST EPSS) attached to a Finding's CVE. One row per finding -- refreshed
on a TTL rather than fetched live on every page load.
"""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.finding import Finding


class Enrichment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "enrichment"

    finding_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )

    # --- NVD ---
    nvd_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    nvd_cvss_vector: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    nvd_cvss_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    nvd_cwe_ids: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    nvd_references: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    nvd_fetched_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # --- CISA KEV ---
    is_kev: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    kev_date_added: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    kev_due_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    kev_fetched_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # --- FIRST EPSS ---
    epss_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    epss_percentile: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    epss_fetched_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    fetch_error: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Set when a source was unavailable; workflow degrades gracefully"
    )

    finding: Mapped["Finding"] = relationship("Finding", back_populates="enrichment")

    def __repr__(self) -> str:
        return f"<Enrichment finding={self.finding_id} kev={self.is_kev} epss={self.epss_score}>"
