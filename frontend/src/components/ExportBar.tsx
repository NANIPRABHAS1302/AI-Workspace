"use client";

import React, { useState } from "react";
import { Check, Download, Loader2 } from "lucide-react";
import {
  downloadWorkspaceExport,
  type ChatMessage,
  type ExportFormat,
  type UploadAnalysisResponse,
  type WorkspaceId,
} from "@/lib/api";

const EXPORT_FORMATS: { id: ExportFormat; label: string }[] = [
  { id: "csv", label: "CSV" },
  { id: "xlsx", label: "XLSX" },
  { id: "json", label: "JSON" },
  { id: "md", label: "MD" },
  { id: "docx", label: "DOCX" },
  { id: "pdf", label: "PDF" },
  { id: "pptx", label: "PPTX" },
];

interface ExportBarProps {
  workspace: WorkspaceId;
  workspaceName: string;
  activeFile: UploadAnalysisResponse | null;
  chatMessages: ChatMessage[];
}

export default function ExportBar({
  workspace,
  workspaceName,
  activeFile,
  chatMessages,
}: ExportBarProps) {
  const [busyFormat, setBusyFormat] = useState<ExportFormat | null>(null);
  const [lastExported, setLastExported] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleExport = async (fmt: ExportFormat) => {
    setBusyFormat(fmt);
    setError(null);
    setLastExported(null);

    try {
      const title = activeFile
        ? `${activeFile.filename} — ${workspaceName}`
        : `${workspaceName} Workspace Report`;

      const fallbackSummary =
        activeFile?.ai_summary ||
        (chatMessages.length > 0
          ? chatMessages[chatMessages.length - 1].content
          : `Export generated from the ${workspaceName} workspace.`);

      const filename = await downloadWorkspaceExport({
        format: fmt,
        title,
        workspace,
        file_id: activeFile?.file_id || null,
        summary: fallbackSummary,
        kpi_cards: activeFile?.kpi_cards || [],
        profile: activeFile?.profile || {},
        rows: activeFile?.sample_rows || [],
        chat_messages: chatMessages.map((m) => ({
          role: m.role,
          content: m.content,
        })),
      });
      setLastExported(filename);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed.");
    } finally {
      setBusyFormat(null);
    }
  };

  return (
    <div className="rounded-xl border border-white/10 bg-[#111827] px-4 py-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Download className="h-4 w-4 text-[#F59E0B]" />
          <span className="text-xs font-semibold uppercase tracking-wider text-gray-300">
            Export Bar
          </span>
          <span className="hidden text-xs text-gray-500 sm:inline">
            • Stream analysis & chat via FastAPI
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {EXPORT_FORMATS.map((fmt) => {
            const isBusy = busyFormat === fmt.id;
            return (
              <button
                key={fmt.id}
                type="button"
                disabled={busyFormat !== null}
                onClick={() => handleExport(fmt.id)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-[#0B0D12] px-2.5 py-1.5 font-mono text-xs font-medium text-gray-200 transition hover:border-[#E11D48] hover:bg-[#E11D48]/15 hover:text-white disabled:opacity-50"
              >
                {isBusy ? (
                  <Loader2 className="h-3 w-3 animate-spin text-[#E11D48]" />
                ) : (
                  <span className="h-1.5 w-1.5 rounded-full bg-[#F59E0B]" />
                )}
                {fmt.label}
              </button>
            );
          })}
        </div>
      </div>

      {lastExported && (
        <div className="mt-2 flex items-center gap-1.5 text-xs text-emerald-400">
          <Check className="h-3.5 w-3.5" />
          <span>Downloaded {lastExported}</span>
        </div>
      )}
      {error && <div className="mt-2 text-xs text-[#E11D48]">{error}</div>}
    </div>
  );
}
