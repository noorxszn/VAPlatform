import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.audit_log import AuditLogEntry
from app.security.rbac import require_review_access

router = APIRouter(prefix="/audit-log", tags=["audit"])


@router.get("", dependencies=[Depends(require_review_access)])
async def list_audit_log(
    entity_type: Optional[str] = None,
    entity_id: Optional[uuid.UUID] = None,
    limit: int = Query(100, le=1000),
    db: AsyncSession = Depends(get_db),
):
    query = select(AuditLogEntry).order_by(AuditLogEntry.created_at.desc()).limit(limit)
    if entity_type:
        query = query.where(AuditLogEntry.entity_type == entity_type)
    if entity_id:
        query = query.where(AuditLogEntry.entity_id == entity_id)
    result = await db.execute(query)
    entries = result.scalars().all()
    return [
        {
            "id": e.id, "action": e.action.value, "entity_type": e.entity_type,
            "entity_id": e.entity_id, "actor_id": e.actor_id, "details": e.details,
            "created_at": e.created_at,
        }
        for e in entries
    ]
