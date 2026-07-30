"""
Seed script: creates one admin user so you can log in on a fresh database.
Run with: docker compose exec backend python -m app.utils.seed
"""
import asyncio

from sqlalchemy import select

from app.database.session import AsyncSessionLocal
from app.models.enums import UserRole
from app.models.user import User
from app.security.password import hash_password

ADMIN_EMAIL = "admin@vaplatform.local"
ADMIN_PASSWORD = "ExploitMatrix"  # change immediately after first login


async def seed():
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.email == ADMIN_EMAIL))
        if result.scalar_one_or_none():
            print(f"Admin user {ADMIN_EMAIL} already exists, skipping.")
            return

        admin = User(
            email=ADMIN_EMAIL,
            full_name="Platform Administrator",
            hashed_password=hash_password(ADMIN_PASSWORD),
            role=UserRole.ADMIN,
            is_active=True,
        )
        db.add(admin)
        await db.commit()
        print(f"Created admin user: {ADMIN_EMAIL} / {ADMIN_PASSWORD}  (change this password immediately)")


if __name__ == "__main__":
    asyncio.run(seed())
