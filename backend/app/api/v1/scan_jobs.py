import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.enums import ScanJobStatus
from app.models.scan_job import ScanJob
from app.models.user import User
from app.repositories import audit_repository
from app.models.enums import AuditAction
from app.schemas.scan_job import ScanJobCreate, ScanJobRead
from app.security.rbac import require_any_authenticated, require_write_access
from app.services.scan_service import create_and_dispatch_scan_job

router = APIRouter(prefix="/projects/{project_id}/scan-jobs", tags=["scan-jobs"])


@router.post("", response_model=ScanJobRead, dependencies=[Depends(require_write_access)])
async def create_scan_job(
    project_id: uuid.UUID, payload: ScanJobCreate, db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    return await create_and_dispatch_scan_job(db, project_id, payload, current_user.id)


@router.get("", response_model=list[ScanJobRead], dependencies=[Depends(require_any_authenticated)])
async def list_scan_jobs(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ScanJob).where(ScanJob.project_id == project_id))
    return list(result.scalars().all())


@router.get("/{scan_job_id}", response_model=ScanJobRead, dependencies=[Depends(require_any_authenticated)])
async def get_scan_job(project_id: uuid.UUID, scan_job_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ScanJob).where(ScanJob.id == scan_job_id))
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan job not found")
    return job


@router.post("/{scan_job_id}/cancel", response_model=ScanJobRead, dependencies=[Depends(require_write_access)])
async def cancel_scan_job(
    project_id: uuid.UUID, scan_job_id: uuid.UUID, db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    result = await db.execute(select(ScanJob).where(ScanJob.id == scan_job_id))
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan job not found")

    if job.status not in (ScanJobStatus.QUEUED, ScanJobStatus.RUNNING):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only queued/running jobs can be cancelled")

    from app.workers.celery_app import celery_app
    if job.celery_task_id:
        celery_app.control.revoke(job.celery_task_id, terminate=True)

    job.status = ScanJobStatus.CANCELLED
    await db.commit()
    await db.refresh(job)

    await audit_repository.record(
        db, AuditAction.SCAN_CANCELLED, entity_type="scan_job", entity_id=job.id, actor_id=current_user.id,
    )
    return job
