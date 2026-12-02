"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Briefcase,
  Cpu,
  GraduationCap,
  Home,
  Lightbulb,
  Sparkles,
  User,
} from "lucide-react";
import { fetchHealth, type HealthResponse, type WorkspaceId } from "@/lib/api";
import { WORKSPACES } from "@/lib/workspaces";

const ICONS: Record<WorkspaceId, React.ComponentType<{ className?: string }>> = {
  student: GraduationCap,
  jobs: Briefcase,
  business: Lightbulb,
  personal: User,
};

export default function Sidebar() {
  const pathname = usePathname();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((data) => {
        if (active) {
          setHealth(data);
          setOffline(false);
        }
      })
      .catch(() => {
        if (active) setOffline(true);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <aside className="flex w-full shrink-0 flex-col border-b border-white/10 bg-[#111827] lg:min-h-screen lg:w-64 lg:border-b-0 lg:border-r">
      {/* Brand */}
      <div className="flex items-center justify-between border-b border-white/10 px-5 py-4">
        <Link href="/" className="group flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#E11D48] text-white shadow-crimsonGlow transition group-hover:scale-105">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight text-white">
              AI Workspace
            </div>
            <div className="text-[11px] font-medium text-[#F59E0B]">
              v0.1 • Deterministic Core
            </div>
          </div>
        </Link>
      </div>

      {/* Navigation */}
      <nav className="flex flex-row gap-1 overflow-x-auto p-3 lg:flex-1 lg:flex-col lg:overflow-visible">
        <Link
          href="/"
          className={`flex items-center gap-3 whitespace-nowrap rounded-lg px-3 py-2.5 text-sm font-medium transition ${
            pathname === "/"
              ? "bg-white/10 text-white"
              : "text-gray-400 hover:bg-white/5 hover:text-white"
          }`}
        >
          <Home className="h-4 w-4 shrink-0" />
          <span>Overview</span>
        </Link>

        <div className="hidden px-3 pb-1 pt-4 text-[10px] font-semibold uppercase tracking-widest text-gray-500 lg:block">
          Workspaces
        </div>

        {WORKSPACES.map((ws) => {
          const Icon = ICONS[ws.id];
          const isActive = pathname === ws.href;
          const activeClasses =
            ws.accent === "crimson"
              ? "border-[#E11D48]/50 bg-[#E11D48]/15 text-white"
              : "border-[#F59E0B]/50 bg-[#F59E0B]/15 text-white";
          const iconClasses = isActive
            ? ws.accent === "crimson"
              ? "text-[#E11D48]"
              : "text-[#F59E0B]"
            : "text-gray-400";

          return (
            <Link
              key={ws.id}
              href={ws.href}
              className={`flex items-center gap-3 whitespace-nowrap rounded-lg border px-3 py-2.5 text-sm font-medium transition ${
                isActive
                  ? activeClasses
                  : "border-transparent text-gray-400 hover:bg-white/5 hover:text-white"
              }`}
            >
              <Icon className={`h-4 w-4 shrink-0 ${iconClasses}`} />
              <span>{ws.name}</span>
            </Link>
          );
        })}
      </nav>

      {/* Backend telemetry card */}
      <div className="hidden border-t border-white/10 p-4 lg:block">
        <div className="rounded-xl border border-white/10 bg-[#0B0D12] p-3">
          <div className="flex items-center justify-between text-xs">
            <span className="flex items-center gap-2 font-medium text-gray-300">
              <span
                className={`h-2 w-2 rounded-full ${
                  offline
                    ? "bg-red-500"
                    : health
                    ? "bg-emerald-400"
                    : "bg-[#F59E0B] animate-pulse"
                }`}
              />
              FastAPI Engine
            </span>
            <span className="font-mono text-[10px] text-gray-500">
              {offline ? "OFFLINE" : health ? "ONLINE" : "..."}
            </span>
          </div>
          <div className="mt-2 flex items-center gap-1.5 text-[11px] text-gray-400">
            <Cpu className="h-3.5 w-3.5 text-[#F59E0B]" />
            <span className="truncate font-mono">
              {health?.model || "gemini-3.5-flash-lite"}
            </span>
          </div>
          <div className="mt-1 text-[10px] text-gray-500">
            {health
              ? health.gemini_configured
                ? "Gemini Live Mode Active"
                : "Deterministic Mode (Set GEMINI_API_KEY)"
              : "Connecting to localhost:8000"}
          </div>
        </div>
      </div>
    </aside>
  );
}
