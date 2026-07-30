export type UserRole = "admin" | "analyst" | "reviewer" | "read_only";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
}

export interface AllowlistEntry {
  id: string;
  target: string;
  is_exclusion: boolean;
  notes?: string | null;
}

export interface Project {
  id: string;
  name: string;
  description?: string | null;
  authorization_reference: string;
  is_active: boolean;
  allowlist_entries: AllowlistEntry[];
}

export interface Asset {
  id: string;
  project_id: string;
  ip_address?: string | null;
  hostname?: string | null;
  operating_system?: string | null;
  open_ports?: number[] | null;
  criticality: number;
  risk_score?: number | null;
}

export type FindingStatus =
  | "pending" | "confirmed" | "false_positive" | "accepted_risk" | "fixed" | "retest_required";

export type FindingSeverity = "critical" | "high" | "medium" | "low" | "info";

export interface Finding {
  id: string;
  asset_id: string;
  title: string;
  description?: string | null;
  port?: number | null;
  protocol?: string | null;
  endpoint?: string | null;
  source_tool: string;
  cve_id?: string | null;
  cvss_score?: number | null;
  status: FindingStatus;
  severity: FindingSeverity;
  priority_score?: number | null;
  priority_explanation?: string | null;
  first_seen: string;
  last_seen: string;
}

export type ScanJobStatus = "queued" | "running" | "completed" | "failed" | "cancelled" | "timed_out";

export interface ScanJob {
  id: string;
  project_id: string;
  tool: string;
  profile_name: string;
  target_spec: string;
  status: ScanJobStatus;
  error_message?: string | null;
}

export interface Evidence {
  id: string;
  evidence_type: string;
  storage_ref?: string | null;
  content?: string | null;
}

export type REConclusion = "confirmed" | "refuted" | "inconclusive" | "not_yet_analyzed";

export interface REArtifact {
  id: string;
  finding_id: string;
  filename: string;
  sha256_hash: string;
  source_asset_description: string;
  collected_at: string;
  static_analysis_notes?: string | null;
  dynamic_analysis_performed: boolean;
  sandbox_isolation_confirmed: boolean;
  conclusion: REConclusion;
  conclusion_reasoning?: string | null;
  suspected_vulnerability_class?: string | null;
}

export interface AuditLogEntry {
  id: string;
  action: string;
  entity_type: string;
  entity_id?: string | null;
  actor_id?: string | null;
  details?: Record<string, unknown> | null;
  created_at: string;
}
