import type { WorkspaceId } from "./api";

export interface WorkspaceConfig {
  id: WorkspaceId;
  href: string;
  name: string;
  shortName: string;
  tagline: string;
  description: string;
  accent: "crimson" | "amber";
  badge: string;
  capabilities: string[];
  starterPrompts: string[];
}

export const WORKSPACES: WorkspaceConfig[] = [
  {
    id: "student",
    href: "/student",
    name: "Student",
    shortName: "Student",
    tagline: "Topic Mastery, Study Analytics & Notes Intelligence",
    description:
      "Track Beginner, Intermediate, and Advanced mastery in SQLite, profile lecture PDFs or grade sheets deterministically, and export study guides.",
    accent: "crimson",
    badge: "SQLite Mastery Tracker",
    capabilities: [
      "SQLite Topic Mastery Dashboard",
      "Lecture PDF & DOCX Extraction",
      "Active-Recall Study Mentor",
    ],
    starterPrompts: [
      "Build a 7-day study sprint based on my uploaded notes.",
      "Create 5 active-recall quiz questions from the attached file.",
      "Break down the hardest concepts here from Beginner to Advanced.",
    ],
  },
  {
    id: "jobs",
    href: "/jobs",
    name: "Career & Jobs",
    shortName: "Career & Jobs",
    tagline: "Resume Audit, Application Pipelines & Interview Prep",
    description:
      "Upload job application CSVs, resumes (PDF/DOCX), or interview trackers to inspect deterministic pipeline metrics and sharpen positioning.",
    accent: "amber",
    badge: "Pipeline & Resume AI",
    capabilities: [
      "Application Funnel Analytics",
      "Resume & JD Keyword Profiling",
      "Behavioral & System Design Prep",
    ],
    starterPrompts: [
      "Audit my uploaded resume/document for high-impact quantification gaps.",
      "Summarize my job application pipeline conversion stats.",
      "Generate 6 targeted interview questions for a senior role.",
    ],
  },
  {
    id: "business",
    href: "/business",
    name: "Business & Ideas",
    shortName: "Business & Ideas",
    tagline: "Deterministic KPIs, Financial Modeling & Board Exports",
    description:
      "Run zero-hallucination Pandas aggregations on revenue/cost spreadsheets before Gemini narrates executive strategy and exports to PPTX/PDF/XLSX.",
    accent: "crimson",
    badge: "Executive Analytics",
    capabilities: [
      "Deterministic Pandas KPIs",
      "Auto-Generated Recharts Visuals",
      "One-Click PPTX / PDF / XLSX Decks",
    ],
    starterPrompts: [
      "Highlight the top revenue drivers and anomalies from these deterministic metrics.",
      "Draft an executive memo with 3 strategic bets based on this data.",
      "Identify data quality risks or missing fields we should fix first.",
    ],
  },
  {
    id: "personal",
    href: "/personal",
    name: "Personal & Other",
    shortName: "Personal & Other",
    tagline: "Personal Finances, Life Admin & General Knowledge Hub",
    description:
      "Analyze personal expense exports, health or habit logs, and mixed documents with fast charting, clean AI summaries, and 7 export formats.",
    accent: "amber",
    badge: "All-Purpose Hub",
    capabilities: [
      "Expense & Habit Log Profiling",
      "Multi-Format Document Digests",
      "Structured Markdown & DOCX Export",
    ],
    starterPrompts: [
      "Summarize the key takeaways and action items from this uploaded file.",
      "Find my top spending or activity categories from the deterministic breakdown.",
      "Turn these notes into a clean weekly checklist.",
    ],
  },
];

export function getWorkspaceConfig(id: WorkspaceId): WorkspaceConfig {
  return WORKSPACES.find((w) => w.id === id) || WORKSPACES[0];
}
