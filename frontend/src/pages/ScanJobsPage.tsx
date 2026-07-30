import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PlayCircle, XCircle, RefreshCw } from "lucide-react";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Table, THead, TBody, TR, TH, TD } from "@/components/ui/table";
import { apiClient } from "@/api/client";
import type { Project, ScanJob, ScanJobStatus } from "@/types";

const TOOL_PROFILES: Record<string, string[]> = {
  nmap: ["safe-discovery", "safe-full-tcp"],
  nikto: ["passive-web"],
  zap_baseline: ["zap-baseline-passive"],
};

const statusTone: Record<ScanJobStatus, "info" | "success" | "critical" | "default" | "high"> = {
  queued: "info",
  running: "high",
  completed: "success",
  failed: "critical",
  cancelled: "default",
  timed_out: "critical",
};

export function ScanJobsPage() {
  const queryClient = useQueryClient();
  const [projectId, setProjectId] = useState("");
  const [tool, setTool] = useState<keyof typeof TOOL_PROFILES>("nmap");
  const [profile, setProfile] = useState(TOOL_PROFILES.nmap[0]);
  const [targets, setTargets] = useState("");
  const [error, setError] = useState<string | null>(null);

  const { data: projects = [] } = useQuery({
    queryKey: ["projects"],
    queryFn: async () => (await apiClient.get<Project[]>("/projects")).data,
  });

  const { data: scanJobs = [], isLoading } = useQuery({
    queryKey: ["scan-jobs", projectId],
    enabled: !!projectId,
    refetchInterval: 5000, // poll for live status updates while jobs run
    queryFn: async () => (await apiClient.get<ScanJob[]>(`/projects/${projectId}/scan-jobs`)).data,
  });

  const createJob = useMutation({
    mutationFn: async () => {
      setError(null);
      const targetList = targets.split(",").map((t) => t.trim()).filter(Boolean);
      return apiClient.post(`/projects/${projectId}/scan-jobs`, {
        tool, profile_name: profile, targets: targetList, timeout_seconds: 900,
      });
    },
    onSuccess: () => {
      setTargets("");
      queryClient.invalidateQueries({ queryKey: ["scan-jobs", projectId] });
    },
    onError: (err: any) => {
      setError(err?.response?.data?.detail?.message || err?.response?.data?.detail || "Failed to create scan job.");
    },
  });

  const cancelJob = useMutation({
    mutationFn: async (jobId: string) => apiClient.post(`/projects/${projectId}/scan-jobs/${jobId}/cancel`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["scan-jobs", projectId] }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">Scan Jobs</h1>
        <p className="text-sm text-slate-400">
          Every target is validated against the project allowlist before anything runs — out-of-scope
          targets are rejected and logged, not silently skipped.
        </p>
      </div>

      <Card className="max-w-2xl">
        <CardHeader><CardTitle>Create Scan</CardTitle></CardHeader>
        <div className="space-y-3">
          <select
            value={projectId}
            onChange={(e) => setProjectId(e.target.value)}
            className="h-10 w-full rounded-xl border border-border bg-card px-3 text-sm"
          >
            <option value="">Select a project…</option>
            {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>

          <div className="grid grid-cols-2 gap-3">
            <select
              value={tool}
              onChange={(e) => {
                const newTool = e.target.value as keyof typeof TOOL_PROFILES;
                setTool(newTool);
                setProfile(TOOL_PROFILES[newTool][0]);
              }}
              className="h-10 rounded-xl border border-border bg-card px-3 text-sm"
            >
              {Object.keys(TOOL_PROFILES).map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
            <select
              value={profile}
              onChange={(e) => setProfile(e.target.value)}
              className="h-10 rounded-xl border border-border bg-card px-3 text-sm"
            >
              {TOOL_PROFILES[tool].map((p) => <option key={p} value={p}>{p}</option>)}
            </select>
          </div>

          <Input
            value={targets}
            onChange={(e) => setTargets(e.target.value)}
            placeholder="Targets (comma-separated) — must be on the project allowlist"
          />

          {error && (
            <p className="rounded-lg border border-danger/30 bg-danger/10 p-2 text-xs text-danger">{error}</p>
          )}

          <Button
            className="w-full"
            disabled={!projectId || !targets || createJob.isPending}
            onClick={() => createJob.mutate()}
          >
            <PlayCircle className="h-4 w-4" /> Queue Scan
          </Button>
        </div>
      </Card>

      {projectId && (
        <Card className="p-0">
          <div className="flex items-center justify-between border-b border-border px-4 py-3">
            <p className="text-sm font-medium">Scan job history</p>
            <RefreshCw className="h-3.5 w-3.5 animate-spin text-slate-500" style={{ animationDuration: "3s" }} />
          </div>
          {isLoading ? (
            <p className="p-5 text-sm text-slate-400">Loading…</p>
          ) : (
            <Table>
              <THead>
                <TR><TH>Tool</TH><TH>Profile</TH><TH>Targets</TH><TH>Status</TH><TH className="text-right">Actions</TH></TR>
              </THead>
              <TBody>
                {scanJobs.map((job) => (
                  <TR key={job.id}>
                    <TD className="font-medium">{job.tool}</TD>
                    <TD className="text-slate-400">{job.profile_name}</TD>
                    <TD className="max-w-xs truncate text-slate-400">{job.target_spec}</TD>
                    <TD><Badge tone={statusTone[job.status]}>{job.status}</Badge></TD>
                    <TD className="text-right">
                      {(job.status === "queued" || job.status === "running") && (
                        <Button size="sm" variant="outline" onClick={() => cancelJob.mutate(job.id)}>
                          <XCircle className="h-3.5 w-3.5" /> Cancel
                        </Button>
                      )}
                    </TD>
                  </TR>
                ))}
                {scanJobs.length === 0 && (
                  <TR><TD colSpan={5} className="py-8 text-center text-slate-500">No scan jobs yet for this project.</TD></TR>
                )}
              </TBody>
            </Table>
          )}
        </Card>
      )}
    </div>
  );
}
