"""
Import every model module here so that `Base.metadata` is fully populated
for Alembic's autogenerate support, and so other modules can do
`from app.models import Finding, Project, ...`.
"""
from app.models.artifact import REArtifact  # noqa: F401
from app.models.asset import Asset  # noqa: F401
from app.models.audit_log import AuditLogEntry  # noqa: F401
from app.models.enrichment import Enrichment  # noqa: F401
from app.models.evidence import Evidence  # noqa: F401
from app.models.finding import Finding  # noqa: F401
from app.models.project import AllowlistEntry, Project  # noqa: F401
from app.models.report import Report  # noqa: F401
from app.models.retest import RetestRun  # noqa: F401
from app.models.scan_job import RawToolOutput, ScanJob, scan_job_assets  # noqa: F401
from app.models.user import User  # noqa: F401

__all__ = [
    "REArtifact",
    "Asset",
    "AuditLogEntry",
    "Enrichment",
    "Evidence",
    "Finding",
    "AllowlistEntry",
    "Project",
    "Report",
    "RetestRun",
    "RawToolOutput",
    "ScanJob",
    "scan_job_assets",
    "User",
]
