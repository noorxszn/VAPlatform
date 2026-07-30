import uuid
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from app.models.enums import ScanJobStatus, ScanTool


class ScanJobCreate(BaseModel):
    tool: ScanTool
    profile_name: str
    targets: List[str]  # pre-resolution; validated against allowlist server-side
    timeout_seconds: int = 900


class ScanJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    project_id: uuid.UUID
    tool: ScanTool
    profile_name: str
    target_spec: str
    status: ScanJobStatus
    error_message: Optional[str] = None
