import uuid
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class AssetCreate(BaseModel):
    ip_address: Optional[str] = None
    hostname: Optional[str] = None
    operating_system: Optional[str] = None
    criticality: int = 3


class AssetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    project_id: uuid.UUID
    ip_address: Optional[str] = None
    hostname: Optional[str] = None
    operating_system: Optional[str] = None
    open_ports: Optional[List[int]] = None
    services: Optional[Dict] = None
    criticality: int
    risk_score: Optional[float] = None
