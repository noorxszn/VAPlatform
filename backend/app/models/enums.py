"""
Centralized enums for the data model. Keeping these in one module avoids
drift between what the DB allows and what the API/frontend expect.
"""
import enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    ANALYST = "analyst"
    REVIEWER = "reviewer"
    READ_ONLY = "read_only"


class ScanJobStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"


class ScanTool(str, enum.Enum):
    NMAP = "nmap"
    NIKTO = "nikto"
    ZAP_BASELINE = "zap_baseline"


class FindingStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FALSE_POSITIVE = "false_positive"
    ACCEPTED_RISK = "accepted_risk"
    FIXED = "fixed"
    RETEST_REQUIRED = "retest_required"


class FindingSeverity(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class RetestStatus(str, enum.Enum):
    NOT_RETESTED = "not_retested"
    RESOLVED = "resolved"
    STILL_OPEN = "still_open"
    NEW = "new"


class REConclusion(str, enum.Enum):
    CONFIRMED = "confirmed"
    REFUTED = "refuted"
    INCONCLUSIVE = "inconclusive"
    NOT_YET_ANALYZED = "not_yet_analyzed"


class ReportFormat(str, enum.Enum):
    PDF = "pdf"
    DOCX = "docx"
    HTML = "html"


class ReportStatus(str, enum.Enum):
    DRAFT = "draft"
    GENERATED = "generated"
    APPROVED = "approved"


class AuditAction(str, enum.Enum):
    LOGIN = "login"
    LOGIN_FAILED = "login_failed"
    PROJECT_CREATED = "project_created"
    PROJECT_UPDATED = "project_updated"
    PROJECT_DELETED = "project_deleted"
    TARGET_REJECTED_OUT_OF_SCOPE = "target_rejected_out_of_scope"
    SCAN_QUEUED = "scan_queued"
    SCAN_CANCELLED = "scan_cancelled"
    SCAN_COMPLETED = "scan_completed"
    FINDING_STATUS_CHANGED = "finding_status_changed"
    FINDING_MERGED = "finding_merged"
    SEVERITY_OVERRIDDEN = "severity_overridden"
    PRIORITY_OVERRIDDEN = "priority_overridden"
    EVIDENCE_ADDED = "evidence_added"
    RE_EVIDENCE_ADDED = "re_evidence_added"
    RE_SANDBOX_SESSION_STARTED = "re_sandbox_session_started"
    RE_SANDBOX_SESSION_FAILED_ISOLATION = "re_sandbox_session_failed_isolation"
    REPORT_GENERATED = "report_generated"
    REPORT_APPROVED = "report_approved"
    RETEST_RUN = "retest_run"
