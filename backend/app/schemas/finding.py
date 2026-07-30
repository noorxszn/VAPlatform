import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import FindingSeverity, FindingStatus


class FindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    asset_id: uuid.UUID
    title: str
    description: Optional[str] = None
    port: Optional[int] = None
    protocol: Optional[str] = None
    endpoint: Optional[str] = None
    source_tool: str
    cve_id: Optional[str] = None
    cvss_score: Optional[float] = None
    status: FindingStatus
    severity: FindingSeverity
    priority_score: Optional[float] = None
    priority_explanation: Optional[str] = None
    first_seen: datetime
    last_seen: datetime


class FindingStatusUpdate(BaseModel):
    status: FindingStatus
    reason: Optional[str] = Field(
        None, description="Required for status changes that represent an override decision"
    )


class FindingSeverityOverride(BaseModel):
    severity: FindingSeverity
    reason: str = Field(..., min_length=1, description="Mandatory reason for manual override")


class EvidenceCreate(BaseModel):
    evidence_type: str
    content: Optional[str] = None
    storage_ref: Optional[str] = None
