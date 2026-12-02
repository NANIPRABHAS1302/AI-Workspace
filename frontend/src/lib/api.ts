/**
 * Typed FastAPI backend client.
 * Browser NEVER calls Gemini directly; every request routes through FastAPI (/api/...).
 */

export type WorkspaceId = "student" | "jobs" | "business" | "personal";

export type ExportFormat = "csv" | "xlsx" | "json" | "md" | "docx" | "pdf" | "pptx";

export type MasteryLevel = "Beginner" | "Intermediate" | "Advanced";

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  database: string;
  model: string;
  gemini_configured: boolean;
  max_upload_size_mb: number;
  supported_upload_formats: string[];
  supported_export_formats: string[];
  timestamp: string;
}

export interface KpiCard {
  label: string;
  value: string;
  subtitle?: string;
  accent?: "crimson" | "amber";
}

export interface ChartPoint {
  name: string;
  value: number;
}

export interface ChartSeries {
  id: string;
  type: "bar" | "area" | "line";
  title: string;
  x_key: string;
  y_key: string;
  unit?: string;
  data: ChartPoint[];
}

export interface UploadAnalysisResponse {
  file_id: string;
  workspace: WorkspaceId;
  filename: string;
  extension: string;
  file_type: "tabular" | "document";
  size_bytes: number;
  profile: Record<string, unknown>;
  kpi_cards: KpiCard[];
  chart_series: ChartSeries[];
  sample_rows: Record<string, unknown>[];
  ai_summary: string;
  ai_status: "live" | "fallback";
  created_at: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  timestamp?: string;
  ai_status?: "live" | "fallback";
  model?: string;
}

export interface ChatResponse {
  session_id: string;
  workspace: WorkspaceId;
  file_id: string | null;
  file_name: string | null;
  reply: string;
  ai_status: "live" | "fallback";
  model: string;
  timestamp: string;
}

export interface StudentProgressItem {
  id: string;
  topic: string;
  category: string;
  mastery_level: MasteryLevel;
  confidence_score: number;
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface StudentProgressResponse {
  items: StudentProgressItem[];
  summary: {
    total_topics: number;
    counts: Record<MasteryLevel, number>;
    average_confidence: number;
  };
}

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, "") ||
  "http://localhost:8000";

async function parseError(res: Response): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string") return data.detail;
    if (Array.isArray(data?.detail) && data.detail[0]?.msg) {
      return data.detail[0].msg;
    }
  } catch {
    // ignore json parse error
  }
  return `Request failed (${res.status} ${res.statusText})`;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE_URL}/api/health`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function uploadWorkspaceFile(
  file: File,
  workspace: WorkspaceId
): Promise<UploadAnalysisResponse> {
  const form = new FormData();
  form.append("file", file);
  form.append("workspace", workspace);

  const res = await fetch(`${API_BASE_URL}/api/upload`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function fetchWorkspaceFiles(
  workspace: WorkspaceId
): Promise<UploadAnalysisResponse[]> {
  const res = await fetch(
    `${API_BASE_URL}/api/files?workspace=${encodeURIComponent(workspace)}&limit=10`,
    { cache: "no-store" }
  );
  if (!res.ok) throw new Error(await parseError(res));
  const data = await res.json();
  return data.files || [];
}

export async function sendWorkspaceChat(params: {
  workspace: WorkspaceId;
  message: string;
  file_id?: string | null;
  session_id?: string | null;
  history?: { role: "user" | "assistant"; content: string }[];
}): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function downloadWorkspaceExport(params: {
  format: ExportFormat;
  title: string;
  workspace: WorkspaceId;
  file_id?: string | null;
  summary?: string;
  kpi_cards?: KpiCard[];
  profile?: Record<string, unknown>;
  rows?: Record<string, unknown>[];
  chat_messages?: { role: string; content: string }[];
}): Promise<string> {
  const res = await fetch(`${API_BASE_URL}/api/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!res.ok) throw new Error(await parseError(res));

  const blob = await res.blob();
  const headerName = res.headers.get("X-Export-Filename");
  const filename = headerName || `${params.workspace}_report.${params.format}`;

  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
  return filename;
}

export async function fetchStudentProgress(): Promise<StudentProgressResponse> {
  const res = await fetch(`${API_BASE_URL}/api/student/progress`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function upsertStudentProgress(payload: {
  topic: string;
  category: string;
  mastery_level: MasteryLevel;
  confidence_score: number;
  notes: string;
}): Promise<StudentProgressResponse> {
  const res = await fetch(`${API_BASE_URL}/api/student/progress`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function deleteStudentProgress(
  topicId: string
): Promise<StudentProgressResponse> {
  const res = await fetch(
    `${API_BASE_URL}/api/student/progress/${encodeURIComponent(topicId)}`,
    { method: "DELETE" }
  );
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}
