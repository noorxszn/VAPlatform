"""
Enrichment service: fetches NVD CVE metadata, CISA KEV status, and FIRST
EPSS scores for a Finding's CVE, and writes them to the cached Enrichment
row. All three sources degrade gracefully -- if a source is unavailable,
`fetch_error` is recorded and the workflow continues rather than blocking
(proposal Section 18: "graceful degradation showing 'enrichment
unavailable' rather than blocking the workflow").
"""
import uuid
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.enrichment import Enrichment
from app.models.finding import Finding

settings = get_settings()


async def _fetch_nvd(client: httpx.AsyncClient, cve_id: str) -> dict:
    headers = {"apiKey": settings.NVD_API_KEY} if settings.NVD_API_KEY else {}
    resp = await client.get(settings.NVD_BASE_URL, params={"cveId": cve_id}, headers=headers, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    vulns = data.get("vulnerabilities", [])
    if not vulns:
        return {}
    cve = vulns[0]["cve"]
    descriptions = cve.get("descriptions", [])
    description = next((d["value"] for d in descriptions if d["lang"] == "en"), None)

    metrics = cve.get("metrics", {})
    cvss_vector, cvss_score = None, None
    for key in ("cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
        if key in metrics and metrics[key]:
            cvss_data = metrics[key][0]["cvssData"]
            cvss_vector = cvss_data.get("vectorString")
            cvss_score = cvss_data.get("baseScore")
            break

    weaknesses = cve.get("weaknesses", [])
    cwe_ids = [
        d["value"] for w in weaknesses for d in w.get("description", []) if d["lang"] == "en"
    ]
    references = [r["url"] for r in cve.get("references", [])]

    return {
        "description": description,
        "cvss_vector": cvss_vector,
        "cvss_score": cvss_score,
        "cwe_ids": cwe_ids,
        "references": references,
    }


async def _fetch_kev(client: httpx.AsyncClient, cve_id: str) -> dict:
    resp = await client.get(settings.CISA_KEV_URL, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    for vuln in data.get("vulnerabilities", []):
        if vuln.get("cveID") == cve_id:
            return {
                "is_kev": True,
                "date_added": vuln.get("dateAdded"),
                "due_date": vuln.get("dueDate"),
            }
    return {"is_kev": False}


async def _fetch_epss(client: httpx.AsyncClient, cve_id: str) -> dict:
    resp = await client.get(settings.EPSS_BASE_URL, params={"cve": cve_id}, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    rows = data.get("data", [])
    if not rows:
        return {}
    return {"score": float(rows[0]["epss"]), "percentile": float(rows[0]["percentile"])}


async def enrich_finding(db: AsyncSession, finding_id: uuid.UUID) -> Enrichment | None:
    result = await db.execute(select(Finding).where(Finding.id == finding_id))
    finding = result.scalar_one_or_none()
    if finding is None or not finding.cve_id:
        return None

    result = await db.execute(select(Enrichment).where(Enrichment.finding_id == finding_id))
    enrichment = result.scalar_one_or_none() or Enrichment(finding_id=finding_id)

    now = datetime.now(timezone.utc)
    ttl = timedelta(seconds=settings.ENRICHMENT_CACHE_TTL_SECONDS)

    errors = []
    async with httpx.AsyncClient() as client:
        if not enrichment.nvd_fetched_at or now - enrichment.nvd_fetched_at > ttl:
            try:
                nvd = await _fetch_nvd(client, finding.cve_id)
                enrichment.nvd_description = nvd.get("description")
                enrichment.nvd_cvss_vector = nvd.get("cvss_vector")
                enrichment.nvd_cvss_score = nvd.get("cvss_score")
                enrichment.nvd_cwe_ids = nvd.get("cwe_ids")
                enrichment.nvd_references = nvd.get("references")
                enrichment.nvd_fetched_at = now
            except (httpx.HTTPError, KeyError, ValueError) as e:
                errors.append(f"NVD: {e}")

        if not enrichment.kev_fetched_at or now - enrichment.kev_fetched_at > ttl:
            try:
                kev = await _fetch_kev(client, finding.cve_id)
                enrichment.is_kev = kev.get("is_kev", False)
                enrichment.kev_fetched_at = now
            except (httpx.HTTPError, KeyError, ValueError) as e:
                errors.append(f"CISA KEV: {e}")

        if not enrichment.epss_fetched_at or now - enrichment.epss_fetched_at > ttl:
            try:
                epss = await _fetch_epss(client, finding.cve_id)
                enrichment.epss_score = epss.get("score")
                enrichment.epss_percentile = epss.get("percentile")
                enrichment.epss_fetched_at = now
            except (httpx.HTTPError, KeyError, ValueError) as e:
                errors.append(f"EPSS: {e}")

    enrichment.fetch_error = "; ".join(errors) if errors else None

    db.add(enrichment)
    await db.commit()
    await db.refresh(enrichment)
    return enrichment
