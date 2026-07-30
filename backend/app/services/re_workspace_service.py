"""
Reverse Engineering workspace service.

SCOPE ENFORCEMENT (proposal Section 8.3-8.4):
  - This module only ever writes observational fields onto REArtifact --
    static notes, extracted strings/symbols, sandbox observation logs.
    There is no code path here that stores or returns executable/exploit
    content.
  - `record_dynamic_session` hard-fails (raises, does not proceed) if
    `sandbox_isolation_confirmed` is not True. This mirrors the proposal's
    failure-case test: "sandbox session that fails to isolate must hard-fail
    closed, not proceed."
  - All RE evidence lands in the same FindingStatus.PENDING workflow as any
    other finding -- there's no separate, unreviewed output path.
"""
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.artifact import REArtifact
from app.models.enums import AuditAction, REConclusion
from app.repositories import audit_repository
from app.schemas.re_workspace import (
    REArtifactIntake,
    REConclusionUpdate,
    REDynamicSessionSubmit,
    REStaticAnalysisUpdate,
)


async def intake_artifact(
    db: AsyncSession, finding_id: uuid.UUID, payload: REArtifactIntake, storage_ref: str, actor_id: uuid.UUID
) -> REArtifact:
    artifact = REArtifact(
        finding_id=finding_id,
        collected_by_id=actor_id,
        filename=payload.filename,
        sha256_hash=payload.sha256_hash.lower(),
        source_asset_description=payload.source_asset_description,
        collected_at=datetime.now(timezone.utc),
        storage_ref=storage_ref,
        conclusion=REConclusion.NOT_YET_ANALYZED,
    )
    db.add(artifact)
    await db.commit()
    await db.refresh(artifact)

    await audit_repository.record(
        db, AuditAction.RE_EVIDENCE_ADDED, entity_type="re_artifact", entity_id=artifact.id,
        actor_id=actor_id, details={"stage": "intake", "sha256": artifact.sha256_hash},
    )
    return artifact


async def _get_artifact_or_404(db: AsyncSession, artifact_id: uuid.UUID) -> REArtifact:
    result = await db.execute(select(REArtifact).where(REArtifact.id == artifact_id))
    artifact = result.scalar_one_or_none()
    if artifact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="RE artifact not found")
    return artifact


async def update_static_analysis(
    db: AsyncSession, artifact_id: uuid.UUID, payload: REStaticAnalysisUpdate, actor_id: uuid.UUID
) -> REArtifact:
    artifact = await _get_artifact_or_404(db, artifact_id)

    artifact.static_analysis_notes = payload.static_analysis_notes or artifact.static_analysis_notes
    if payload.functions_reviewed is not None:
        artifact.functions_reviewed = payload.functions_reviewed
    if payload.extracted_symbols is not None:
        artifact.extracted_symbols = payload.extracted_symbols
    if payload.flagged_dangerous_calls is not None:
        artifact.flagged_dangerous_calls = payload.flagged_dangerous_calls

    await db.commit()
    await db.refresh(artifact)

    await audit_repository.record(
        db, AuditAction.RE_EVIDENCE_ADDED, entity_type="re_artifact", entity_id=artifact.id,
        actor_id=actor_id, details={"stage": "static_analysis"},
    )
    return artifact


async def record_dynamic_session(
    db: AsyncSession, artifact_id: uuid.UUID, payload: REDynamicSessionSubmit, actor_id: uuid.UUID
) -> REArtifact:
    artifact = await _get_artifact_or_404(db, artifact_id)

    # HARD FAIL-CLOSED CHECK -- do not relax this. If isolation cannot be
    # confirmed, no dynamic evidence is recorded and the session is logged
    # as a failed-isolation audit event instead.
    if not payload.sandbox_isolation_confirmed:
        await audit_repository.record(
            db, AuditAction.RE_SANDBOX_SESSION_FAILED_ISOLATION, entity_type="re_artifact",
            entity_id=artifact.id, actor_id=actor_id,
            details={"reason": "sandbox_isolation_confirmed was False; session evidence rejected"},
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Dynamic analysis evidence rejected: sandbox isolation could not be confirmed. "
                "Per platform policy this fails closed -- re-run the session only once the sandbox "
                "is verified to have no internet route and no route back to the application or lab network."
            ),
        )

    artifact.dynamic_analysis_performed = True
    artifact.sandbox_isolation_confirmed = True
    artifact.sandbox_session_log_ref = payload.sandbox_session_log_ref
    artifact.sandbox_observed_behavior = payload.sandbox_observed_behavior
    artifact.sandbox_screenshots_ref = payload.sandbox_screenshots_ref

    await db.commit()
    await db.refresh(artifact)

    await audit_repository.record(
        db, AuditAction.RE_SANDBOX_SESSION_STARTED, entity_type="re_artifact", entity_id=artifact.id,
        actor_id=actor_id, details={"stage": "dynamic_analysis_recorded"},
    )
    return artifact


async def update_conclusion(
    db: AsyncSession, artifact_id: uuid.UUID, payload: REConclusionUpdate, actor_id: uuid.UUID
) -> REArtifact:
    artifact = await _get_artifact_or_404(db, artifact_id)

    artifact.conclusion = payload.conclusion
    artifact.conclusion_reasoning = payload.conclusion_reasoning
    artifact.suspected_vulnerability_class = payload.suspected_vulnerability_class

    await db.commit()
    await db.refresh(artifact)

    await audit_repository.record(
        db, AuditAction.RE_EVIDENCE_ADDED, entity_type="re_artifact", entity_id=artifact.id,
        actor_id=actor_id,
        details={"stage": "conclusion", "conclusion": payload.conclusion.value},
    )
    return artifact
