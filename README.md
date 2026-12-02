<!-- CUSTOM SVG HEADER BANNER -->
<div align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:0B0D12,55:111827,100:E11D48&height=220&section=header&text=AI-Workspace&fontSize=54&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=Multi-Workspace%20AI%20%26%20Deterministic%20Analytics%20Platform%20(v0.1)&descAlignY=60&descSize=17" width="100%" alt="AI-Workspace Banner" />
</div>

<!-- STATUS & TECH BADGES -->
<div align="center">

  ![Built With](https://img.shields.io/badge/Built%20With-Antigravity%20%2B%20Gemini%203.5%20Flash%20Lite-E11D48?style=for-the-badge&logo=googlegemini&logoColor=white)
  ![Frontend](https://img.shields.io/badge/Frontend-Next.js%2015%20%7C%20TypeScript%20%7C%20Tailwind-0B0D12?style=for-the-badge&logo=nextdotjs&logoColor=white)
  ![Backend](https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.12%20%7C%20Pandas-111827?style=for-the-badge&logo=fastapi&logoColor=F59E0B)
  ![Tests](https://img.shields.io/badge/Pytest-21%2F21%20Passing-10B981?style=for-the-badge&logo=pytest&logoColor=white)
  ![Version](https://img.shields.io/badge/Version-v0.1.0-F59E0B?style=for-the-badge)

</div>

---

## 1. Project Vision & What We Are Building

### Problem Statement
General-purpose AI chat interfaces frequently hallucinate spreadsheet arithmetic, mix unrelated domains into one cluttered thread, and make it hard to turn analysis into clean deliverables. Users need dedicated workspaces that compute exact numbers deterministically first and keep API keys strictly server-side.

### Core Solution & Objectives
**AI-Workspace** is a full-stack, multi-workspace AI web application built with **Next.js 15 (App Router)** and **FastAPI (Python 3.12)** engineered to:
1. **Guarantee Deterministic Math First:** Parse `.csv`, `.xlsx`, `.json`, `.pdf`, and `.docx` files (up to 10 MB) and compute exact Pandas KPIs, distributions, null profiles, and chart series **before** Gemini (`gemini-3.5-flash-lite`) narrates insights.
2. **Isolate 4 Focused Workspaces:** Provide tailored experiences for **Student** (`/student`), **Career & Jobs** (`/jobs`), **Business & Ideas** (`/business`), and **Personal & Other** (`/personal`), including a SQLite-backed Student Topic Mastery Dashboard (`Beginner` / `Intermediate` / `Advanced`).
3. **Export Clean Artifacts in 7 Formats:** Stream structured workspace reports, KPIs, data samples, and chat transcripts directly to `.csv`, `.xlsx`, `.json`, `.md`, `.docx`, `.pdf`, and dark-themed `.pptx`.

---

## 2. System & Live Architecture

### High-Level System Architecture
```mermaid
flowchart TB
    subgraph Client_Layer ["Frontend Layer (Next.js 15 + Tailwind + Recharts)"]
        Landing["Landing Page (/) - 4 Workspace Cards"]
        Workspaces["Workspace Routes (/student, /jobs, /business, /personal)"]
        UIModules["Sidebar + Dropzone + Recharts + Chat + Export Bar + Student Tracker"]
    end

    subgraph API_Layer ["Backend API Gateway (FastAPI + CORS localhost:3000)"]
        Health["GET /api/health"]
        Upload["POST /api/upload & GET /api/files"]
        Chat["POST /api/chat"]
        Export["POST /api/export"]
        Student["GET/POST/DELETE /api/student/progress"]
    end

    subgraph Engine_Layer ["Three Shared Python 3.12 Engines"]
        Ingest["engines/ingest.py (CSV, XLSX, JSON, PDF, DOCX - 10MB Cap)"]
        Analyze["engines/analyze.py (Deterministic Pandas Stats + KPIs + Charts)"]
        Exporter["engines/export.py (CSV, XLSX, JSON, MD, DOCX, PDF, PPTX)"]
    end

    subgraph AI_And_Storage ["AI & Persistence Layer"]
        Gemini["services/llm.py (google-genai: gemini-3.5-flash-lite + Fallback)"]
        SQLite[("SQLite Store (storage/workspace.db)")]
        Vault[("Local File Vault (storage/uploads & storage/exports)")]
    end

    Landing --> Workspaces
    Workspaces --> UIModules
    UIModules --> Health
    UIModules --> Upload
    UIModules --> Chat
    UIModules --> Export
    UIModules --> Student

    Upload --> Ingest
    Ingest --> Analyze
    Analyze --> Gemini
    Upload --> SQLite
    Upload --> Vault

    Chat --> SQLite
    Chat --> Gemini
    Export --> SQLite
    Export --> Exporter
    Student --> SQLite
```

### Live Architecture & Local Topology
* **Frontend App (Obsidian Dark Mode):** `http://localhost:3000` (`#0B0D12` canvas, `#111827` cards, `#E11D48` crimson & `#F59E0B` amber accents)
* **Backend API & Swagger Docs:** `http://localhost:8000` | `http://localhost:8000/docs`
* **Security Boundary:** Browser **never** calls Gemini directly; every request routes through `http://localhost:8000/api/...`.
* **Graceful Offline Fallback:** When `GEMINI_API_KEY` is unset, `services/llm.py` automatically serves zero-hallucination deterministic summaries grounded in the computed Pandas profile.

---

## 3. End-to-End Execution Workflow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Next.js 15 Frontend
    participant API as FastAPI Backend
    participant Engines as Ingest & Pandas Analyze Engines
    participant Gemini as Gemini 3.5 Flash Lite
    participant DB as SQLite (workspace.db)

    User->>UI: Drops CSV/XLSX/JSON/PDF/DOCX file (<= 10 MB)
    UI->>API: POST /api/upload (multipart/form-data + workspace)
    API->>Engines: Validate format & size -> Parse -> Compute Pandas stats
    Engines-->>API: Exact KPIs, column stats, nulls, Recharts series, sample rows
    API->>Gemini: Narrate verified deterministic JSON (no new arithmetic)
    Gemini-->>API: Grounded executive narrative (or deterministic fallback)
    API->>DB: Persist file profile, KPIs, charts, summary & file path
    API-->>UI: 200 OK (KPI cards, Recharts data, narrative, file_id)
    User->>UI: Sends follow-up question or clicks Export (CSV..PPTX)
    UI->>API: POST /api/chat or POST /api/export (with file_id)
    API->>DB: Load deterministic file context
    API-->>UI: Contextual reply or downloadable binary stream
```

---

## 4. Repository Structure & Build Phases

```text
AI-Workspace/
├── AGENTS.md                        # Antigravity autonomous architecture & guardrail spec
├── README.md                        # System architecture, workflow & quick start
├── .gitignore
├── backend/                         # FastAPI + Python 3.12 (.venv)
│   ├── main.py                      # FastAPI app entrypoint & CORS setup
│   ├── config.py                    # Env settings (GEMINI_MODEL, paths, 10 MB cap)
│   ├── pyproject.toml               # PEP 621 project & pytest config
│   ├── requirements.txt             # Pinned venv dependencies
│   ├── .env.example                 # Environment template
│   ├── api/                         # health.py, upload.py, chat.py, export.py, student.py
│   ├── engines/                     # ingest.py, analyze.py, export.py
│   ├── services/                    # llm.py (google-genai + deterministic fallback)
│   ├── db/                          # store.py (SQLite persistence)
│   └── tests/                       # 21 pytest unit & FastAPI integration tests
├── frontend/                        # Next.js 15 (App Router, TypeScript, Tailwind, Recharts)
│   ├── .env.example                 # NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
│   └── src/
│       ├── app/                     # /, /student, /jobs, /business, /personal
│       ├── components/              # Sidebar, WorkspaceShell, Dropzone, Analytics, Chat, ExportBar, StudentProgress
│       └── lib/                     # api.ts, workspaces.ts
└── storage/                         # Local runtime vault (uploads/, exports/, workspace.db)
```

### Build Milestones
- **Phase 1 — Foundation & Engines:** Python 3.12 `.venv`, `pyproject.toml`, SQLite store, and the 3 shared engines (`ingest.py`, `analyze.py`, `export.py`).
- **Phase 2 — FastAPI Gateway & Tests:** All REST endpoints (`/api/health`, `/api/upload`, `/api/files`, `/api/chat`, `/api/export`, `/api/student/progress`) + 21 automated `pytest` checks.
- **Phase 3 — Next.js 15 Obsidian UI:** 4-workspace landing page, persistent sidebar, drag-and-drop uploader, auto-charts (Recharts), context-aware chat, 7-format export bar, and Student Progress dashboard.
- **Phase 4 — Verification & Release:** `pytest` (21/21 passed) and `npm run build` (zero TypeScript/lint errors across all 5 routes).

---

## 5. System & Functional Requirements

### Environment & Runtime Prerequisites

| Component | Required Version | Purpose |
| :--- | :--- | :--- |
| **Python** | `3.12+` | FastAPI backend, Pandas deterministic analytics & document engines |
| **Node.js / npm** | `v20+` (`v24` verified) | Next.js 15 App Router frontend & TypeScript build |
| **Database** | SQLite 3 (built-in) | Metadata, chat history & Student Topic Mastery persistence |
| **AI Model** | `gemini-3.5-flash-lite` | Backend-only narration & workspace chat via `google-genai` |

### Functional Requirements Checklist (v0.1)
- [x] **[REQ-01] Project Scaffolding & Config:** `backend/` (`.venv`, `pyproject.toml`, `.env.example`, `requirements.txt`) and `frontend/` (Next.js 15, TypeScript strict mode, Tailwind dark tokens).
- [x] **[REQ-02] File Ingestion Engine:** Validates and parses `.csv`, `.xlsx`, `.json`, `.pdf`, and `.docx` with strict 10 MB max size enforcement (`backend/engines/ingest.py`).
- [x] **[REQ-03] Deterministic Analytics & Narration:** Computes Pandas row/col counts, numeric sums/means/medians/mins/maxes, null profiles, top categories, and Recharts series before Gemini narrates (`backend/engines/analyze.py`).
- [x] **[REQ-04] Multi-Format Export Engine:** Streams `.csv`, `.xlsx`, `.json`, `.md`, `.docx`, `.pdf`, and `.pptx` via `POST /api/export` (`backend/engines/export.py`).
- [x] **[REQ-05] Multi-Workspace UI & Student Tracker:** High-contrast dark-mode landing page (`/`), 4 workspace routes (`/student`, `/jobs`, `/business`, `/personal`), and SQLite-backed Student Progress tracker (`Beginner` / `Intermediate` / `Advanced`).
- [x] **[REQ-06] Automated Verification:** `pytest -v` passes 21/21 unit & integration tests; `npm run build` succeeds cleanly with zero errors.

---

## 6. Quick Start & Local Execution (PowerShell)

```powershell
# 1. Clone repository
git clone https://github.com/NANIPRABHAS1302/AI-Workspace.git
cd AI-Workspace

# 2. Configure backend environment (optional: paste your GEMINI_API_KEY for live Gemini narration)
Copy-Item backend\.env.example backend\.env

# 3. Setup backend virtual environment (if not already created)
py -3.12 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -e ".\backend[dev]"

# 4. Install frontend dependencies
cd frontend; npm install --legacy-peer-deps; cd ..
```

### Run Both Services Locally

**Terminal 1 — FastAPI Backend (`http://localhost:8000`):**
```powershell
cd C:\Projects\AI-Workspace\backend; .\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 — Next.js Frontend (`http://localhost:3000`):**
```powershell
cd C:\Projects\AI-Workspace\frontend; npm run dev
```

### Run Verification Checks
```powershell
# Backend test suite (21 tests)
cd C:\Projects\AI-Workspace\backend; .\.venv\Scripts\python.exe -m pytest -v

# Frontend production build
cd C:\Projects\AI-Workspace\frontend; npm run build
```
