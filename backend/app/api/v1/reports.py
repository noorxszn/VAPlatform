import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.enums import ReportFormat
from app.models.user import User
from app.security.rbac import require_review_access, require_write_access
from app.services import report_service

router = APIRouter(prefix="/projects/{project_id}/reports", tags=["reports"])


@router.post("", dependencies=[Depends(require_write_access)])
async def generate_report(
    project_id: uuid.UUID, fmt: ReportFormat, db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    report = await report_service.generate_report(db, project_id, fmt, current_user.id)
    return {"id": report.id, "status": report.status, "storage_ref": report.storage_ref, "finding_count": report.finding_count}


@router.post("/{report_id}/approve", dependencies=[Depends(require_review_access)])
async def approve_report(
    project_id: uuid.UUID, report_id: uuid.UUID, db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_review_access),
):
    report = await report_service.approve_report(db, report_id, current_user.id)
    return {"id": report.id, "status": report.status, "approved_at": report.approved_at}
