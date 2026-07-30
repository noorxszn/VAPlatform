import * as React from "react";
import { cn } from "@/lib/utils";

type BadgeTone = "critical" | "high" | "medium" | "low" | "info" | "success" | "default";

const toneClasses: Record<BadgeTone, string> = {
  critical: "bg-danger/15 text-danger border-danger/30",
  high: "bg-warning/15 text-warning border-warning/30",
  medium: "bg-primary/15 text-primary border-primary/30",
  low: "bg-success/15 text-success border-success/30",
  info: "bg-slate-500/15 text-slate-300 border-slate-500/30",
  success: "bg-success/15 text-success border-success/30",
  default: "bg-white/5 text-slate-300 border-white/10",
};

export function Badge({
  tone = "default",
  className,
  ...props
}: React.HTMLAttributes<HTMLSpanElement> & { tone?: BadgeTone }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium",
        toneClasses[tone],
        className
      )}
      {...props}
    />
  );
}

export function severityTone(severity: string): BadgeTone {
  switch (severity) {
    case "critical": return "critical";
    case "high": return "high";
    case "medium": return "medium";
    case "low": return "low";
    default: return "info";
  }
}
