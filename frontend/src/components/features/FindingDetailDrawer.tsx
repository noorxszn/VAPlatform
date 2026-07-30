import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2, XCircle, ShieldAlert, Upload, FileText, Clock, Microscope, Lock, Loader2,
} from "lucide-react";
import { Drawer, Tabs } from "@/components/ui/drawer";
import { Badge, severityTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiClient } from "@/api/client";
import type { AuditLogEntry, Evidence, Finding, REArtifact } from "@/types";
import { format } from "date-fns";

export function FindingDetailDrawer({ findingId, onClose }: { findingId: string | null; onClose: () => void }) {
  const [tab, setTab] = useState("overview");
  const queryClient = useQueryClient();

  const { data: finding } = useQuery({
    queryKey: ["finding", findingId],
    enabled: !!findingId,
    queryFn: async () => (await apiClient.get<Finding>(`/findings/${findingId}`)).data,
  });

  const { data: reArtifacts = [] } = useQuery({
    queryKey: ["re-artifacts", findingId],
    enabled: !!findingId,
    queryFn: async () => (await apiClient.get<REArtifact[]>(`/findings/${findingId}/re-artifacts`)).data,
  });

  const { data: auditEntries = [] } = useQuery({
    queryKey: ["audit-log", "finding", findingId],
    enabled: !!findingId,
    queryFn: async () => (await apiClient.get<AuditLogEntry[]>("/audit-log", { params: { entity_id: findingId } })).data,
  });

  const updateStatus = useMutation({
    mutationFn: async ({ status, reason }: { status: string; reason?: string }) =>
      apiClient.patch(`/findings/${findingId}/status`, { status, reason }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["finding", findingId] });
      queryClient.invalidateQueries({ queryKey: ["findings"] });
      queryClient.invalidateQueries({ queryKey: ["audit-log", "finding", findingId] });
    },
  });

  const [noteText, setNoteText] = useState("");
  const addNote = useMutation({
    mutationFn: async () => {
      const form = new FormData();
      form.append("evidence_type", "note");
      form.append("content", noteText);
      return apiClient.post(`/findings/${findingId}/evidence/upload`, form);
    },
    onSuccess: () => {
      setNoteText("");
      queryClient.invalidateQueries({ queryKey: ["finding", findingId] });
    },
  });

  const [screenshotFile, setScreenshotFile] = useState<File | null>(null);
  const uploadScreenshot = useMutation({
    mutationFn: async () => {
      if (!screenshotFile) return;
      const form = new FormData();
      form.append("evidence_type", "screenshot");
      form.append("file", screenshotFile);
      return apiClient.post(`/findings/${findingId}/evidence/upload`, form);
    },
    onSuccess: () => {
      setScreenshotFile(null);
      queryClient.invalidateQueries({ queryKey: ["finding", findingId] });
    },
  });

  if (!findingId || !finding) return null;

  return (
    <Drawer open={!!findingId} onClose={onClose} title={finding.title} subtitle={`${finding.source_tool} · ${finding.port ?? "-"}/${finding.protocol ?? "-"}`}>
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <Badge tone={severityTone(finding.severity)}>{finding.severity.toUpperCase()}</Badge>
        <Badge tone="default">{finding.status.replace("_", " ")}</Badge>
        {finding.cve_id && <Badge tone="high">{finding.cve_id}</Badge>}
      </div>

      {finding.status === "pending" && (
        <div className="mb-6 flex gap-2">
          <Button variant="success" onClick={() => updateStatus.mutate({ status: "confirmed" })}>
            <CheckCircle2 className="h-4 w-4" /> Confirm
          </Button>
          <Button
            variant="outline"
            onClick={() => updateStatus.mutate({ status: "false_positive", reason: "Reviewed and determined non-exploitable" })}
          >
            <XCircle className="h-4 w-4" /> False Positive
          </Button>
        </div>
      )}

      <Tabs tabs={["overview", "evidence", "reverse engineering", "timeline"]} active={tab} onChange={setTab} />

      {tab === "overview" && (
        <div className="space-y-4 text-sm">
          <div>
            <p className="mb-1 text-xs uppercase text-slate-500">Description</p>
            <p className="text-slate-300">{finding.description || "No description recorded."}</p>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="mb-1 text-xs uppercase text-slate-500">CVSS Score</p>
              <p className="text-slate-300">{finding.cvss_score ?? "—"}</p>
            </div>
            <div>
              <p className="mb-1 text-xs uppercase text-slate-500">Priority Score</p>
              <p className="text-slate-300">{finding.priority_score ?? "Not yet computed"}</p>
            </div>
            <div>
              <p className="mb-1 text-xs uppercase text-slate-500">First Seen</p>
              <p className="text-slate-300">{format(new Date(finding.first_seen), "yyyy-MM-dd HH:mm")}</p>
            </div>
            <div>
              <p className="mb-1 text-xs uppercase text-slate-500">Last Seen</p>
              <p className="text-slate-300">{format(new Date(finding.last_seen), "yyyy-MM-dd HH:mm")}</p>
            </div>
          </div>
          {finding.priority_explanation && (
            <div className="rounded-xl border border-border bg-white/[0.03] p-3">
              <p className="mb-1 text-xs uppercase text-slate-500">Priority Explanation</p>
              <p className="text-xs text-slate-400">{finding.priority_explanation}</p>
            </div>
          )}
          {finding.endpoint && (
            <div>
              <p className="mb-1 text-xs uppercase text-slate-500">Endpoint</p>
              <p className="font-mono text-xs text-accent">{finding.endpoint}</p>
            </div>
          )}
        </div>
      )}

      {tab === "evidence" && (
        <div className="space-y-4">
          <div className="rounded-xl border border-border p-4">
            <p className="mb-2 text-xs font-medium uppercase text-slate-500">Add analyst note</p>
            <div className="flex gap-2">
              <Input value={noteText} onChange={(e) => setNoteText(e.target.value)} placeholder="Verification note…" />
              <Button size="sm" disabled={!noteText || addNote.isPending} onClick={() => addNote.mutate()}>
                {addNote.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileText className="h-4 w-4" />}
              </Button>
            </div>
          </div>

          <div className="rounded-xl border border-border p-4">
            <p className="mb-2 text-xs font-medium uppercase text-slate-500">Upload screenshot</p>
            <div className="flex gap-2">
              <input
                type="file"
                accept="image/*"
                onChange={(e) => setScreenshotFile(e.target.files?.[0] ?? null)}
                className="flex-1 text-xs text-slate-400"
              />
              <Button size="sm" disabled={!screenshotFile || uploadScreenshot.isPending} onClick={() => uploadScreenshot.mutate()}>
                <Upload className="h-4 w-4" />
              </Button>
            </div>
          </div>

          <p className="text-xs text-slate-500">
            Evidence items refresh automatically after upload. Full evidence listing UI (thumbnails, request/response viewer) is a next iteration.
          </p>
        </div>
      )}

      {tab === "reverse engineering" && (
        <div className="space-y-4">
          <div className="flex items-start gap-2 rounded-xl border border-warning/30 bg-warning/5 p-3 text-xs text-slate-400">
            <ShieldAlert className="h-4 w-4 flex-shrink-0 text-warning" />
            Evidence-only workspace. Dynamic analysis evidence is rejected unless sandbox isolation is confirmed.
          </div>

          {reArtifacts.length === 0 && (
            <p className="text-sm text-slate-500">No RE artifacts attached to this finding.</p>
          )}

          {reArtifacts.map((a) => (
            <div key={a.id} className="rounded-xl border border-border p-4">
              <div className="mb-2 flex items-center justify-between">
                <p className="flex items-center gap-2 text-sm font-medium">
                  <Microscope className="h-4 w-4 text-accent" /> {a.filename}
                </p>
                <Badge tone={a.conclusion === "confirmed" ? "critical" : a.conclusion === "refuted" ? "success" : "default"}>
                  {a.conclusion.replace(/_/g, " ")}
                </Badge>
              </div>
              <p className="mb-1 font-mono text-xs text-slate-500">{a.sha256_hash}</p>
              <p className="mb-2 text-xs text-slate-400">{a.source_asset_description}</p>
              {a.static_analysis_notes && (
                <p className="mb-2 text-xs text-slate-300">{a.static_analysis_notes}</p>
              )}
              <div className="flex items-center gap-1 text-xs text-slate-500">
                <Lock className="h-3 w-3" />
                Sandbox isolation confirmed: {a.sandbox_isolation_confirmed ? "yes" : "not yet"}
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "timeline" && (
        <div className="space-y-3">
          {auditEntries.length === 0 && <p className="text-sm text-slate-500">No audit history yet.</p>}
          {auditEntries.map((e) => (
            <div key={e.id} className="flex gap-3 border-l-2 border-border pl-4">
              <Clock className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-slate-500" />
              <div>
                <p className="text-sm font-medium capitalize">{e.action.replace(/_/g, " ")}</p>
                <p className="text-xs text-slate-500">{format(new Date(e.created_at), "yyyy-MM-dd HH:mm:ss")}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </Drawer>
  );
}
