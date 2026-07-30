import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, ShieldCheck, X } from "lucide-react";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { apiClient } from "@/api/client";
import type { Project } from "@/types";

export function ProjectsPage() {
  const queryClient = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [authRef, setAuthRef] = useState("");
  const [targets, setTargets] = useState("");

  const { data: projects = [], isLoading } = useQuery({
    queryKey: ["projects"],
    queryFn: async () => (await apiClient.get<Project[]>("/projects")).data,
  });

  const createProject = useMutation({
    mutationFn: async () => {
      const allowlist_entries = targets
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean)
        .map((target) => ({ target, is_exclusion: false }));
      return apiClient.post("/projects", {
        name,
        authorization_reference: authRef,
        allowlist_entries,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      setShowForm(false);
      setName("");
      setAuthRef("");
      setTargets("");
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold">Projects</h1>
          <p className="text-sm text-slate-400">Each project scopes its own authorized target allowlist.</p>
        </div>
        <Button onClick={() => setShowForm((v) => !v)}>
          <Plus className="h-4 w-4" />
          New Project
        </Button>
      </div>

      {showForm && (
        <Card>
          <CardHeader>
            <CardTitle>Create Project</CardTitle>
            <button onClick={() => setShowForm(false)} className="text-slate-400 hover:text-slate-200">
              <X className="h-4 w-4" />
            </button>
          </CardHeader>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createProject.mutate();
            }}
            className="space-y-3"
          >
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-400">Project name</label>
              <Input value={name} onChange={(e) => setName(e.target.value)} required />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-400">
                Authorization reference (signed engagement letter)
              </label>
              <Input value={authRef} onChange={(e) => setAuthRef(e.target.value)} required />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-400">
                Authorized targets (comma-separated CIDR/IP/hostname)
              </label>
              <Input
                value={targets}
                onChange={(e) => setTargets(e.target.value)}
                placeholder="10.10.10.0/24, dvwa.lab.local"
              />
            </div>
            <Button type="submit" disabled={createProject.isPending}>
              Create Project
            </Button>
          </form>
        </Card>
      )}

      {isLoading ? (
        <p className="text-sm text-slate-400">Loading projects…</p>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {projects.map((p) => (
            <Card key={p.id}>
              <CardHeader>
                <CardTitle className="normal-case text-base font-semibold text-slate-100">{p.name}</CardTitle>
                <Badge tone={p.is_active ? "success" : "default"}>{p.is_active ? "Active" : "Inactive"}</Badge>
              </CardHeader>
              <p className="mb-3 text-sm text-slate-400">{p.description || "No description provided."}</p>
              <div className="flex items-center gap-2 text-xs text-slate-500">
                <ShieldCheck className="h-3.5 w-3.5 text-success" />
                {p.allowlist_entries.length} allowlisted target(s)
              </div>
            </Card>
          ))}
          {projects.length === 0 && (
            <p className="col-span-full text-sm text-slate-500">No projects yet — create one to get started.</p>
          )}
        </div>
      )}
    </div>
  );
}
