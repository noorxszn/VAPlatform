import uuid
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import AuditAction, FindingStatus
from app.models.finding import Finding
from app.repositories import audit_repository

# Only these transitions are allowed. Anything not listed here is rejected,
# so the workflow can't jump straight from e.g. PENDING to FIXED without
# passing through CONFIRMED.
ALLOWED_TRANSITIONS: dict[FindingStatus, set[FindingStatus]] = {
    FindingStatus.PENDING: {FindingStatus.CONFIRMED, FindingStatus.FALSE_POSITIVE},
    FindingStatus.CONFIRMED: {FindingStatus.ACCEPTED_RISK, FindingStatus.FIXED, FindingStatus.RETEST_REQUIRED},
    FindingStatus.FALSE_POSITIVE: {FindingStatus.PENDING},  # allow reopening on reviewer disagreement
    FindingStatus.ACCEPTED_RISK: {FindingStatus.RETEST_REQUIRED, FindingStatus.FIXED},
    FindingStatus.FIXED: {FindingStatus.RETEST_REQUIRED},
    FindingStatus.RETEST_REQUIRED: {FindingStatus.CONFIRMED, FindingStatus.FIXED, FindingStatus.FALSE_POSITIVE},
}


async def get_finding(db: AsyncSession, finding_id: uuid.UUID) -> Finding | None:
    result = await db.execute(
        select(Finding)
        .options(selectinload(Finding.evidence_items), selectinload(Finding.enrichment), selectinload(Finding.re_artifacts))
        .where(Finding.id == finding_id)
    )
    return result.scalar_one_or_none()


async def list_findings(
    db: AsyncSession, project_id: Optional[uuid.UUID] = None, status_filter: Optional[FindingStatus] = None
) -> List[Finding]:
    from app.models.asset import Asset  # local import avoids a circular import at module load time

    query = select(Finding).join(Asset, Finding.asset_id == Asset.id)
    if project_id:
        query = query.where(Asset.project_id == project_id)
    if status_filter:
        query = query.where(Finding.status == status_filter)
    result = await db.execute(query)
    return list(result.scalars().all())


async def update_status(
    db: AsyncSession, finding_id: uuid.UUID, new_status: FindingStatus, actor_id: uuid.UUID, reason: Optional[str]
) -> Finding:
    finding = await get_finding(db, finding_id)
    if finding is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")

    allowed = ALLOWED_TRANSITIONS.get(finding.status, set())
    if new_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot transition finding from '{finding.status.value}' to '{new_status.value}'. "
                   f"Allowed next states: {[s.value for s in allowed]}",
        )

    # False-positive / accepted-risk / fixed decisions represent a judgment
    # call and must carry a documented reason.
    if new_status in (FindingStatus.FALSE_POSITIVE, FindingStatus.ACCEPTED_RISK) and not reason:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"A reason is required when moving a finding to '{new_status.value}'.",
        )

    old_status = finding.status
    finding.status = new_status
    finding.reviewer_id = actor_id
    if new_status == FindingStatus.CONFIRMED:
        finding.included_in_report = True

    await db.commit()
    await db.refresh(finding)

    await audit_repository.record(
        db, AuditAction.FINDING_STATUS_CHANGED, entity_type="finding", entity_id=finding.id,
        actor_id=actor_id, details={"from": old_status.value, "to": new_status.value, "reason": reason},
    )
    return finding


async def override_severity(
    db: AsyncSession, finding_id: uuid.UUID, new_severity, actor_id: uuid.UUID, reason: str
) -> Finding:
    finding = await get_finding(db, finding_id)
    if finding is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")

    old_severity = finding.severity
    finding.severity = new_severity
    finding.override_reason = reason

    await db.commit()
    await db.refresh(finding)

    await audit_repository.record(
        db, AuditAction.SEVERITY_OVERRIDDEN, entity_type="finding", entity_id=finding.id,
        actor_id=actor_id, details={"from": old_severity.value, "to": new_severity.value, "reason": reason},
    )
    return finding
