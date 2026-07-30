import uuid
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class AllowlistEntryCreate(BaseModel):
    target: str = Field(..., description="CIDR, IP, hostname, or URL pattern")
    is_exclusion: bool = False
    notes: Optional[str] = None


class AllowlistEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    target: str
    is_exclusion: bool
    notes: Optional[str] = None


class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    authorization_reference: str = Field(
        ..., description="Reference to the signed authorization/engagement letter"
    )
    allowlist_entries: List[AllowlistEntryCreate] = Field(default_factory=list)


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    authorization_reference: str
    is_active: bool
    allowlist_entries: List[AllowlistEntryRead] = Field(default_factory=list)
