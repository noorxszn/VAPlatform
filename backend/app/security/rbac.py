"""
Auth dependencies for FastAPI routes.

`get_current_user` extracts and validates the bearer token.
`require_roles(...)` is used as a route dependency to enforce RBAC, e.g.:

    @router.post("/projects", dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.ANALYST))])
"""
import uuid
from typing import Callable, List

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.security.jwt import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_token(token)
    if payload is None or payload.type != "access":
        raise credentials_exception

    try:
        user_id = uuid.UUID(payload.sub)
    except ValueError:
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None or not user.is_active:
        raise credentials_exception

    return user


def require_roles(*allowed_roles: UserRole) -> Callable:
    """Route dependency factory enforcing that the current user's role is permitted."""

    async def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role.value}' is not permitted to perform this action",
            )
        return current_user

    return _checker


# Convenience shorthands used throughout the API layer
require_admin = require_roles(UserRole.ADMIN)
require_write_access = require_roles(UserRole.ADMIN, UserRole.ANALYST)
require_review_access = require_roles(UserRole.ADMIN, UserRole.ANALYST, UserRole.REVIEWER)
require_any_authenticated = require_roles(
    UserRole.ADMIN, UserRole.ANALYST, UserRole.REVIEWER, UserRole.READ_ONLY
)
