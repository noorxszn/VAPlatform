import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { FileText, Download } from "lucide-react";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { apiClient } from "@/api/client";
import type { Project } from "@/types";

export function ReportsPage() {
  const [projectId, setProjectId] = useState("");
  const [format, setFormat] = useState<"pdf" | "docx" | "html">("pdf");
  const [result, setResult] = useState<any>(null);

  const { data: projects = [] } = useQuery({
    queryKey: ["projects"],
    queryFn: async () => (await apiClient.get<Project[]>("/projects")).data,
  });

  const generate = useMutation({
    mutationFn: async () =>
      (await apiClient.post(`/projects/${projectId}/reports`, null, { params: { fmt: format } })).data,
    onSuccess: (data) => setResult(data),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">Reports</h1>
        <p className="text-sm text-slate-400">Generated exclusively from analyst-confirmed findings.</p>
      </div>

      <Card className="max-w-lg">
        <CardHeader><CardTitle>Generate Report</CardTitle></CardHeader>
        <div className="space-y-3">
          <select
            value={projectId}
            onChange={(e) => setProjectId(e.target.value)}
            className="h-10 w-full rounded-xl border border-border bg-card px-3 text-sm"
          >
            <option value="">Select a project…</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>

          <div className="flex gap-2">
            {(["pdf", "docx", "html"] as const).map((f) => (
              <button
                key={f}
                onClick={() => setFormat(f)}
                className={`flex-1 rounded-xl border px-3 py-2 text-sm uppercase ${
                  format === f ? "border-primary bg-primary/10 text-primary" : "border-border text-slate-400"
                }`}
              >
                {f}
              </button>
            ))}
          </div>

          <Button disabled={!projectId || generate.isPending} onClick={() => generate.mutate()} className="w-full">
            <FileText className="h-4 w-4" /> Generate Report
          </Button>

          {result && (
            <div className="flex items-center justify-between rounded-xl border border-border bg-white/[0.03] p-3 text-sm">
              <span>{result.finding_count} confirmed finding(s) included</span>
              <Download className="h-4 w-4 text-accent" />
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
