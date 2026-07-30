import { useQuery } from "@tanstack/react-query";
import { Card } from "@/components/ui/card";
import { Table, THead, TBody, TR, TH, TD } from "@/components/ui/table";
import { apiClient } from "@/api/client";
import type { Asset, Project } from "@/types";
import { useState } from "react";

export function AssetsPage() {
  const [projectId, setProjectId] = useState<string>("");

  const { data: projects = [] } = useQuery({
    queryKey: ["projects"],
    queryFn: async () => (await apiClient.get<Project[]>("/projects")).data,
  });

  const { data: assets = [], isLoading } = useQuery({
    queryKey: ["assets", projectId],
    enabled: !!projectId,
    queryFn: async () => (await apiClient.get<Asset[]>(`/projects/${projectId}/assets`)).data,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">Asset Inventory</h1>
        <p className="text-sm text-slate-400">Discovered and manually tracked hosts, scoped per project.</p>
      </div>

      <select
        value={projectId}
        onChange={(e) => setProjectId(e.target.value)}
        className="h-10 rounded-xl border border-border bg-card px-3 text-sm text-slate-100"
      >
        <option value="">Select a project…</option>
        {projects.map((p) => (
          <option key={p.id} value={p.id}>{p.name}</option>
        ))}
      </select>

      <Card className="p-0">
        {!projectId ? (
          <p className="p-5 text-sm text-slate-500">Select a project to view its asset inventory.</p>
        ) : isLoading ? (
          <p className="p-5 text-sm text-slate-400">Loading assets…</p>
        ) : (
          <Table>
            <THead>
              <TR>
                <TH>IP Address</TH><TH>Hostname</TH><TH>OS</TH><TH>Open Ports</TH><TH>Criticality</TH><TH>Risk Score</TH>
              </TR>
            </THead>
            <TBody>
              {assets.map((a) => (
                <TR key={a.id}>
                  <TD>{a.ip_address ?? "—"}</TD>
                  <TD>{a.hostname ?? "—"}</TD>
                  <TD>{a.operating_system ?? "—"}</TD>
                  <TD>{a.open_ports?.join(", ") ?? "—"}</TD>
                  <TD>{a.criticality}/5</TD>
                  <TD>{a.risk_score ?? "—"}</TD>
                </TR>
              ))}
              {assets.length === 0 && (
                <TR><TD colSpan={6} className="py-8 text-center text-slate-500">No assets recorded yet for this project.</TD></TR>
              )}
            </TBody>
          </Table>
        )}
      </Card>
    </div>
  );
}
