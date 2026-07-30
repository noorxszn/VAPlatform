import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.asset import Asset
from app.models.user import User
from app.schemas.asset import AssetCreate, AssetRead
from app.security.rbac import require_any_authenticated, require_write_access

router = APIRouter(prefix="/projects/{project_id}/assets", tags=["assets"])


@router.post("", response_model=AssetRead, dependencies=[Depends(require_write_access)])
async def create_asset(project_id: uuid.UUID, payload: AssetCreate, db: AsyncSession = Depends(get_db)):
    asset = Asset(project_id=project_id, **payload.model_dump())
    db.add(asset)
    await db.commit()
    await db.refresh(asset)
    return asset


@router.get("", response_model=list[AssetRead], dependencies=[Depends(require_any_authenticated)])
async def list_assets(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Asset).where(Asset.project_id == project_id))
    return list(result.scalars().all())
