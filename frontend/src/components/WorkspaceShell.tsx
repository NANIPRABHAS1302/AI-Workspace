"use client";

import React, { useEffect, useState } from "react";
import { Award, Layers } from "lucide-react";
import {
  fetchWorkspaceFiles,
  type ChatMessage,
  type UploadAnalysisResponse,
  type WorkspaceId,
} from "@/lib/api";
import { getWorkspaceConfig } from "@/lib/workspaces";
import AnalyticsPanel from "./AnalyticsPanel";
import ChatPanel from "./ChatPanel";
import ExportBar from "./ExportBar";
import FileUploadDropzone from "./FileUploadDropzone";
import Sidebar from "./Sidebar";
import StudentProgressPanel from "./StudentProgressPanel";

interface WorkspaceShellProps {
  workspace: WorkspaceId;
  showStudentProgress?: boolean;
}

export default function WorkspaceShell({
  workspace,
  showStudentProgress = false,
}: WorkspaceShellProps) {
  const config = getWorkspaceConfig(workspace);
  const [activeFile, setActiveFile] = useState<UploadAnalysisResponse | null>(
    null
  );
  const [recentFiles, setRecentFiles] = useState<UploadAnalysisResponse[]>([]);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [studentTab, setStudentTab] = useState<"workspace" | "progress">(
    "workspace"
  );

  useEffect(() => {
    let active = true;
    fetchWorkspaceFiles(workspace)
      .then((files) => {
        if (active) {
          setRecentFiles(files);
          if (files.length > 0) {
            setActiveFile((prev) => prev || files[0]);
          }
        }
      })
      .catch(() => {
        // Backend may not be running during static render
      });
    return () => {
      active = false;
    };
  }, [workspace]);

  const handleUploadComplete = (result: UploadAnalysisResponse) => {
    setActiveFile(result);
    setRecentFiles((prev) => [
      result,
      ...prev.filter((item) => item.file_id !== result.file_id),
    ]);
  };

  return (
    <div className="flex min-h-screen flex-col bg-[#0B0D12] lg:flex-row">
      <Sidebar />

      <main className="flex-1 overflow-x-hidden px-4 py-6 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-7xl space-y-5">
          {/* Header */}
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-[#111827] px-3 py-1 text-[11px] font-semibold uppercase tracking-wider text-[#F59E0B]">
                <span
                  className={`h-2 w-2 rounded-full ${
                    config.accent === "crimson"
                      ? "bg-[#E11D48]"
                      : "bg-[#F59E0B]"
                  }`}
                />
                {config.badge}
              </div>
              <h1 className="mt-2 text-2xl font-bold tracking-tight text-white sm:text-3xl">
                {config.name} Workspace
              </h1>
              <p className="mt-1 text-sm text-gray-400">{config.tagline}</p>
            </div>

            {showStudentProgress && (
              <div className="inline-flex rounded-xl border border-white/10 bg-[#111827] p-1">
                <button
                  type="button"
                  onClick={() => setStudentTab("workspace")}
                  className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                    studentTab === "workspace"
                      ? "bg-[#E11D48] text-white"
                      : "text-gray-400 hover:text-white"
                  }`}
                >
                  <Layers className="h-3.5 w-3.5" />
                  AI & File Studio
                </button>
                <button
                  type="button"
                  onClick={() => setStudentTab("progress")}
                  className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                    studentTab === "progress"
                      ? "bg-[#E11D48] text-white"
                      : "text-gray-400 hover:text-white"
                  }`}
                >
                  <Award className="h-3.5 w-3.5" />
                  Progress Tracker (SQLite)
                </button>
              </div>
            )}
          </div>

          {/* Export Bar */}
          <ExportBar
            workspace={workspace}
            workspaceName={config.name}
            activeFile={activeFile}
            chatMessages={chatMessages}
          />

          {/* Main Content */}
          {showStudentProgress && studentTab === "progress" ? (
            <StudentProgressPanel />
          ) : (
            <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
              <div className="space-y-5 xl:col-span-7">
                <FileUploadDropzone
                  workspace={workspace}
                  activeFile={activeFile}
                  recentFiles={recentFiles}
                  onUploadComplete={handleUploadComplete}
                  onSelectRecent={(f) => setActiveFile(f)}
                />
                <AnalyticsPanel analysis={activeFile} />
              </div>

              <div className="xl:col-span-5">
                <div className="xl:sticky xl:top-6">
                  <ChatPanel
                    workspace={workspace}
                    workspaceName={config.name}
                    starterPrompts={config.starterPrompts}
                    activeFile={activeFile}
                    messages={chatMessages}
                    onMessagesChange={setChatMessages}
                  />
                </div>
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
