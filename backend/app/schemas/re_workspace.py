"""
Schemas for the Reverse Engineering workspace. Note there is deliberately
no field anywhere in this module for exploit code, payloads, or weaponized
output -- only observational evidence, matching the RE evidence schema in
the project proposal (Section 14).
"""
import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import REConclusion


class REArtifactIntake(BaseModel):
    filename: str
    sha256_hash: str = Field(..., min_length=64, max_length=64)
    source_asset_description: str = Field(
        ..., description="Which authorized lab asset this artifact was collected from, and how"
    )


class REStaticAnalysisUpdate(BaseModel):
    static_analysis_notes: Optional[str] = None
    functions_reviewed: Optional[List[str]] = None
    extracted_symbols: Optional[List[str]] = None
    flagged_dangerous_calls: Optional[List[str]] = None


class REDynamicSessionSubmit(BaseModel):
    """
    Submitting dynamic-analysis evidence. `sandbox_isolation_confirmed` is
    required and is hard-checked server-side (fail closed) -- see
    services/re_workspace_service.py::record_dynamic_session.
    """
    sandbox_isolation_confirmed: bool
    sandbox_session_log_ref: str
    sandbox_observed_behavior: str
    sandbox_screenshots_ref: Optional[List[str]] = None


class REConclusionUpdate(BaseModel):
    conclusion: REConclusion
    conclusion_reasoning: str = Field(..., min_length=1)
    suspected_vulnerability_class: Optional[str] = None


class REArtifactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    finding_id: uuid.UUID
    filename: str
    sha256_hash: str
    source_asset_description: str
    collected_at: datetime
    static_analysis_notes: Optional[str] = None
    dynamic_analysis_performed: bool
    sandbox_isolation_confirmed: bool
    conclusion: REConclusion
    conclusion_reasoning: Optional[str] = None
    suspected_vulnerability_class: Optional[str] = None
