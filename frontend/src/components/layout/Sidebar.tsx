import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  FolderKanban,
  Server,
  PlayCircle,
  ShieldAlert,
  Microscope,
  FileText,
  History,
  ClipboardList,
  Shield,
} from "lucide-react";
import { cn } from "@/lib/utils";

const navItems = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/projects", label: "Projects", icon: FolderKanban },
  { to: "/assets", label: "Assets", icon: Server },
  { to: "/scan-jobs", label: "Scan Jobs", icon: PlayCircle },
  { to: "/findings", label: "Findings", icon: ShieldAlert },
  { to: "/re-workspace", label: "Reverse Engineering", icon: Microscope },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/retest", label: "Retest", icon: History },
  { to: "/audit-log", label: "Audit Log", icon: ClipboardList },
];

export function Sidebar() {
  return (
    <aside className="hidden w-64 flex-col border-r border-border bg-card/40 backdrop-blur-xl md:flex">
      <div className="flex items-center gap-2 px-6 py-5">
        <div className="gradient-accent flex h-9 w-9 items-center justify-center rounded-xl">
          <Shield className="h-5 w-5 text-white" />
        </div>
        <div>
          <p className="text-sm font-bold leading-none">Exploit Matrix</p>
          <p className="text-xs text-slate-400">VAPlatform</p>
        </div>
      </div>

      <nav className="flex-1 space-y-1 px-3">
        {navItems.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors",
                isActive
                  ? "bg-primary/15 text-primary"
                  : "text-slate-400 hover:bg-white/5 hover:text-slate-200"
              )
            }
          >
            <Icon className="h-4 w-4" />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="px-6 py-4 text-xs text-slate-500">
        Vulnerability assessment orchestration — not an exploitation framework.
      </div>
    </aside>
  );
}
