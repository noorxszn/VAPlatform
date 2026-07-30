import uuid
from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import AuditAction
from app.models.project import AllowlistEntry, Project
from app.repositories import audit_repository
from app.schemas.project import ProjectCreate


async def create_project(db: AsyncSession, payload: ProjectCreate, actor_id: uuid.UUID) -> Project:
    project = Project(
        name=payload.name,
        description=payload.description,
        authorization_reference=payload.authorization_reference,
    )
    project.allowlist_entries = [
        AllowlistEntry(target=e.target, is_exclusion=e.is_exclusion, notes=e.notes)
        for e in payload.allowlist_entries
    ]
    db.add(project)
    await db.commit()
    await db.refresh(project, attribute_names=["allowlist_entries"])

    await audit_repository.record(
        db, AuditAction.PROJECT_CREATED, entity_type="project",
        entity_id=project.id, actor_id=actor_id,
        details={"name": project.name, "allowlist_count": len(project.allowlist_entries)},
    )
    return project


async def get_project(db: AsyncSession, project_id: uuid.UUID) -> Project | None:
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.allowlist_entries))
        .where(Project.id == project_id)
    )
    return result.scalar_one_or_none()


async def list_projects(db: AsyncSession) -> List[Project]:
    result = await db.execute(select(Project).options(selectinload(Project.allowlist_entries)))
    return list(result.scalars().all())


async def get_allowlist(db: AsyncSession, project_id: uuid.UUID) -> List[AllowlistEntry]:
    result = await db.execute(select(AllowlistEntry).where(AllowlistEntry.project_id == project_id))
    return list(result.scalars().all())
