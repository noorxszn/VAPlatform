import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { RotateCcw } from "lucide-react";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { apiClient } from "@/api/client";
import type { Project, ScanJob } from "@/types";

export function RetestPage() {
  const [projectId, setProjectId] = useState("");
  const [baselineId, setBaselineId] = useState("");
  const [currentId, setCurrentId] = useState("");
  const [result, setResult] = useState<any>(null);

  const { data: projects = [] } = useQuery({
    queryKey: ["projects"],
    queryFn: async () => (await apiClient.get<Project[]>("/projects")).data,
  });

  const { data: scanJobs = [] } = useQuery({
    queryKey: ["scan-jobs", projectId],
    enabled: !!projectId,
    queryFn: async () => (await apiClient.get<ScanJob[]>(`/projects/${projectId}/scan-jobs`)).data,
  });

  const runRetest = useMutation({
    mutationFn: async () =>
      (
        await apiClient.post(`/projects/${projectId}/retest`, null, {
          params: { baseline_scan_job_id: baselineId, current_scan_job_id: currentId },
        })
      ).data,
    onSuccess: setResult,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">Retest &amp; Baseline Comparison</h1>
        <p className="text-sm text-slate-400">Compare a remediation scan against a stored baseline.</p>
      </div>

      <Card className="max-w-lg space-y-3">
        <CardHeader><CardTitle>Run Comparison</CardTitle></CardHeader>
        <select value={projectId} onChange={(e) => setProjectId(e.target.value)} className="h-10 w-full rounded-xl border border-border bg-card px-3 text-sm">
          <option value="">Select a project…</option>
          {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
        <select value={baselineId} onChange={(e) => setBaselineId(e.target.value)} className="h-10 w-full rounded-xl border border-border bg-card px-3 text-sm">
          <option value="">Baseline scan job…</option>
          {scanJobs.map((s) => <option key={s.id} value={s.id}>{s.tool} — {s.profile_name} ({s.status})</option>)}
        </select>
        <select value={currentId} onChange={(e) => setCurrentId(e.target.value)} className="h-10 w-full rounded-xl border border-border bg-card px-3 text-sm">
          <option value="">Current scan job…</option>
          {scanJobs.map((s) => <option key={s.id} value={s.id}>{s.tool} — {s.profile_name} ({s.status})</option>)}
        </select>
        <Button className="w-full" disabled={!baselineId || !currentId} onClick={() => runRetest.mutate()}>
          <RotateCcw className="h-4 w-4" /> Run Retest
        </Button>

        {result && (
          <div className="grid grid-cols-3 gap-2 pt-2 text-center text-sm">
            <div className="rounded-xl border border-success/30 bg-success/10 p-3"><p className="text-lg font-bold text-success">{result.resolved_count}</p><p className="text-xs text-slate-400">Resolved</p></div>
            <div className="rounded-xl border border-warning/30 bg-warning/10 p-3"><p className="text-lg font-bold text-warning">{result.still_open_count}</p><p className="text-xs text-slate-400">Still Open</p></div>
            <div className="rounded-xl border border-danger/30 bg-danger/10 p-3"><p className="text-lg font-bold text-danger">{result.new_count}</p><p className="text-xs text-slate-400">New</p></div>
          </div>
        )}
      </Card>
    </div>
  );
}
