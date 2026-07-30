import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.enums import FindingStatus
from app.models.evidence import Evidence, EvidenceType
from app.models.user import User
from app.schemas.finding import (
    EvidenceCreate,
    FindingRead,
    FindingSeverityOverride,
    FindingStatusUpdate,
)
from app.security.rbac import require_any_authenticated, require_review_access, require_write_access
from app.services import finding_service
from app.services.enrichment_service import enrich_finding
from app.services.prioritization_service import compute_priority_score
from app.services.upload_service import save_upload

router = APIRouter(prefix="/findings", tags=["findings"])


@router.post("/{finding_id}/evidence/upload", dependencies=[Depends(require_write_access)])
async def upload_evidence(
    finding_id: uuid.UUID,
    file: Optional[UploadFile] = File(None),
    evidence_type: str = Form(...),
    content: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Attach evidence to a finding. Either a file (screenshot, attachment,
    request/response capture) or free-text `content` (analyst note), or
    both, may be supplied.
    """
    storage_ref = None
    if file is not None:
        storage_ref, _sha256, _size = await save_upload(file, subdir=f"evidence/{finding_id}")

    evidence = Evidence(
        finding_id=finding_id,
        added_by_id=current_user.id,
        evidence_type=EvidenceType(evidence_type),
        storage_ref=storage_ref,
        content=content,
    )
    db.add(evidence)
    await db.commit()
    await db.refresh(evidence)

    from app.models.enums import AuditAction
    from app.repositories import audit_repository
    await audit_repository.record(
        db, AuditAction.EVIDENCE_ADDED, entity_type="finding", entity_id=finding_id,
        actor_id=current_user.id, details={"evidence_type": evidence_type, "has_file": file is not None},
    )

    return {"id": evidence.id, "evidence_type": evidence.evidence_type.value, "storage_ref": evidence.storage_ref}


@router.get("", response_model=list[FindingRead], dependencies=[Depends(require_any_authenticated)])
async def list_findings(
    project_id: Optional[uuid.UUID] = None,
    status_filter: Optional[FindingStatus] = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
):
    return await finding_service.list_findings(db, project_id, status_filter)


@router.get("/{finding_id}", response_model=FindingRead, dependencies=[Depends(require_any_authenticated)])
async def get_finding(finding_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await finding_service.get_finding(db, finding_id)


@router.patch("/{finding_id}/status", response_model=FindingRead, dependencies=[Depends(require_review_access)])
async def update_finding_status(
    finding_id: uuid.UUID, payload: FindingStatusUpdate, db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_review_access),
):
    return await finding_service.update_status(db, finding_id, payload.status, current_user.id, payload.reason)


@router.patch("/{finding_id}/severity", response_model=FindingRead, dependencies=[Depends(require_review_access)])
async def override_finding_severity(
    finding_id: uuid.UUID, payload: FindingSeverityOverride, db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_review_access),
):
    return await finding_service.override_severity(db, finding_id, payload.severity, current_user.id, payload.reason)


@router.post("/{finding_id}/enrich", dependencies=[Depends(require_write_access)])
async def trigger_enrichment(finding_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    enrichment = await enrich_finding(db, finding_id)
    if enrichment is None:
        return {"detail": "Finding has no CVE to enrich, or was not found."}
    return {
        "is_kev": enrichment.is_kev,
        "epss_score": enrichment.epss_score,
        "nvd_cvss_score": enrichment.nvd_cvss_score,
        "fetch_error": enrichment.fetch_error,
    }


@router.post("/{finding_id}/priority-preview", dependencies=[Depends(require_any_authenticated)])
async def preview_priority(
    finding_id: uuid.UUID,
    asset_criticality: int = 3,
    analyst_confidence: float = 0.7,
    db: AsyncSession = Depends(get_db),
):
    finding = await finding_service.get_finding(db, finding_id)
    is_kev = finding.enrichment.is_kev if finding.enrichment else False
    epss_score = finding.enrichment.epss_score if finding.enrichment else None
    breakdown = compute_priority_score(
        cvss_score=finding.cvss_score, is_kev=is_kev, epss_score=epss_score,
        asset_criticality=asset_criticality, analyst_confidence=analyst_confidence,
    )
    return {"total_score": breakdown.total_score, "components": breakdown.components, "explanation": breakdown.explanation}
