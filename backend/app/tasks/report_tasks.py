"""
Celery task wrapping report generation for large projects where synchronous
generation in the request/response cycle would be too slow.
"""
import asyncio
import uuid

from app.database.session import AsyncSessionLocal
from app.models.enums import ReportFormat
from app.services.report_service import generate_report
from app.workers.celery_app import celery_app


@celery_app.task(name="app.tasks.report_tasks.generate_report_task")
def generate_report_task(project_id: str, fmt: str, actor_id: str) -> None:
    asyncio.run(_run(project_id, fmt, actor_id))


async def _run(project_id: str, fmt: str, actor_id: str) -> None:
    async with AsyncSessionLocal() as db:
        await generate_report(db, uuid.UUID(project_id), ReportFormat(fmt), uuid.UUID(actor_id))
