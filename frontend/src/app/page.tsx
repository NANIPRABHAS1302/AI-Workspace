"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Briefcase,
  Cpu,
  Database,
  Download,
  FileSpreadsheet,
  GraduationCap,
  Lightbulb,
  ShieldCheck,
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

export default function LandingPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((res) => {
        if (active) {
          setHealth(res);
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
    <div className="min-h-screen bg-[#0B0D12] text-gray-100">
      {/* Top Navigation */}
      <header className="border-b border-white/10 bg-[#0B0D12]/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#E11D48] text-white shadow-crimsonGlow">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <div className="text-base font-bold tracking-tight text-white">
                AI Workspace
              </div>
              <div className="text-[11px] font-medium text-[#F59E0B]">
                Version 0.1 • Multi-Workspace Platform
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden items-center gap-2 rounded-full border border-white/10 bg-[#111827] px-3.5 py-1.5 text-xs sm:flex">
              <span
                className={`h-2 w-2 rounded-full ${
                  offline
                    ? "bg-red-500"
                    : health
                    ? "bg-emerald-400"
                    : "bg-[#F59E0B] animate-pulse"
                }`}
              />
              <span className="text-gray-300">
                {offline
                  ? "FastAPI Offline (port 8000)"
                  : health
                  ? `FastAPI Online • ${health.model}`
                  : "Checking FastAPI..."}
              </span>
            </div>
            <Link
              href="/student"
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#E11D48] px-4 py-2 text-xs font-semibold text-white transition hover:bg-rose-500"
            >
              Launch App
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="mx-auto max-w-7xl px-6 py-12 lg:py-16">
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-2 rounded-full border border-[#E11D48]/40 bg-[#E11D48]/10 px-3 py-1 text-xs font-medium text-rose-200">
            <ShieldCheck className="h-3.5 w-3.5 text-[#E11D48]" />
            Deterministic Pandas Analytics First • Gemini 3.5 Flash Lite Narration
          </div>
          <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-white sm:text-5xl">
            Four Focused AI Workspaces.{" "}
            <span className="text-[#E11D48]">Zero Hallucinated Math.</span>
          </h1>
          <p className="mt-4 text-base leading-relaxed text-gray-400 sm:text-lg">
            Upload spreadsheets or documents up to 10 MB, inspect exact Python/Pandas KPIs
            and Recharts visuals, chat in workspace context via FastAPI, and export clean
            artifacts in 7 formats.
          </p>
        </div>

        {/* 4 Workspace Cards */}
        <section className="mt-10 grid grid-cols-1 gap-5 md:grid-cols-2">
          {WORKSPACES.map((ws) => {
            const Icon = ICONS[ws.id];
            const isCrimson = ws.accent === "crimson";
            return (
              <Link
                key={ws.id}
                href={ws.href}
                className="group relative flex flex-col justify-between overflow-hidden rounded-2xl border border-white/10 bg-[#111827] p-6 transition hover:-translate-y-0.5 hover:border-white/25 hover:bg-[#161F32]"
              >
                <div
                  className={`absolute inset-x-0 top-0 h-1 ${
                    isCrimson ? "bg-[#E11D48]" : "bg-[#F59E0B]"
                  }`}
                />

                <div>
                  <div className="flex items-center justify-between gap-3">
                    <div
                      className={`flex h-11 w-11 items-center justify-center rounded-xl ${
                        isCrimson
                          ? "bg-[#E11D48]/15 text-[#E11D48]"
                          : "bg-[#F59E0B]/15 text-[#F59E0B]"
                      }`}
                    >
                      <Icon className="h-6 w-6" />
                    </div>
                    <span className="rounded-full border border-white/10 bg-[#0B0D12] px-3 py-1 text-[11px] font-medium text-gray-300">
                      {ws.badge}
                    </span>
                  </div>

                  <h2 className="mt-5 text-xl font-bold text-white">
                    {ws.name}
                  </h2>
                  <p className="mt-1 text-xs font-medium text-[#F59E0B]">
                    {ws.tagline}
                  </p>
                  <p className="mt-3 text-sm leading-relaxed text-gray-400">
                    {ws.description}
                  </p>

                  <ul className="mt-4 space-y-1.5">
                    {ws.capabilities.map((cap) => (
                      <li
                        key={cap}
                        className="flex items-center gap-2 text-xs text-gray-300"
                      >
                        <span
                          className={`h-1.5 w-1.5 rounded-full ${
                            isCrimson ? "bg-[#E11D48]" : "bg-[#F59E0B]"
                          }`}
                        />
                        {cap}
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="mt-6 flex items-center justify-between border-t border-white/10 pt-4 text-sm font-semibold text-white">
                  <span className="font-mono text-xs text-gray-500">
                    {ws.href}
                  </span>
                  <span className="inline-flex items-center gap-1.5 text-xs text-white transition group-hover:translate-x-1">
                    Open Workspace
                    <ArrowRight
                      className={`h-4 w-4 ${
                        isCrimson ? "text-[#E11D48]" : "text-[#F59E0B]"
                      }`}
                    />
                  </span>
                </div>
              </Link>
            );
          })}
        </section>

        {/* Architecture Capability Strip */}
        <section className="mt-12 grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-white/10 bg-[#111827] p-5">
            <FileSpreadsheet className="h-5 w-5 text-[#E11D48]" />
            <h3 className="mt-3 text-sm font-semibold text-white">
              5 Validated Ingest Formats
            </h3>
            <p className="mt-1 text-xs leading-relaxed text-gray-400">
              Strict 10 MB guardrails for <code className="text-gray-200">.csv</code>,{" "}
              <code className="text-gray-200">.xlsx</code>,{" "}
              <code className="text-gray-200">.json</code>,{" "}
              <code className="text-gray-200">.pdf</code>, and{" "}
              <code className="text-gray-200">.docx</code>.
            </p>
          </div>
          <div className="rounded-xl border border-white/10 bg-[#111827] p-5">
            <Cpu className="h-5 w-5 text-[#F59E0B]" />
            <h3 className="mt-3 text-sm font-semibold text-white">
              Backend-Only Gemini Gateway
            </h3>
            <p className="mt-1 text-xs leading-relaxed text-gray-400">
              The browser only communicates with{" "}
              <code className="text-gray-200">localhost:8000/api/...</code>. All keys
              and Pandas computations stay isolated in FastAPI.
            </p>
          </div>
          <div className="rounded-xl border border-white/10 bg-[#111827] p-5">
            <div className="flex items-center gap-2">
              <Download className="h-5 w-5 text-[#E11D48]" />
              <Database className="h-5 w-5 text-[#F59E0B]" />
            </div>
            <h3 className="mt-3 text-sm font-semibold text-white">
              7 Export Formats + SQLite Store
            </h3>
            <p className="mt-1 text-xs leading-relaxed text-gray-400">
              Stream reports as <code className="text-gray-200">CSV</code>,{" "}
              <code className="text-gray-200">XLSX</code>,{" "}
              <code className="text-gray-200">JSON</code>,{" "}
              <code className="text-gray-200">MD</code>,{" "}
              <code className="text-gray-200">DOCX</code>,{" "}
              <code className="text-gray-200">PDF</code>, or{" "}
              <code className="text-gray-200">PPTX</code>.
            </p>
          </div>
        </section>
      </main>
    </div>
  );
}
