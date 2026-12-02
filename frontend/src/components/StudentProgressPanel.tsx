"use client";

import React, { useEffect, useState } from "react";
import {
  Award,
  BookOpen,
  Loader2,
  Plus,
  Sparkles,
  Trash2,
} from "lucide-react";
import {
  deleteStudentProgress,
  fetchStudentProgress,
  upsertStudentProgress,
  type MasteryLevel,
  type StudentProgressResponse,
} from "@/lib/api";

const LEVELS: MasteryLevel[] = ["Beginner", "Intermediate", "Advanced"];

const SAMPLE_TOPICS: {
  topic: string;
  category: string;
  mastery_level: MasteryLevel;
  confidence_score: number;
  notes: string;
}[] = [
  {
    topic: "Linear Algebra & Eigenvalues",
    category: "Mathematics",
    mastery_level: "Beginner",
    confidence_score: 40,
    notes: "Reviewing SVD decompositions and orthogonality.",
  },
  {
    topic: "FastAPI & Async Python",
    category: "Backend Engineering",
    mastery_level: "Intermediate",
    confidence_score: 74,
    notes: "Built REST routers, Pydantic validation, and SQLite persistence.",
  },
  {
    topic: "SQL Window Functions",
    category: "Data Systems",
    mastery_level: "Advanced",
    confidence_score: 92,
    notes: "Fluent with PARTITION BY, RANK, LAG/LEAD, and rolling windows.",
  },
];

function levelStyle(level: MasteryLevel): string {
  if (level === "Advanced") {
    return "border-emerald-500/40 bg-emerald-500/15 text-emerald-300";
  }
  if (level === "Intermediate") {
    return "border-[#F59E0B]/40 bg-[#F59E0B]/15 text-[#F59E0B]";
  }
  return "border-[#E11D48]/40 bg-[#E11D48]/15 text-rose-300";
}

