import { useQuery } from "@tanstack/react-query";
import { Card } from "@/components/ui/card";
import { Table, THead, TBody, TR, TH, TD } from "@/components/ui/table";
import { apiClient } from "@/api/client";
import { format } from "date-fns";

export function AuditLogPage() {
  const { data: entries = [], isLoading } = useQuery({
    queryKey: ["audit-log"],
    queryFn: async () => (await apiClient.get("/audit-log")).data,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">Audit Log</h1>
        <p className="text-sm text-slate-400">Immutable record of every consequential action in the platform.</p>
      </div>

      <Card className="p-0">
        {isLoading ? (
          <p className="p-5 text-sm text-slate-400">Loading…</p>
        ) : (
          <Table>
            <THead>
              <TR><TH>Timestamp</TH><TH>Action</TH><TH>Entity</TH><TH>Details</TH></TR>
            </THead>
            <TBody>
              {entries.map((e: any) => (
                <TR key={e.id}>
                  <TD className="text-slate-400">{format(new Date(e.created_at), "yyyy-MM-dd HH:mm:ss")}</TD>
                  <TD className="font-medium">{e.action.replace(/_/g, " ")}</TD>
                  <TD className="text-slate-400">{e.entity_type}</TD>
                  <TD className="max-w-sm truncate text-xs text-slate-500">{JSON.stringify(e.details)}</TD>
                </TR>
              ))}
              {entries.length === 0 && (
                <TR><TD colSpan={4} className="py-8 text-center text-slate-500">No audit entries yet.</TD></TR>
              )}
            </TBody>
          </Table>
        )}
      </Card>
    </div>
  );
}
