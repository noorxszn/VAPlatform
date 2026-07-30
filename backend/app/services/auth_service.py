from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditAction
from app.models.user import User
from app.repositories import audit_repository
from app.security.password import verify_password


async def authenticate_user(db: AsyncSession, email: str, password: str, ip_address: str | None = None) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if user is None or not user.is_active or not verify_password(password, user.hashed_password):
        await audit_repository.record(
            db, AuditAction.LOGIN_FAILED, entity_type="user",
            entity_id=user.id if user else None,
            details={"email": email}, ip_address=ip_address,
        )
        return None

    await audit_repository.record(
        db, AuditAction.LOGIN, entity_type="user", entity_id=user.id,
        actor_id=user.id, ip_address=ip_address,
    )
    return user
