"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  FolderKanban,
  Sparkles,
  Scale,
  Lightbulb,
  ShieldCheck,
  Download,
  Cpu,
  FileText,
  Network,
  Play,
  PackageCheck,
} from "lucide-react";
import { API_BASE } from "@/lib/api";
import { cn } from "@/components/ui/primitives";

const NAV_ITEMS = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/campaigns", label: "Campaign Explorer", icon: FolderKanban },
  { href: "/creatives", label: "Creative Intelligence", icon: Sparkles },
  { href: "/decisions", label: "Decision Center", icon: Scale },
  { href: "/insights", label: "Strategist Insights", icon: Lightbulb },
  { href: "/evaluation", label: "Evaluation", icon: ShieldCheck },
  { href: "/executive", label: "Executive Reports", icon: FileText },
  { href: "/architecture", label: "System Architecture", icon: Network },
  { href: "/demo", label: "Hackathon Demo", icon: Play },
  { href: "/submission", label: "Submission Center", icon: PackageCheck },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="fixed inset-y-0 left-0 z-40 hidden w-64 flex-col border-r border-white/10 bg-[#090C13]/95 backdrop-blur-xl lg:flex">
      <div className="flex items-center gap-3 border-b border-white/10 px-5 py-5">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 via-indigo-500 to-violet-600 shadow-lg shadow-blue-500/25">
          <Cpu className="h-5 w-5 text-white" />
        </div>
        <div>
          <p className="text-sm font-semibold tracking-tight text-white">
            OrchestrateAI
          </p>
          <p className="text-[11px] text-slate-400">
            Marketing Decision Agent
          </p>
        </div>
      </div>

      <nav className="flex-1 space-y-1 px-3 py-5">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all",
                active
                  ? "bg-gradient-to-r from-blue-500/20 to-violet-500/15 text-white border border-blue-500/30 shadow-sm"
                  : "text-slate-400 hover:bg-white/5 hover:text-slate-100 border border-transparent"
              )}
            >
              <Icon
                className={cn(
                  "h-4 w-4",
                  active ? "text-blue-400" : "text-slate-500"
                )}
              />
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-white/10 p-4 space-y-3">
        <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/10 px-3 py-2">
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
            <span className="text-xs font-medium text-emerald-300">
              LangGraph 10-Module Engine
            </span>
          </div>
          <p className="mt-1 text-[11px] text-emerald-200/70">
            30 Campaigns · 500 Requests
          </p>
        </div>

        <a
          href={`${API_BASE}/api/export/output.csv`}
          className="flex w-full items-center justify-center gap-2 rounded-xl border border-white/15 bg-white/5 px-3 py-2 text-xs font-medium text-slate-200 transition hover:bg-white/10"
        >
          <Download className="h-3.5 w-3.5 text-blue-400" />
          Export output.csv
        </a>
      </div>
    </aside>
  );
}
