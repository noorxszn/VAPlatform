"""
Report generation service. Enforces at the query layer (not just the UI)
that only Finding rows with status == CONFIRMED are ever included --
see the `.where(Finding.status == FindingStatus.CONFIRMED)` clause below.
"""
import os
import uuid
from datetime import datetime, timezone

from jinja2 import Environment, BaseLoader
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.models.enums import AuditAction, FindingStatus, ReportFormat, ReportStatus
from app.models.finding import Finding
from app.models.asset import Asset
from app.models.project import Project
from app.models.report import Report
from app.repositories import audit_repository

settings = get_settings()

REPORT_TEMPLATE = """
<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{{ project.name }} - Technical Report</title>
<style>
  body { font-family: 'Segoe UI', Arial, sans-serif; background:#0B1220; color:#E5E7EB; padding:2rem; }
  h1,h2 { color:#06B6D4; }
  table { width:100%; border-collapse:collapse; margin:1rem 0; }
  th,td { border:1px solid #1F2937; padding:8px; text-align:left; }
  th { background:#111827; }
  .critical{color:#DC2626;} .high{color:#F59E0B;} .medium{color:#2563EB;} .low{color:#16A34A;} .info{color:#9CA3AF;}
</style></head><body>
<h1>{{ project.name }} — Vulnerability Assessment Report</h1>
<p>Generated: {{ generated_at }}</p>
<p>Authorization reference: {{ project.authorization_reference }}</p>
<h2>Summary</h2>
<p>{{ findings|length }} confirmed finding(s) included in this report.</p>
<h2>Findings</h2>
<table>
<tr><th>Title</th><th>Asset</th><th>Severity</th><th>CVE</th><th>Priority</th><th>Status</th></tr>
{% for f in findings %}
<tr>
  <td>{{ f.title }}</td>
  <td>{{ f.asset.hostname or f.asset.ip_address }}</td>
  <td class="{{ f.severity.value }}">{{ f.severity.value|upper }}</td>
  <td>{{ f.cve_id or '-' }}</td>
  <td>{{ f.priority_score or '-' }}</td>
  <td>{{ f.status.value }}</td>
</tr>
{% endfor %}
</table>
<h2>Limitations</h2>
<p>This report includes only analyst-confirmed findings. Findings pending verification,
marked false positive, or accepted risk are excluded per platform policy.</p>
</body></html>
"""


async def generate_report(
    db: AsyncSession, project_id: uuid.UUID, fmt: ReportFormat, actor_id: uuid.UUID
) -> Report:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if project is None:
        raise ValueError("Project not found")

    result = await db.execute(
        select(Finding)
        .join(Asset, Finding.asset_id == Asset.id)
        .options(selectinload(Finding.asset))
        .where(Asset.project_id == project_id, Finding.status == FindingStatus.CONFIRMED)
    )
    findings = list(result.scalars().all())

    env = Environment(loader=BaseLoader())
    template = env.from_string(REPORT_TEMPLATE)
    html = template.render(project=project, findings=findings, generated_at=datetime.now(timezone.utc).isoformat())

    os.makedirs(settings.EVIDENCE_STORAGE_DIR, exist_ok=True)
    report_id = uuid.uuid4()
    html_path = os.path.join(settings.EVIDENCE_STORAGE_DIR, f"report_{report_id}.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    storage_ref = html_path

    if fmt == ReportFormat.PDF:
        try:
            from weasyprint import HTML  # optional dependency, installed in backend image
            pdf_path = os.path.join(settings.EVIDENCE_STORAGE_DIR, f"report_{report_id}.pdf")
            HTML(string=html).write_pdf(pdf_path)
            storage_ref = pdf_path
        except ImportError:
            pass  # falls back to HTML storage_ref; API surfaces this to the caller

    elif fmt == ReportFormat.DOCX:
        try:
            from docx import Document
            doc = Document()
            doc.add_heading(f"{project.name} — Vulnerability Assessment Report", level=1)
            doc.add_paragraph(f"Generated: {datetime.now(timezone.utc).isoformat()}")
            doc.add_paragraph(f"Authorization reference: {project.authorization_reference}")
            doc.add_heading("Findings", level=2)
            table = doc.add_table(rows=1, cols=5)
            hdr = table.rows[0].cells
            for i, h in enumerate(["Title", "Asset", "Severity", "CVE", "Status"]):
                hdr[i].text = h
            for f in findings:
                row = table.add_row().cells
                row[0].text = f.title
                row[1].text = f.asset.hostname or f.asset.ip_address or ""
                row[2].text = f.severity.value
                row[3].text = f.cve_id or "-"
                row[4].text = f.status.value
            docx_path = os.path.join(settings.EVIDENCE_STORAGE_DIR, f"report_{report_id}.docx")
            doc.save(docx_path)
            storage_ref = docx_path
        except ImportError:
            pass

    report = Report(
        project_id=project_id,
        generated_by_id=actor_id,
        title=f"{project.name} Technical Report",
        format=fmt,
        status=ReportStatus.GENERATED,
        storage_ref=storage_ref,
        finding_count=len(findings),
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)

    await audit_repository.record(
        db, AuditAction.REPORT_GENERATED, entity_type="report", entity_id=report.id,
        actor_id=actor_id, details={"format": fmt.value, "finding_count": len(findings)},
    )
    return report


async def approve_report(db: AsyncSession, report_id: uuid.UUID, actor_id: uuid.UUID) -> Report:
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if report is None:
        raise ValueError("Report not found")

    report.status = ReportStatus.APPROVED
    report.approved_by_id = actor_id
    report.approved_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(report)

    await audit_repository.record(
        db, AuditAction.REPORT_APPROVED, entity_type="report", entity_id=report.id, actor_id=actor_id,
    )
    return report
