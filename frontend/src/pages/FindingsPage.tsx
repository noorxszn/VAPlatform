import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, XCircle, Search } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge, severityTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Table, THead, TBody, TR, TH, TD } from "@/components/ui/table";
import { FindingDetailDrawer } from "@/components/features/FindingDetailDrawer";
import { apiClient } from "@/api/client";
import type { Finding, FindingStatus } from "@/types";

const statusTone: Record<FindingStatus, "critical" | "high" | "medium" | "low" | "info" | "success" | "default"> = {
  pending: "info",
  confirmed: "critical",
  false_positive: "default",
  accepted_risk: "medium",
  fixed: "success",
  retest_required: "high",
};

export function FindingsPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<FindingStatus | "">("");
  const [selectedFindingId, setSelectedFindingId] = useState<string | null>(null);

  const { data: findings = [], isLoading } = useQuery({
    queryKey: ["findings", statusFilter],
    queryFn: async () =>
      (
        await apiClient.get<Finding[]>("/findings", {
          params: statusFilter ? { status: statusFilter } : {},
        })
      ).data,
  });

  const updateStatus = useMutation({
    mutationFn: async ({ id, status, reason }: { id: string; status: FindingStatus; reason?: string }) =>
      apiClient.patch(`/findings/${id}/status`, { status, reason }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["findings"] }),
  });

  const filtered = findings.filter((f) => f.title.toLowerCase().includes(search.toLowerCase()));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">Findings</h1>
        <p className="text-sm text-slate-400">Every automated detection starts in Pending until an analyst verifies it.</p>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative w-64">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
          <Input placeholder="Search findings…" value={search} onChange={(e) => setSearch(e.target.value)} className="pl-9" />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as FindingStatus | "")}
          className="h-10 rounded-xl border border-border bg-card px-3 text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-primary/50"
        >
          <option value="">All statuses</option>
          <option value="pending">Pending</option>
          <option value="confirmed">Confirmed</option>
          <option value="false_positive">False Positive</option>
          <option value="accepted_risk">Accepted Risk</option>
          <option value="fixed">Fixed</option>
          <option value="retest_required">Retest Required</option>
        </select>
      </div>

      <Card className="p-0">
        {isLoading ? (
          <p className="p-5 text-sm text-slate-400">Loading findings…</p>
        ) : (
          <Table>
            <THead>
              <TR>
                <TH>Title</TH>
                <TH>Severity</TH>
                <TH>CVE</TH>
                <TH>CVSS</TH>
                <TH>Priority</TH>
                <TH>Status</TH>
                <TH>Source</TH>
                <TH className="text-right">Actions</TH>
              </TR>
            </THead>
            <TBody>
              {filtered.map((f) => (
                <TR key={f.id} className="cursor-pointer" onClick={() => setSelectedFindingId(f.id)}>
                  <TD className="max-w-xs truncate font-medium">{f.title}</TD>
                  <TD>
                    <Badge tone={severityTone(f.severity)}>{f.severity.toUpperCase()}</Badge>
                  </TD>
                  <TD className="text-slate-400">{f.cve_id ?? "—"}</TD>
                  <TD className="text-slate-400">{f.cvss_score ?? "—"}</TD>
                  <TD className="text-slate-400">{f.priority_score ?? "—"}</TD>
                  <TD>
                    <Badge tone={statusTone[f.status]}>{f.status.replace("_", " ")}</Badge>
                  </TD>
                  <TD className="text-slate-400">{f.source_tool}</TD>
                  <TD className="text-right" onClick={(e) => e.stopPropagation()}>
                    {f.status === "pending" && (
                      <div className="flex justify-end gap-2">
                        <Button
                          size="sm"
                          variant="success"
                          onClick={() => updateStatus.mutate({ id: f.id, status: "confirmed" })}
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" /> Confirm
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() =>
                            updateStatus.mutate({
                              id: f.id,
                              status: "false_positive",
                              reason: "Marked false positive by analyst",
                            })
                          }
                        >
                          <XCircle className="h-3.5 w-3.5" /> False Positive
                        </Button>
                      </div>
                    )}
                  </TD>
                </TR>
              ))}
              {filtered.length === 0 && (
                <TR>
                  <TD colSpan={8} className="py-8 text-center text-slate-500">
                    No findings match this filter.
                  </TD>
                </TR>
              )}
            </TBody>
          </Table>
        )}
      </Card>

      <FindingDetailDrawer findingId={selectedFindingId} onClose={() => setSelectedFindingId(null)} />
    </div>
  );
}