export default function StudentProgressPanel() {
  const [data, setData] = useState<StudentProgressResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<"All" | MasteryLevel>("All");

  // Form state
  const [topic, setTopic] = useState("");
  const [category, setCategory] = useState("Computer Science");
  const [masteryLevel, setMasteryLevel] = useState<MasteryLevel>("Beginner");
  const [confidenceScore, setConfidenceScore] = useState(50);
  const [notes, setNotes] = useState("");

  const loadProgress = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchStudentProgress();
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load student progress.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadProgress();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!topic.trim()) return;
    setSaving(true);
    setError(null);
    try {
      const res = await upsertStudentProgress({
        topic: topic.trim(),
        category: category.trim() || "General",
        mastery_level: masteryLevel,
        confidence_score: confidenceScore,
        notes: notes.trim(),
      });
      setData(res);
      setTopic("");
      setNotes("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save topic.");
    } finally {
      setSaving(false);
    }
  };

  const handleQuickLevel = async (
    item: StudentProgressResponse["items"][number],
    nextLevel: MasteryLevel
  ) => {
    setSaving(true);
    setError(null);
    const defaultScore =
      nextLevel === "Beginner" ? 35 : nextLevel === "Intermediate" ? 70 : 92;
    try {
      const res = await upsertStudentProgress({
        topic: item.topic,
        category: item.category,
        mastery_level: nextLevel,
        confidence_score: Math.max(item.confidence_score, defaultScore),
        notes: item.notes,
      });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    setSaving(true);
    setError(null);
    try {
      const res = await deleteStudentProgress(id);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed.");
    } finally {
      setSaving(false);
    }
  };

  const handleSeedSamples = async () => {
    setSaving(true);
    setError(null);
    try {
      let latest: StudentProgressResponse | null = null;
      for (const sample of SAMPLE_TOPICS) {
        latest = await upsertStudentProgress(sample);
      }
      if (latest) setData(latest);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load starter topics.");
    } finally {
      setSaving(false);
    }
  };

  const items = data?.items || [];
  const filteredItems =
    filter === "All" ? items : items.filter((i) => i.mastery_level === filter);
  const summary = data?.summary || {
    total_topics: 0,
    counts: { Beginner: 0, Intermediate: 0, Advanced: 0 },
    average_confidence: 0,
  };

  return (
    <div className="space-y-5">
      {/* Top Mastery KPI Row */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="rounded-xl border border-white/10 bg-[#111827] p-4">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-400">
            Tracked Topics
          </div>
          <div className="mt-1 text-2xl font-bold text-white">
            {summary.total_topics}
          </div>
          <div className="mt-0.5 text-xs text-gray-500">Persisted in SQLite</div>
        </div>
        <div className="rounded-xl border border-[#E11D48]/30 bg-[#111827] p-4">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-rose-300">
            Beginner
          </div>
          <div className="mt-1 text-2xl font-bold text-white">
            {summary.counts.Beginner}
          </div>
          <div className="mt-0.5 text-xs text-gray-500">Foundations stage</div>
        </div>
        <div className="rounded-xl border border-[#F59E0B]/30 bg-[#111827] p-4">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#F59E0B]">
            Intermediate
          </div>
          <div className="mt-1 text-2xl font-bold text-white">
            {summary.counts.Intermediate}
          </div>
          <div className="mt-0.5 text-xs text-gray-500">Applied practice</div>
        </div>
        <div className="rounded-xl border border-emerald-500/30 bg-[#111827] p-4">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
            Advanced
          </div>
          <div className="mt-1 text-2xl font-bold text-white">
            {summary.counts.Advanced}
          </div>
          <div className="mt-0.5 text-xs text-gray-500">
            Avg confidence: {summary.average_confidence}%
          </div>
        </div>
      </div>

      {/* Add / Update Topic Form */}
      <form
        onSubmit={handleSubmit}
        className="rounded-2xl border border-white/10 bg-[#111827] p-5"
      >
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Award className="h-4 w-4 text-[#E11D48]" />
            <h3 className="text-sm font-semibold text-white">
              Add or Update Topic Mastery
            </h3>
          </div>
          {items.length === 0 && !loading && (
            <button
              type="button"
              disabled={saving}
              onClick={() => void handleSeedSamples()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#F59E0B]/40 bg-[#F59E0B]/10 px-3 py-1 text-xs font-medium text-[#F59E0B] transition hover:bg-[#F59E0B]/20"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Load Starter Curriculum
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
          <input
            type="text"
            required
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Topic name (e.g., Dynamic Programming)"
            className="rounded-xl border border-white/10 bg-[#0B0D12] px-3.5 py-2.5 text-sm text-white placeholder-gray-500 focus:border-[#E11D48] focus:outline-none"
          />
          <input
            type="text"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            placeholder="Category (e.g., Algorithms)"
            className="rounded-xl border border-white/10 bg-[#0B0D12] px-3.5 py-2.5 text-sm text-white placeholder-gray-500 focus:border-[#E11D48] focus:outline-none"
          />
          <select
            value={masteryLevel}
            onChange={(e) => setMasteryLevel(e.target.value as MasteryLevel)}
            className="rounded-xl border border-white/10 bg-[#0B0D12] px-3.5 py-2.5 text-sm text-white focus:border-[#E11D48] focus:outline-none"
          >
            {LEVELS.map((lvl) => (
              <option key={lvl} value={lvl}>
                {lvl}
              </option>
            ))}
          </select>
          <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-[#0B0D12] px-3.5 py-2">
            <span className="text-xs text-gray-400">Confidence</span>
            <input
              type="range"
              min={0}
              max={100}
              value={confidenceScore}
              onChange={(e) => setConfidenceScore(Number(e.target.value))}
              className="flex-1 accent-[#E11D48]"
            />
            <span className="w-10 text-right font-mono text-xs font-semibold text-[#F59E0B]">
              {confidenceScore}%
            </span>
          </div>
        </div>

        <div className="mt-3 flex flex-col gap-3 sm:flex-row">
          <input
            type="text"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Study notes, milestones, or next recall exercise..."
            className="flex-1 rounded-xl border border-white/10 bg-[#0B0D12] px-3.5 py-2.5 text-sm text-white placeholder-gray-500 focus:border-[#E11D48] focus:outline-none"
          />
          <button
            type="submit"
            disabled={saving || !topic.trim()}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#E11D48] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-rose-500 disabled:opacity-40"
          >
            {saving ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Plus className="h-4 w-4" />
            )}
            Save Topic
          </button>
        </div>

        {error && <div className="mt-3 text-xs text-[#E11D48]">{error}</div>}
      </form>

      {/* Topic List with Filter Pills */}
      <div className="rounded-2xl border border-white/10 bg-[#111827] p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-[#F59E0B]" />
            <h3 className="text-sm font-semibold text-white">
              Mastery Matrix
            </h3>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {(["All", ...LEVELS] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => setFilter(tab)}
                className={`rounded-lg px-3 py-1 text-xs font-medium transition ${
                  filter === tab
                    ? "bg-[#E11D48] text-white"
                    : "bg-[#0B0D12] text-gray-400 hover:text-white"
                }`}
              >
                {tab}
              </button>
            ))}
          </div>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-10 text-xs text-gray-400">
            <Loader2 className="mr-2 h-4 w-4 animate-spin text-[#E11D48]" />
            Loading SQLite progress...
          </div>
        ) : filteredItems.length === 0 ? (
          <div className="rounded-xl border border-dashed border-white/10 bg-[#0B0D12]/60 py-10 text-center text-xs text-gray-500">
            No topics in this filter yet. Add a topic above or click &ldquo;Load Starter Curriculum&rdquo;.
          </div>
        ) : (
          <div className="space-y-3">
            {filteredItems.map((item) => (
              <div
                key={item.id}
                className="rounded-xl border border-white/10 bg-[#0B0D12] p-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h4 className="text-sm font-semibold text-white">
                        {item.topic}
                      </h4>
                      <span className="rounded bg-white/5 px-2 py-0.5 text-[11px] text-gray-400">
                        {item.category}
                      </span>
                      <span
                        className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${levelStyle(
                          item.mastery_level
                        )}`}
                      >
                        {item.mastery_level}
                      </span>
                    </div>
                    {item.notes && (
                      <p className="mt-1.5 text-xs text-gray-400">{item.notes}</p>
                    )}
                  </div>

                  <div className="flex items-center gap-1.5">
                    {LEVELS.map((lvl) => (
                      <button
                        key={lvl}
                        type="button"
                        disabled={saving || item.mastery_level === lvl}
                        onClick={() => void handleQuickLevel(item, lvl)}
                        className={`rounded-md border px-2 py-1 text-[11px] font-medium transition ${
                          item.mastery_level === lvl
                            ? "border-white/20 bg-white/10 text-white"
                            : "border-white/10 bg-[#111827] text-gray-400 hover:border-[#F59E0B]/60 hover:text-white"
                        }`}
                      >
                        {lvl}
                      </button>
                    ))}
                    <button
                      type="button"
                      disabled={saving}
                      onClick={() => void handleDelete(item.id)}
                      className="ml-1 rounded-md border border-white/10 bg-[#111827] p-1.5 text-gray-400 transition hover:border-[#E11D48] hover:text-[#E11D48]"
                      aria-label={`Delete ${item.topic}`}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>

                {/* Confidence Progress Bar */}
                <div className="mt-3 flex items-center gap-3">
                  <div className="h-2 flex-1 overflow-hidden rounded-full bg-white/10">
                    <div
                      className={`h-full rounded-full transition-all ${
                        item.mastery_level === "Advanced"
                          ? "bg-emerald-400"
                          : item.mastery_level === "Intermediate"
                          ? "bg-[#F59E0B]"
                          : "bg-[#E11D48]"
                      }`}
                      style={{ width: `${item.confidence_score}%` }}
                    />
                  </div>
                  <span className="font-mono text-xs text-gray-300">
                    {item.confidence_score}%
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
