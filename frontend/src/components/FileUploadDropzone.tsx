"use client";

import React, { useRef, useState } from "react";
import {
  AlertCircle,
  FileSpreadsheet,
  FileText,
  Loader2,
  UploadCloud,
} from "lucide-react";
import {
  uploadWorkspaceFile,
  type UploadAnalysisResponse,
  type WorkspaceId,
} from "@/lib/api";

const ACCEPTED_EXTENSIONS = [".csv", ".xlsx", ".json", ".pdf", ".docx"];
const MAX_SIZE_BYTES = 10 * 1024 * 1024;

interface FileUploadDropzoneProps {
  workspace: WorkspaceId;
  activeFile: UploadAnalysisResponse | null;
  recentFiles: UploadAnalysisResponse[];
  onUploadComplete: (result: UploadAnalysisResponse) => void;
  onSelectRecent: (file: UploadAnalysisResponse) => void;
}

export default function FileUploadDropzone({
  workspace,
  activeFile,
  recentFiles,
  onUploadComplete,
  onSelectRecent,
}: FileUploadDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const processFile = async (file: File) => {
    setError(null);
    const ext = "." + (file.name.split(".").pop() || "").toLowerCase();
    if (!ACCEPTED_EXTENSIONS.includes(ext)) {
      setError(
        `Unsupported file '${ext}'. Accepted: ${ACCEPTED_EXTENSIONS.join(", ")}.`
      );
      return;
    }
    if (file.size > MAX_SIZE_BYTES) {
      setError("File exceeds the 10 MB maximum upload size.");
      return;
    }

    setUploading(true);
    try {
      const result = await uploadWorkspaceFile(file, workspace);
      onUploadComplete(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) void processFile(file);
  };

  return (
    <div className="rounded-2xl border border-white/10 bg-[#111827] p-5">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold text-white">
            Deterministic File Ingestion
          </h2>
          <p className="text-xs text-gray-400">
            Pandas computes stats first; Gemini narrates verified metrics only (max 10 MB).
          </p>
        </div>
        <div className="flex flex-wrap gap-1">
          {ACCEPTED_EXTENSIONS.map((ext) => (
            <span
              key={ext}
              className="rounded border border-white/10 bg-[#0B0D12] px-2 py-0.5 font-mono text-[10px] text-gray-300"
            >
              {ext}
            </span>
          ))}
        </div>
      </div>

      <div
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") inputRef.current?.click();
        }}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-7 text-center transition ${
          dragging
            ? "border-[#E11D48] bg-[#E11D48]/10"
            : "border-white/15 bg-[#0B0D12]/70 hover:border-[#F59E0B]/60 hover:bg-[#0B0D12]"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".csv,.xlsx,.json,.pdf,.docx"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void processFile(file);
            e.target.value = "";
          }}
        />
        {uploading ? (
          <>
            <Loader2 className="h-8 w-8 animate-spin text-[#E11D48]" />
            <p className="mt-3 text-sm font-medium text-white">
              Running deterministic Pandas profiler & AI narration...
            </p>
          </>
        ) : (
          <>
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#E11D48]/15 text-[#E11D48]">
              <UploadCloud className="h-6 w-6" />
            </div>
            <p className="mt-3 text-sm font-medium text-white">
              Drop a file here or{" "}
              <span className="text-[#F59E0B] underline decoration-[#F59E0B]/50">
                browse local files
              </span>
            </p>
            <p className="mt-1 text-xs text-gray-500">
              Supports CSV, XLSX, JSON, PDF, DOCX • Enforced 10 MB limit
            </p>
          </>
        )}
      </div>

      {error && (
        <div className="mt-3 flex items-center gap-2 rounded-lg border border-[#E11D48]/40 bg-[#E11D48]/10 px-3 py-2 text-xs text-rose-200">
          <AlertCircle className="h-4 w-4 shrink-0 text-[#E11D48]" />
          <span>{error}</span>
        </div>
      )}

      {recentFiles.length > 0 && (
        <div className="mt-4 border-t border-white/10 pt-3">
          <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
            Recent Workspace Files
          </div>
          <div className="flex flex-wrap gap-2">
            {recentFiles.map((f) => {
              const selected = activeFile?.file_id === f.file_id;
              return (
                <button
                  key={f.file_id}
                  type="button"
                  onClick={() => onSelectRecent(f)}
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs transition ${
                    selected
                      ? "border-[#E11D48] bg-[#E11D48]/15 text-white"
                      : "border-white/10 bg-[#0B0D12] text-gray-300 hover:border-white/25"
                  }`}
                >
                  {f.file_type === "tabular" ? (
                    <FileSpreadsheet className="h-3.5 w-3.5 text-[#F59E0B]" />
                  ) : (
                    <FileText className="h-3.5 w-3.5 text-[#E11D48]" />
                  )}
                  <span className="max-w-[170px] truncate">{f.filename}</span>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
