"use client";

import React, { useRef, useState } from "react";
import {
  Bot,
  Loader2,
  Paperclip,
  Send,
  Sparkles,
  Trash2,
  User as UserIcon,
} from "lucide-react";
import {
  sendWorkspaceChat,
  type ChatMessage,
  type UploadAnalysisResponse,
  type WorkspaceId,
} from "@/lib/api";

interface ChatPanelProps {
  workspace: WorkspaceId;
  workspaceName: string;
  starterPrompts: string[];
  activeFile: UploadAnalysisResponse | null;
  messages: ChatMessage[];
  onMessagesChange: React.Dispatch<React.SetStateAction<ChatMessage[]>>;
}

export default function ChatPanel({
  workspace,
  workspaceName,
  starterPrompts,
  activeFile,
  messages,
  onMessagesChange,
}: ChatPanelProps) {
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  const sendMessage = async (textToSend?: string) => {
    const trimmed = (textToSend ?? input).trim();
    if (!trimmed || sending) return;

    setError(null);
    if (!textToSend) setInput("");

    const userMsg: ChatMessage = {
      role: "user",
      content: trimmed,
      timestamp: new Date().toISOString(),
    };
    const nextHistory = [...messages, userMsg];
    onMessagesChange(nextHistory);
    setSending(true);

    try {
      const res = await sendWorkspaceChat({
        workspace,
        message: trimmed,
        file_id: activeFile?.file_id || null,
        session_id: sessionId,
        history: messages.slice(-8).map((m) => ({
          role: m.role,
          content: m.content,
        })),
      });
      setSessionId(res.session_id);
      onMessagesChange((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.reply,
          timestamp: res.timestamp,
          ai_status: res.ai_status,
          model: res.model,
        },
      ]);
      setTimeout(() => endRef.current?.scrollIntoView({ behavior: "smooth" }), 50);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reach backend.");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex h-[680px] flex-col rounded-2xl border border-white/10 bg-[#111827]">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-white/10 px-4 py-3.5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#E11D48]/15 text-[#E11D48]">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-white">
              {workspaceName} AI Copilot
            </h2>
            <p className="text-[11px] text-gray-400">
              Routed via FastAPI • Zero browser API keys
            </p>
          </div>
        </div>

        {messages.length > 0 && (
          <button
            type="button"
            onClick={() => {
              onMessagesChange([]);
              setSessionId(null);
              setError(null);
            }}
            className="inline-flex items-center gap-1 rounded-lg border border-white/10 bg-[#0B0D12] px-2.5 py-1 text-xs text-gray-400 transition hover:border-[#E11D48]/60 hover:text-white"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Clear
          </button>
        )}
      </div>

      {/* Attached File Context Pill */}
      <div className="border-b border-white/10 bg-[#0B0D12]/60 px-4 py-2 text-xs">
        {activeFile ? (
          <div className="flex items-center gap-2 text-gray-300">
            <Paperclip className="h-3.5 w-3.5 text-[#F59E0B]" />
            <span className="text-gray-400">Grounded context:</span>
            <span className="truncate font-mono text-white">
              {activeFile.filename}
            </span>
          </div>
        ) : (
          <div className="flex items-center gap-2 text-gray-500">
            <Paperclip className="h-3.5 w-3.5" />
            <span>No file attached — upload a file to ground chat in deterministic stats.</span>
          </div>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col justify-center">
            <p className="mb-3 text-center text-xs font-medium uppercase tracking-wider text-gray-500">
              Starter Prompts
            </p>
            <div className="space-y-2">
              {starterPrompts.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => void sendMessage(prompt)}
                  className="block w-full rounded-xl border border-white/10 bg-[#0B0D12] px-3.5 py-2.5 text-left text-xs text-gray-300 transition hover:border-[#F59E0B]/60 hover:text-white"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg, idx) => {
            const isUser = msg.role === "user";
            return (
              <div
                key={idx}
                className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}
              >
                {!isUser && (
                  <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[#E11D48]/20 text-[#E11D48]">
                    <Bot className="h-4 w-4" />
                  </div>
                )}

                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                    isUser
                      ? "bg-[#E11D48] text-white"
                      : "border border-white/10 bg-[#0B0D12] text-gray-200"
                  }`}
                >
                  <div className="whitespace-pre-wrap">{msg.content}</div>
                  {!isUser && msg.model && (
                    <div className="mt-2 flex items-center gap-2 border-t border-white/5 pt-1.5 font-mono text-[10px] text-gray-500">
                      <span>{msg.model}</span>
                      <span>•</span>
                      <span
                        className={
                          msg.ai_status === "live"
                            ? "text-emerald-400"
                            : "text-[#F59E0B]"
                        }
                      >
                        {msg.ai_status === "live" ? "live" : "deterministic"}
                      </span>
                    </div>
                  )}
                </div>

                {isUser && (
                  <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[#F59E0B]/20 text-[#F59E0B]">
                    <UserIcon className="h-4 w-4" />
                  </div>
                )}
              </div>
            );
          })
        )}

        {sending && (
          <div className="flex items-center gap-2.5 text-xs text-gray-400">
            <Loader2 className="h-4 w-4 animate-spin text-[#E11D48]" />
            <span>Synthesizing workspace response...</span>
          </div>
        )}
        <div ref={endRef} />
      </div>

      {error && (
        <div className="mx-4 mb-2 rounded-lg border border-[#E11D48]/40 bg-[#E11D48]/10 px-3 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}

      {/* Composer */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void sendMessage();
        }}
        className="border-t border-white/10 p-3"
      >
        <div className="flex items-center gap-2 rounded-xl border border-white/10 bg-[#0B0D12] px-3 py-2 focus-within:border-[#E11D48]">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={`Ask the ${workspaceName} assistant...`}
            className="flex-1 bg-transparent text-sm text-white placeholder-gray-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-[#E11D48] text-white transition hover:bg-rose-500 disabled:opacity-40"
            aria-label="Send message"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </form>
    </div>
  );
}
