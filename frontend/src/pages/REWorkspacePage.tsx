import { Microscope, ShieldAlert, Lock } from "lucide-react";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";

export function REWorkspacePage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">Reverse Engineering Workspace</h1>
        <p className="text-sm text-slate-400">
          Evidence-only static and sandboxed dynamic analysis for artifacts collected from authorized lab targets.
        </p>
      </div>

      <Card className="border-warning/30 bg-warning/5">
        <div className="flex gap-3">
          <ShieldAlert className="h-5 w-5 flex-shrink-0 text-warning" />
          <div className="text-sm text-slate-300">
            <p className="font-medium text-warning">Scope reminder</p>
            <p className="mt-1 text-slate-400">
              This workspace never generates exploit code or executes artifacts outside an isolated,
              network-disconnected sandbox. Dynamic analysis evidence is rejected by the API unless
              sandbox isolation is explicitly confirmed. Every artifact must be attached to an existing
              Finding and enters the same pending-verification workflow as any scanner detection.
            </p>
          </div>
        </div>
      </Card>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <Card>
          <CardHeader><CardTitle>Artifact Intake</CardTitle></CardHeader>
          <p className="text-sm text-slate-400">
            Attach a binary/firmware artifact to a finding with its SHA-256 hash and source asset description.
          </p>
        </Card>
        <Card>
          <CardHeader><CardTitle>Static Analysis</CardTitle></CardHeader>
          <p className="text-sm text-slate-400">
            Record disassembly notes, functions reviewed, extracted strings/symbols, and flagged dangerous calls.
          </p>
        </Card>
        <Card>
          <CardHeader><CardTitle>
            <span className="inline-flex items-center gap-1"><Lock className="h-3 w-3" /> Sandbox Session</span>
          </CardTitle></CardHeader>
          <p className="text-sm text-slate-400">
            Submit observational evidence from an air-gapped snapshot VM. Isolation must be confirmed or the
            submission is rejected.
          </p>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>
            <span className="inline-flex items-center gap-1"><Microscope className="h-3.5 w-3.5" /> Artifact list</span>
          </CardTitle>
        </CardHeader>
        <p className="text-sm text-slate-500">
          Select a finding from the Findings page to view or add RE artifacts for it. (Per-finding RE panel
          is wired to the backend API — see <code className="text-accent">/findings/&#123;id&#125;/re-artifacts</code>.)
        </p>
      </Card>
    </div>
  );
}
