"""
Celery tasks wrapping the enrichment service so enrichment can be
triggered asynchronously in bulk (e.g. after a scan completes) rather
than only on-demand from the API.
"""
import asyncio
import uuid

from app.database.session import AsyncSessionLocal
from app.services.enrichment_service import enrich_finding
from app.workers.celery_app import celery_app


@celery_app.task(name="app.tasks.enrichment_tasks.enrich_finding_task")
def enrich_finding_task(finding_id: str) -> None:
    asyncio.run(_run(finding_id))


async def _run(finding_id: str) -> None:
    async with AsyncSessionLocal() as db:
        await enrich_finding(db, uuid.UUID(finding_id))
