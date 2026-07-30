"""
Reverse Engineering workspace API. Read-only intake/evidence endpoints
only -- there is deliberately no endpoint here that accepts or returns
executable code, exploit payloads, or artifact "execution" beyond the
observational sandbox-session evidence submission.
"""
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.artifact import REArtifact
from app.models.user import User
from app.schemas.re_workspace import (
    REArtifactIntake,
    REArtifactRead,
    REConclusionUpdate,
    REDynamicSessionSubmit,
    REStaticAnalysisUpdate,
)
from app.security.rbac import require_any_authenticated, require_write_access
from app.services import re_workspace_service
from app.services.upload_service import save_upload

router = APIRouter(prefix="/findings/{finding_id}/re-artifacts", tags=["reverse-engineering"])


@router.post("/upload", response_model=REArtifactRead, dependencies=[Depends(require_write_access)])
async def upload_artifact(
    finding_id: uuid.UUID,
    file: UploadFile = File(...),
    source_asset_description: str = Form(...),
    declared_sha256: str = Form(..., min_length=64, max_length=64),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Real artifact intake: streams the uploaded file to evidence storage,
    computes its SHA-256 server-side, and rejects the intake if it doesn't
    match the analyst-declared hash -- this catches transfer corruption or
    a mismatched artifact before it's attached as evidence.
    """
    storage_ref, computed_sha256, _size = await save_upload(file, subdir=f"re_artifacts/{finding_id}")

    if computed_sha256 != declared_sha256.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Uploaded file hash ({computed_sha256}) does not match the declared hash "
                f"({declared_sha256.lower()}). Intake rejected -- re-verify the artifact and re-upload."
            ),
        )

    payload = REArtifactIntake(
        filename=file.filename or "artifact.bin",
        sha256_hash=computed_sha256,
        source_asset_description=source_asset_description,
    )
    return await re_workspace_service.intake_artifact(db, finding_id, payload, storage_ref, current_user.id)


@router.post("", response_model=REArtifactRead, dependencies=[Depends(require_write_access)])
async def intake_artifact_metadata_only(
    finding_id: uuid.UUID, payload: REArtifactIntake, db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Metadata-only intake for cases where the artifact bytes are tracked
    elsewhere (e.g. already on an isolated analysis host) and only the
    identity/provenance record is needed here. Prefer POST /upload when
    the artifact bytes should be stored as evidence.
    """
    storage_ref = f"external-reference/{payload.sha256_hash}"
    return await re_workspace_service.intake_artifact(db, finding_id, payload, storage_ref, current_user.id)


@router.get("", response_model=list[REArtifactRead], dependencies=[Depends(require_any_authenticated)])
async def list_artifacts(finding_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(REArtifact).where(REArtifact.finding_id == finding_id))
    return list(result.scalars().all())


@router.patch(
    "/{artifact_id}/static-analysis", response_model=REArtifactRead, dependencies=[Depends(require_write_access)]
)
async def update_static_analysis(
    finding_id: uuid.UUID, artifact_id: uuid.UUID, payload: REStaticAnalysisUpdate,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(require_write_access),
):
    return await re_workspace_service.update_static_analysis(db, artifact_id, payload, current_user.id)


@router.post(
    "/{artifact_id}/dynamic-session", response_model=REArtifactRead, dependencies=[Depends(require_write_access)]
)
async def record_dynamic_session(
    finding_id: uuid.UUID, artifact_id: uuid.UUID, payload: REDynamicSessionSubmit,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(require_write_access),
):
    return await re_workspace_service.record_dynamic_session(db, artifact_id, payload, current_user.id)


@router.patch(
    "/{artifact_id}/conclusion", response_model=REArtifactRead, dependencies=[Depends(require_write_access)]
)
async def update_conclusion(
    finding_id: uuid.UUID, artifact_id: uuid.UUID, payload: REConclusionUpdate,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(require_write_access),
):
    return await re_workspace_service.update_conclusion(db, artifact_id, payload, current_user.id)
