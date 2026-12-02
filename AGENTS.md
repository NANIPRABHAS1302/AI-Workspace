# AI-Workspace — Antigravity Autonomous Build Specification

## 1. Agent Persona & Execution Mode
- **Role:** Principal Full-Stack & AI Systems Architect
- **Execution Mode:** Plan-first, then execute incrementally with verifiable checkpoints (`pytest`, `npm run build`, and live UI checks).
- **Rule:** Never skip tests or leave placeholder `TODO` functions. Never allow the LLM to invent arithmetic — compute all quantitative statistics deterministically in Python/Pandas before narrating with Gemini.

## 2. Project Context & Architecture Blueprint
- **Project Name:** AI-Workspace (`v0.1.0`)
- **Core Objective:** A production-style multi-workspace AI web platform (**Student**, **Career & Jobs**, **Business & Ideas**, and **Personal & Other**) pairing deterministic Pandas/Python file profiling and 7-format artifact export with backend-only Gemini 3.5 Flash Lite narration and SQLite persistence.
- **Reference Specification:** Follow the exact System Architecture, Sequence Workflow, and Functional Requirements (`[REQ-01]` to `[REQ-06]`) defined in `README.md`.

## 3. Locked Tech Stack & Versions
- **Frontend:** Next.js 15 (App Router, TypeScript `strict: true`), React 19, Tailwind CSS 3.4, Lucide Icons, Recharts
- **Backend:** Python 3.12 (`backend/.venv`), FastAPI, Uvicorn, Pydantic v2, `google-genai` (`gemini-3.5-flash-lite`)
- **Analytics & File Engines:** `pandas==2.2.3`, `openpyxl`, `pypdf`, `python-docx`, `fpdf2`, `python-pptx`
- **Database & Local Storage:** SQLite (`storage/workspace.db`) + local file vault (`storage/uploads/`, `storage/exports/`)
- **Design System:** High-contrast dark mode (`#0B0D12` obsidian canvas, `#111827` cards, `#E11D48` crimson & `#F59E0B` amber accents)

## 4. Coding & File Structure Standards
- Follow strict modular separation:
  - `backend/api/` — FastAPI routers & request/response contracts (`health`, `upload`, `chat`, `export`, `student`)
  - `backend/engines/` — Pure domain engines (`ingest.py`, `analyze.py`, `export.py`)
  - `backend/services/` — Backend-only Gemini client & deterministic fallback (`llm.py`)
  - `backend/db/` — Thread-safe SQLite store (`store.py`)
  - `frontend/src/lib/` — Typed FastAPI client (`api.ts`) & workspace registry (`workspaces.ts`)
  - `frontend/src/components/` — Reusable UI modules (`WorkspaceShell`, `Sidebar`, `FileUploadDropzone`, `AnalyticsPanel`, `ChatPanel`, `ExportBar`, `StudentProgressPanel`)
  - `frontend/src/app/` — Landing page (`/`) and dedicated workspace routes (`/student`, `/jobs`, `/business`, `/personal`)
- **Security Invariant:** The browser NEVER calls Gemini directly and NEVER holds `GEMINI_API_KEY`. Every request routes through `http://localhost:8000/api/...` with CORS restricted to `http://localhost:3000`.
- **Upload Guardrail:** Enforce supported extensions (`.csv`, `.xlsx`, `.json`, `.pdf`, `.docx`) and a strict 10 MB maximum file size.
- Store all secrets in `backend/.env` (gitignored) and keep `backend/.env.example` and `frontend/.env.example` up to date.

## 5. Verification & Guardrail Rules
- **Backend Verification:** Run `backend\.venv\Scripts\python.exe -m pytest -v` inside `backend/` after every backend change; all unit and API integration tests must pass.
- **Frontend Verification:** Run `npm run build` inside `frontend/` after every frontend change; TypeScript compilation and static generation must pass with zero errors.
- **Safety:** Do not execute destructive commands (`rm -rf`) or rewrite `.git/` history.
