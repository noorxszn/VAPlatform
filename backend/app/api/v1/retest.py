import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.user import User
from app.security.rbac import require_write_access
from app.services import retest_service

router = APIRouter(prefix="/projects/{project_id}/retest", tags=["retest"])


@router.post("", dependencies=[Depends(require_write_access)])
async def run_retest(
    project_id: uuid.UUID, baseline_scan_job_id: uuid.UUID, current_scan_job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(require_write_access),
):
    run = await retest_service.run_retest(db, project_id, baseline_scan_job_id, current_scan_job_id, current_user.id)
    return {
        "id": run.id, "resolved_count": run.resolved_count,
        "still_open_count": run.still_open_count, "new_count": run.new_count,
    }
