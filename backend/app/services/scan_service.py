"""
Scan orchestration service. This is the enforcement point described in
proposal Section 12: "An out-of-allowlist target detected at stage 2 stops
the workflow before any scan runs." No Celery task is ever queued for a
target that fails validation.
"""
import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import AuditAction, ScanJobStatus
from app.models.scan_job import ScanJob
from app.repositories import audit_repository
from app.schemas.scan_job import ScanJobCreate
from app.security.target_validation import validate_targets
from app.services.project_service import get_allowlist


async def create_and_dispatch_scan_job(
    db: AsyncSession, project_id: uuid.UUID, payload: ScanJobCreate, actor_id: uuid.UUID
) -> ScanJob:
    allowlist_entries = await get_allowlist(db, project_id)
    validation = validate_targets(payload.targets, allowlist_entries)

    if not validation.is_fully_valid:
        await audit_repository.record(
            db, AuditAction.TARGET_REJECTED_OUT_OF_SCOPE, entity_type="project",
            entity_id=project_id, actor_id=actor_id,
            details={
                "rejected_targets": validation.rejected_targets,
                "requested_targets": payload.targets,
                "tool": payload.tool.value,
            },
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "One or more targets are not on the project allowlist. Workflow halted before any tool ran.",
                "rejected_targets": validation.rejected_targets,
            },
        )

    scan_job = ScanJob(
        project_id=project_id,
        initiated_by_id=actor_id,
        tool=payload.tool,
        profile_name=payload.profile_name,
        target_spec=",".join(validation.valid_targets),
        status=ScanJobStatus.QUEUED,
        timeout_seconds=payload.timeout_seconds,
    )
    db.add(scan_job)
    await db.commit()
    await db.refresh(scan_job)

    await audit_repository.record(
        db, AuditAction.SCAN_QUEUED, entity_type="scan_job", entity_id=scan_job.id,
        actor_id=actor_id, details={"tool": payload.tool.value, "targets": validation.valid_targets},
    )

    # Local import to avoid a hard dependency on Celery at module import
    # time (keeps this service testable without a broker configured).
    from app.workers.celery_app import celery_app

    task = celery_app.send_task(
        "app.tasks.scan_tasks.run_scan_job",
        args=[str(scan_job.id)],
    )
    scan_job.celery_task_id = task.id
    await db.commit()
    await db.refresh(scan_job)

    return scan_job
