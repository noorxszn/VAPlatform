import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectRead
from app.security.rbac import require_any_authenticated, require_write_access
from app.services import project_service

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectRead, dependencies=[Depends(require_write_access)])
async def create_project(
    payload: ProjectCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_write_access)
):
    return await project_service.create_project(db, payload, current_user.id)


@router.get("", response_model=list[ProjectRead], dependencies=[Depends(require_any_authenticated)])
async def list_projects(db: AsyncSession = Depends(get_db)):
    return await project_service.list_projects(db)


@router.get("/{project_id}", response_model=ProjectRead, dependencies=[Depends(require_any_authenticated)])
async def get_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    project = await project_service.get_project(db, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project
