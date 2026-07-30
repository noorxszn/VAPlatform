"""
Retest / baseline comparison service. Compares the finding set produced by
a baseline scan job against a subsequent scan job of the same asset(s) and
classifies each finding as resolved, still-open, or newly introduced.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import AuditAction, RetestStatus
from app.models.finding import Finding
from app.models.retest import RetestRun
from app.repositories import audit_repository


def _finding_key(f: Finding) -> tuple:
    """Identity used to match equivalent findings across two scan runs."""
    return (f.asset_id, f.port, f.protocol, f.cve_id or f.title)


async def run_retest(
    db: AsyncSession,
    project_id: uuid.UUID,
    baseline_scan_job_id: uuid.UUID,
    current_scan_job_id: uuid.UUID,
    actor_id: uuid.UUID,
) -> RetestRun:
    # NOTE: baseline/current findings are linked to scan jobs via their
    # raw_output -> scan_job relationship. This resolves both sets keyed by
    # scan job id for comparison.
    from app.models.scan_job import RawToolOutput

    baseline_findings_q = await db.execute(
        select(Finding).join(RawToolOutput, Finding.raw_output_id == RawToolOutput.id)
        .where(RawToolOutput.scan_job_id == baseline_scan_job_id)
    )
    current_findings_q = await db.execute(
        select(Finding).join(RawToolOutput, Finding.raw_output_id == RawToolOutput.id)
        .where(RawToolOutput.scan_job_id == current_scan_job_id)
    )
    baseline_findings = list(baseline_findings_q.scalars().all())
    current_findings = list(current_findings_q.scalars().all())

    baseline_keys = {_finding_key(f): f for f in baseline_findings}
    current_keys = {_finding_key(f): f for f in current_findings}

    resolved = [f for key, f in baseline_keys.items() if key not in current_keys]
    still_open = [f for key, f in current_keys.items() if key in baseline_keys]
    new = [f for key, f in current_keys.items() if key not in baseline_keys]

    for f in resolved:
        f.retest_status = RetestStatus.RESOLVED
    for f in still_open:
        f.retest_status = RetestStatus.STILL_OPEN
        f.baseline_finding_id = baseline_keys[_finding_key(f)].id
    for f in new:
        f.retest_status = RetestStatus.NEW

    retest_run = RetestRun(
        project_id=project_id,
        baseline_scan_job_id=baseline_scan_job_id,
        current_scan_job_id=current_scan_job_id,
        initiated_by_id=actor_id,
        resolved_count=len(resolved),
        still_open_count=len(still_open),
        new_count=len(new),
        completed_at=datetime.now(timezone.utc),
    )
    db.add(retest_run)
    await db.commit()
    await db.refresh(retest_run)

    await audit_repository.record(
        db, AuditAction.RETEST_RUN, entity_type="retest_run", entity_id=retest_run.id, actor_id=actor_id,
        details={"resolved": len(resolved), "still_open": len(still_open), "new": len(new)},
    )
    return retest_run
