"""
Append-only audit log writes. This is the ONLY place AuditLogEntry rows
should be created from -- route/service code should call `record()`
rather than constructing AuditLogEntry directly, so this stays the single
enforcement point.
"""
import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLogEntry
from app.models.enums import AuditAction


async def record(
    db: AsyncSession,
    action: AuditAction,
    entity_type: str,
    entity_id: Optional[uuid.UUID] = None,
    actor_id: Optional[uuid.UUID] = None,
    details: Optional[dict] = None,
    ip_address: Optional[str] = None,
    commit: bool = True,
) -> AuditLogEntry:
    entry = AuditLogEntry(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=ip_address,
    )
    db.add(entry)
    if commit:
        await db.commit()
        await db.refresh(entry)
    return entry
