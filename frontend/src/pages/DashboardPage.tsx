import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  FolderKanban, Server, PlayCircle, Clock, CheckCircle2, XCircle, RotateCcw, ShieldAlert,
} from "lucide-react";
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, BarChart, Bar, XAxis, YAxis, CartesianGrid } from "recharts";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { apiClient } from "@/api/client";
import type { Finding, Project } from "@/types";

const severityColors: Record<string, string> = {
  critical: "#DC2626",
  high: "#F59E0B",
  medium: "#2563EB",
  low: "#16A34A",
  info: "#6B7280",
};

function StatCard({
  icon: Icon, label, value, tone = "text-slate-100",
}: { icon: any; label: string; value: number | string; tone?: string }) {
  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
      <Card className="flex items-center gap-4">
        <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-white/5">
          <Icon className={`h-5 w-5 ${tone}`} />
        </div>
        <div>
          <p className={`text-2xl font-bold ${tone}`}>{value}</p>
          <p className="text-xs text-slate-400">{label}</p>
        </div>
      </Card>
    </motion.div>
  );
}

export function DashboardPage() {
  const { data: projects = [] } = useQuery({
    queryKey: ["projects"],
    queryFn: async () => (await apiClient.get<Project[]>("/projects")).data,
  });

  const { data: findings = [] } = useQuery({
    queryKey: ["findings"],
    queryFn: async () => (await apiClient.get<Finding[]>("/findings")).data,
  });

  const pending = findings.filter((f) => f.status === "pending").length;
  const confirmed = findings.filter((f) => f.status === "confirmed").length;
  const falsePositives = findings.filter((f) => f.status === "false_positive").length;
  const critical = findings.filter((f) => f.severity === "critical").length;
  const retestRequired = findings.filter((f) => f.status === "retest_required").length;

  const severityData = ["critical", "high", "medium", "low", "info"].map((sev) => ({
    name: sev,
    value: findings.filter((f) => f.severity === sev).length,
  }));

  const statusData = ["pending", "confirmed", "false_positive", "accepted_risk", "fixed", "retest_required"].map(
    (s) => ({ status: s.replace("_", " "), count: findings.filter((f) => f.status === s).length })
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">Dashboard</h1>
        <p className="text-sm text-slate-400">Overview across all active assessment projects.</p>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4 xl:grid-cols-4">
        <StatCard icon={FolderKanban} label="Total Projects" value={projects.length} />
        <StatCard icon={Server} label="Assets" value="—" />
        <StatCard icon={PlayCircle} label="Scan Jobs Running" value="—" tone="text-accent" />
        <StatCard icon={Clock} label="Pending Findings" value={pending} tone="text-warning" />
        <StatCard icon={CheckCircle2} label="Confirmed Findings" value={confirmed} tone="text-success" />
        <StatCard icon={XCircle} label="False Positives" value={falsePositives} tone="text-slate-400" />
        <StatCard icon={RotateCcw} label="Retests Required" value={retestRequired} tone="text-primary" />
        <StatCard icon={ShieldAlert} label="Critical Findings" value={critical} tone="text-danger" />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Findings by Severity</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={severityData} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={3}>
                  {severityData.map((entry) => (
                    <Cell key={entry.name} fill={severityColors[entry.name]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: "#111827", border: "1px solid #1F2937", borderRadius: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Findings by Verification Status</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={statusData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1F2937" />
                <XAxis dataKey="status" tick={{ fill: "#94A3B8", fontSize: 11 }} interval={0} angle={-15} textAnchor="end" height={50} />
                <YAxis tick={{ fill: "#94A3B8", fontSize: 11 }} allowDecimals={false} />
                <Tooltip contentStyle={{ background: "#111827", border: "1px solid #1F2937", borderRadius: 12 }} />
                <Bar dataKey="count" fill="#2563EB" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
