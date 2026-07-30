"""
Scan execution task.

Security invariants enforced here (do not weaken):
  1. Command arguments come ONLY from `scan_profiles.get_profile_args` --
     never from free-text user input.
  2. `subprocess.run` is always called with a list of args and
     `shell=False` (the default) -- never a shell string.
  3. A hard timeout is always enforced, independent of the tool's own
     timeout flags.
  4. Targets have already passed allowlist validation in
     `services/scan_service.py` before this task is ever queued; this task
     does not re-derive targets from anything except the persisted,
     already-validated `ScanJob.target_spec`.
"""
import asyncio
import os
import subprocess
import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from app.core.config import get_settings
from app.database.session import AsyncSessionLocal
from app.models.enums import AuditAction, ScanJobStatus, ScanTool
from app.models.scan_job import RawToolOutput, ScanJob
from app.repositories import audit_repository
from app.tasks.scan_profiles import get_profile_args
from app.workers.celery_app import celery_app

settings = get_settings()

TOOL_BINARIES = {
    ScanTool.NMAP: "nmap",
    ScanTool.NIKTO: "nikto",
    # ZAP_BASELINE deliberately has no local binary entry: it's driven over
    # the zap daemon container's REST API (see services/zap_client.py),
    # not shelled out to a `zap-baseline.py` binary that was never
    # installed in this worker image (see Dockerfile.worker's comment on
    # why ZAP isn't bundled locally).
}

TOOL_OUTPUT_FORMAT = {
    ScanTool.NMAP: "xml",
    ScanTool.NIKTO: "xml",
    ScanTool.ZAP_BASELINE: "json",
}


def _build_command(tool: ScanTool, profile_name: str, target: str, output_path: str) -> list[str]:
    binary = TOOL_BINARIES[tool]
    args = get_profile_args(tool, profile_name)

    if tool == ScanTool.NMAP:
        return [binary, *args, "-oX", output_path, target]
    if tool == ScanTool.NIKTO:
        return [binary, "-h", target, *args, "-Format", "xml", "-output", output_path]
    raise ValueError(f"Unsupported tool: {tool}")  # pragma: no cover


async def _run_scan_job_async(scan_job_id: str) -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(ScanJob).where(ScanJob.id == uuid.UUID(scan_job_id)))
        job = result.scalar_one_or_none()
        if job is None:
            return

        job.status = ScanJobStatus.RUNNING
        job.started_at = datetime.now(timezone.utc)
        await db.commit()

        targets = job.target_spec.split(",")
        os.makedirs(settings.EVIDENCE_STORAGE_DIR, exist_ok=True)
        combined_log = []
        had_failure = False

        for target in targets:
            output_ext = TOOL_OUTPUT_FORMAT[job.tool]
            output_filename = f"{job.id}_{target.replace('/', '_')}.{output_ext}"
            output_path = os.path.join(settings.EVIDENCE_STORAGE_DIR, output_filename)

            if job.tool == ScanTool.ZAP_BASELINE:
                from app.services.zap_client import ZapClientError, run_zap_baseline

                try:
                    run_zap_baseline(target, output_path, timeout_seconds=job.timeout_seconds)
                    combined_log.append(
                        f"$ <zap-rest-api scan> {target}\nZAP baseline (passive) scan completed."
                    )
                    raw_output = RawToolOutput(
                        scan_job_id=job.id,
                        format=output_ext,
                        storage_ref=output_path,
                    )
                    db.add(raw_output)
                except ZapClientError as e:
                    had_failure = True
                    combined_log.append(f"$ <zap-rest-api scan> {target}\nERROR: {e}")
                continue

            try:
                command = _build_command(job.tool, job.profile_name, target, output_path)
            except ValueError as e:
                job.status = ScanJobStatus.FAILED
                job.error_message = str(e)
                await db.commit()
                return

            try:
                proc = subprocess.run(
                    command,
                    shell=False,
                    capture_output=True,
                    text=True,
                    timeout=job.timeout_seconds,
                    check=False,
                )
                combined_log.append(f"$ {' '.join(command)}\n{proc.stdout}\n{proc.stderr}")

                if proc.returncode == 0 and not os.path.exists(output_path):
                    # Some tools (notably nikto, when it hits its internal
                    # connection-error abort threshold) can exit 0 while
                    # never actually writing the report file. Treat that as
                    # a failure rather than silently recording zero
                    # findings, so it's visible in the job's status/log.
                    had_failure = True
                    combined_log.append(
                        "WARNING: tool exited cleanly but produced no output file "
                        "-- it likely aborted early. See stdout/stderr above."
                    )
                elif proc.returncode != 0:
                    had_failure = True
                else:
                    raw_output = RawToolOutput(
                        scan_job_id=job.id,
                        format=output_ext,
                        storage_ref=output_path,
                    )
                    db.add(raw_output)

            except subprocess.TimeoutExpired:
                job.status = ScanJobStatus.TIMED_OUT
                job.error_message = f"Tool exceeded {job.timeout_seconds}s timeout on target {target}"
                job.log_output = "\n".join(combined_log)
                job.finished_at = datetime.now(timezone.utc)
                await db.commit()
                await audit_repository.record(
                    db, AuditAction.SCAN_COMPLETED, entity_type="scan_job", entity_id=job.id,
                    details={"status": "timed_out", "target": target},
                )
                return
            except FileNotFoundError:
                job.status = ScanJobStatus.FAILED
                job.error_message = (
                    f"Scan tool binary not found in worker image for tool={job.tool.value}. "
                    "Ensure the worker Dockerfile installs it."
                )
                job.finished_at = datetime.now(timezone.utc)
                await db.commit()
                return

        job.status = ScanJobStatus.FAILED if had_failure else ScanJobStatus.COMPLETED
        job.log_output = "\n".join(combined_log)
        job.finished_at = datetime.now(timezone.utc)
        await db.commit()

        await audit_repository.record(
            db, AuditAction.SCAN_COMPLETED, entity_type="scan_job", entity_id=job.id,
            details={"status": job.status.value, "target_count": len(targets)},
        )

        # Kick off parsing/normalization now that raw output is captured.
        if job.status == ScanJobStatus.COMPLETED:
            celery_app.send_task("app.tasks.scan_tasks.parse_scan_output", args=[str(job.id)])


@celery_app.task(name="app.tasks.scan_tasks.run_scan_job")
def run_scan_job(scan_job_id: str) -> None:
    asyncio.run(_run_scan_job_async(scan_job_id))


@celery_app.task(name="app.tasks.scan_tasks.parse_scan_output")
def parse_scan_output(scan_job_id: str) -> None:
    """
    Parses raw tool output for a completed scan job into normalized,
    deduplicated Finding rows, and queues enrichment for any findings that
    carry a CVE. See services/parsing/normalization_service.py.
    """
    asyncio.run(_parse_scan_output_async(scan_job_id))


async def _parse_scan_output_async(scan_job_id: str) -> None:
    from app.services.parsing.normalization_service import normalize_scan_job_output

    async with AsyncSessionLocal() as db:
        summary = await normalize_scan_job_output(db, uuid.UUID(scan_job_id))
        print(f"[scan_tasks] normalization complete for scan_job_id={scan_job_id}: {summary}")
