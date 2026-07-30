"""
Normalization & Deduplication Engine.

Reads a scan job's RawToolOutput rows, runs the appropriate tool parser,
upserts Asset rows, and creates/merges Finding rows -- this is the piece
that was a stub (`parse_scan_output`) in the Phase 1 build.

Dedup rule (per proposal Section 6): match on asset + port/endpoint +
vulnerability identifier (CVE if present, else source_tool + rule_id).
A match updates `last_seen` on the existing Finding rather than creating
a duplicate; raw evidence from the new detection is appended so nothing
is lost.
"""
import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import Asset
from app.models.enums import AuditAction, FindingStatus
from app.models.evidence import Evidence, EvidenceType
from app.models.finding import Finding
from app.models.scan_job import RawToolOutput, ScanJob
from app.repositories import audit_repository
from app.services.parsing.base import ParsedAsset, ParsedFinding, ParseResult
from app.services.parsing.nikto_parser import parse_nikto_xml
from app.services.parsing.nmap_parser import parse_nmap_xml
from app.services.parsing.zap_parser import parse_zap_baseline_json

PARSERS = {
    "nmap": lambda content: parse_nmap_xml(content),
    "nikto": lambda content: parse_nikto_xml(content),
    "zap_baseline": lambda content: parse_zap_baseline_json(content),
}


async def _find_or_create_asset(db: AsyncSession, project_id: uuid.UUID, parsed: ParsedAsset) -> Optional[Asset]:
    if not parsed.ip_address and not parsed.hostname:
        return None

    query = select(Asset).where(Asset.project_id == project_id)
    if parsed.ip_address:
        query = query.where(Asset.ip_address == parsed.ip_address)
    elif parsed.hostname:
        query = query.where(Asset.hostname == parsed.hostname)

    result = await db.execute(query)
    asset = result.scalar_one_or_none()

    if asset is None:
        asset = Asset(
            project_id=project_id,
            ip_address=parsed.ip_address,
            hostname=parsed.hostname,
            operating_system=parsed.operating_system,
        )
        db.add(asset)
        await db.flush()  # get asset.id without a full commit
    else:
        # Enrich existing asset record with any newly observed details.
        if parsed.hostname and not asset.hostname:
            asset.hostname = parsed.hostname
        if parsed.operating_system and not asset.operating_system:
            asset.operating_system = parsed.operating_system

    return asset


def _dedup_key(parsed: ParsedFinding) -> tuple:
    identifier = parsed.cve_id or f"{parsed.source_tool}:{parsed.source_rule_id}"
    return (parsed.port, parsed.protocol, parsed.endpoint, identifier)


async def _find_existing_finding(db: AsyncSession, asset_id: uuid.UUID, parsed: ParsedFinding) -> Optional[Finding]:
    query = select(Finding).where(Finding.asset_id == asset_id, Finding.port == parsed.port, Finding.protocol == parsed.protocol)
    if parsed.cve_id:
        query = query.where(Finding.cve_id == parsed.cve_id)
    else:
        query = query.where(Finding.source_rule_id == parsed.source_rule_id, Finding.source_tool == parsed.source_tool)

    result = await db.execute(query)
    return result.scalars().first()


async def normalize_scan_job_output(db: AsyncSession, scan_job_id: uuid.UUID) -> dict:
    """
    Entry point invoked by the Celery `parse_scan_output` task. Returns a
    summary dict for logging: counts of created/updated findings and any
    parse errors encountered (parse errors never crash the pipeline --
    they're surfaced so an analyst can investigate the raw output).
    """
    result = await db.execute(select(ScanJob).where(ScanJob.id == scan_job_id))
    job = result.scalar_one_or_none()
    if job is None:
        return {"error": "scan job not found"}

    result = await db.execute(select(RawToolOutput).where(RawToolOutput.scan_job_id == scan_job_id))
    raw_outputs = list(result.scalars().all())

    parser_fn = PARSERS.get(job.tool.value)
    if parser_fn is None:
        return {"error": f"no parser registered for tool {job.tool.value}"}

    created_count = 0
    updated_count = 0
    all_errors: list[str] = []

    for raw_output in raw_outputs:
        if not os.path.exists(raw_output.storage_ref):
            all_errors.append(f"Raw output file missing on disk: {raw_output.storage_ref}")
            continue

        with open(raw_output.storage_ref, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()

        parse_result: ParseResult = parser_fn(content)
        all_errors.extend(parse_result.parse_errors)

        for parsed in parse_result.findings:
            asset = await _find_or_create_asset(db, job.project_id, parsed.asset)
            if asset is None:
                all_errors.append(f"Skipped finding '{parsed.title}' -- no resolvable asset identity")
                continue

            existing = await _find_existing_finding(db, asset.id, parsed)
            now = datetime.now(timezone.utc)

            if existing is not None:
                existing.last_seen = now
                existing.raw_output_id = raw_output.id
                evidence = Evidence(
                    finding_id=existing.id,
                    added_by_id=job.initiated_by_id,
                    evidence_type=EvidenceType.COMMAND_OUTPUT,
                    content=f"[Re-observed {now.isoformat()}] {parsed.raw_evidence[:2000]}",
                )
                db.add(evidence)
                updated_count += 1
            else:
                finding = Finding(
                    asset_id=asset.id,
                    raw_output_id=raw_output.id,
                    title=parsed.title,
                    description=parsed.description,
                    port=parsed.port,
                    protocol=parsed.protocol,
                    endpoint=parsed.endpoint,
                    source_tool=parsed.source_tool,
                    source_rule_id=parsed.source_rule_id,
                    first_seen=now,
                    last_seen=now,
                    cve_id=parsed.cve_id,
                    cvss_score=parsed.cvss_score,
                    status=FindingStatus.PENDING,
                )
                db.add(finding)
                await db.flush()
                db.add(
                    Evidence(
                        finding_id=finding.id,
                        added_by_id=job.initiated_by_id,
                        evidence_type=EvidenceType.COMMAND_OUTPUT,
                        content=parsed.raw_evidence[:2000],
                    )
                )
                created_count += 1

        raw_output.parsed_at = datetime.now(timezone.utc)

    await db.commit()

    await audit_repository.record(
        db, AuditAction.SCAN_COMPLETED, entity_type="scan_job", entity_id=job.id,
        details={
            "stage": "normalization",
            "findings_created": created_count,
            "findings_updated": updated_count,
            "parse_errors": all_errors,
        },
    )

    # Kick off enrichment for any newly created findings that carry a CVE.
    result = await db.execute(
        select(Finding).where(Finding.raw_output_id.in_([r.id for r in raw_outputs]), Finding.cve_id.isnot(None))
    )
    cve_findings = list(result.scalars().all())
    if cve_findings:
        from app.workers.celery_app import celery_app
        for f in cve_findings:
            celery_app.send_task("app.tasks.enrichment_tasks.enrich_finding_task", args=[str(f.id)])

    return {
        "created": created_count,
        "updated": updated_count,
        "parse_errors": all_errors,
        "enrichment_queued": len(cve_findings),
    }
