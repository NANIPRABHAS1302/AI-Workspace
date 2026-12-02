"use client";

import React, { useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  BarChart3,
  ChevronDown,
  ChevronUp,
  FileCheck2,
  Sparkles,
  Table2,
} from "lucide-react";
import type { UploadAnalysisResponse } from "@/lib/api";

interface AnalyticsPanelProps {
  analysis: UploadAnalysisResponse | null;
}

export default function AnalyticsPanel({ analysis }: AnalyticsPanelProps) {
  const [showTable, setShowTable] = useState(false);

  if (!analysis) {
    return (
      <div className="rounded-2xl border border-dashed border-white/10 bg-[#111827]/60 p-8 text-center">
        <BarChart3 className="mx-auto h-9 w-9 text-gray-600" />
        <h3 className="mt-3 text-sm font-semibold text-gray-200">
          No File Profiled Yet
        </h3>
        <p className="mx-auto mt-1 max-w-md text-xs text-gray-500">
          Upload a `.csv`, `.xlsx`, `.json`, `.pdf`, or `.docx` file above to compute
          deterministic Pandas KPIs, render interactive Recharts visuals, and generate a
          grounded AI summary.
        </p>
      </div>
    );
  }

  const columns =
    analysis.sample_rows.length > 0
      ? Object.keys(analysis.sample_rows[0])
      : [];

  return (
    <div className="space-y-5">
      {/* Active File Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-white/10 bg-[#111827] px-4 py-3">
        <div className="flex items-center gap-2.5">
          <FileCheck2 className="h-4 w-4 text-emerald-400" />
          <span className="text-sm font-semibold text-white">
            {analysis.filename}
          </span>
          <span className="rounded bg-white/5 px-2 py-0.5 font-mono text-[11px] uppercase text-gray-400">
            {analysis.file_type}
          </span>
          <span className="text-xs text-gray-500">
            {(analysis.size_bytes / 1024).toFixed(1)} KB
          </span>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
            analysis.ai_status === "live"
              ? "bg-emerald-500/15 text-emerald-300"
              : "bg-[#F59E0B]/15 text-[#F59E0B]"
          }`}
        >
          <Sparkles className="h-3 w-3" />
          {analysis.ai_status === "live"
            ? "Gemini 3.5 Flash Lite"
            : "Deterministic Fallback"}
        </span>
      </div>

      {/* Deterministic KPI Cards */}
      {analysis.kpi_cards.length > 0 && (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {analysis.kpi_cards.slice(0, 4).map((card, idx) => {
            const isCrimson = (card.accent || (idx % 2 === 0 ? "crimson" : "amber")) === "crimson";
            return (
              <div
                key={`${card.label}-${idx}`}
                className="relative overflow-hidden rounded-xl border border-white/10 bg-[#111827] p-4"
              >
                <div
                  className={`absolute inset-x-0 top-0 h-0.5 ${
                    isCrimson ? "bg-[#E11D48]" : "bg-[#F59E0B]"
                  }`}
                />
                <div className="text-[11px] font-medium uppercase tracking-wider text-gray-400">
                  {card.label}
                </div>
                <div className="mt-1.5 truncate text-2xl font-bold tracking-tight text-white">
                  {card.value}
                </div>
                {card.subtitle && (
                  <div className="mt-1 truncate text-xs text-gray-400">
                    {card.subtitle}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Auto-Charts (Recharts) */}
      {analysis.chart_series.length > 0 && (
        <div
          className={`grid grid-cols-1 gap-4 ${
            analysis.chart_series.length > 1 ? "xl:grid-cols-2" : ""
          }`}
        >
          {analysis.chart_series.map((chart, index) => (
            <div
              key={chart.id}
              className="rounded-2xl border border-white/10 bg-[#111827] p-5"
            >
              <div className="mb-4 flex items-center justify-between gap-2">
                <div>
                  <h3 className="text-sm font-semibold text-white">
                    {chart.title}
                  </h3>
                  <p className="text-[11px] text-gray-500">
                    Deterministic series • {chart.data.length} data points
                  </p>
                </div>
                <span className="rounded bg-[#0B0D12] px-2 py-0.5 font-mono text-[10px] uppercase text-[#F59E0B]">
                  {chart.type}
                </span>
              </div>

              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  {chart.type === "area" ? (
                    <AreaChart
                      data={chart.data}
                      margin={{ top: 8, right: 12, left: 0, bottom: 16 }}
                    >
                      <defs>
                        <linearGradient
                          id={`grad-${chart.id}`}
                          x1="0"
                          y1="0"
                          x2="0"
                          y2="1"
                        >
                          <stop
                            offset="5%"
                            stopColor="#F59E0B"
                            stopOpacity={0.45}
                          />
                          <stop
                            offset="95%"
                            stopColor="#F59E0B"
                            stopOpacity={0.02}
                          />
                        </linearGradient>
                      </defs>
                      <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="#1F2937"
                        vertical={false}
                      />
                      <XAxis
                        dataKey="name"
                        tick={{ fill: "#9CA3AF", fontSize: 11 }}
                        tickLine={false}
                        axisLine={{ stroke: "#1F2937" }}
                        interval="preserveStartEnd"
                      />
                      <YAxis
                        tick={{ fill: "#9CA3AF", fontSize: 11 }}
                        tickLine={false}
                        axisLine={false}
                        width={54}
                      />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0B0D12",
                          borderColor: "#374151",
                          borderRadius: "10px",
                          color: "#F3F4F6",
                          fontSize: "12px",
                        }}
                      />
                      <Area
                        type="monotone"
                        dataKey="value"
                        stroke="#F59E0B"
                        strokeWidth={2}
                        fill={`url(#grad-${chart.id})`}
                      />
                    </AreaChart>
                  ) : (
                    <BarChart
                      data={chart.data}
                      margin={{ top: 8, right: 12, left: 0, bottom: 16 }}
                    >
                      <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="#1F2937"
                        vertical={false}
                      />
                      <XAxis
                        dataKey="name"
                        tick={{ fill: "#9CA3AF", fontSize: 11 }}
                        tickLine={false}
                        axisLine={{ stroke: "#1F2937" }}
                        interval={0}
                        angle={chart.data.length > 6 ? -20 : 0}
                        textAnchor={chart.data.length > 6 ? "end" : "middle"}
                        height={chart.data.length > 6 ? 48 : 28}
                      />
                      <YAxis
                        tick={{ fill: "#9CA3AF", fontSize: 11 }}
                        tickLine={false}
                        axisLine={false}
                        width={54}
                      />
                      <Tooltip
                        cursor={{ fill: "rgba(255,255,255,0.04)" }}
                        contentStyle={{
                          backgroundColor: "#0B0D12",
                          borderColor: "#374151",
                          borderRadius: "10px",
                          color: "#F3F4F6",
                          fontSize: "12px",
                        }}
                      />
                      <Bar
                        dataKey="value"
                        fill={index % 2 === 0 ? "#E11D48" : "#F59E0B"}
                        radius={[6, 6, 0, 0]}
                      />
                    </BarChart>
                  )}
                </ResponsiveContainer>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* AI Narrative Insights */}
      <div className="rounded-2xl border border-white/10 bg-[#111827] p-5">
        <div className="mb-3 flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-[#E11D48]" />
          <h3 className="text-sm font-semibold text-white">
            Grounded Executive Narrative
          </h3>
        </div>
        <div className="whitespace-pre-wrap text-sm leading-relaxed text-gray-300">
          {analysis.ai_summary}
        </div>
      </div>

      {/* Collapsible Sample Data Preview */}
      {analysis.sample_rows.length > 0 && columns.length > 0 && (
        <div className="rounded-2xl border border-white/10 bg-[#111827]">
          <button
            type="button"
            onClick={() => setShowTable((prev) => !prev)}
            className="flex w-full items-center justify-between px-5 py-3.5 text-left text-sm font-semibold text-white hover:bg-white/[0.02]"
          >
            <span className="flex items-center gap-2">
              <Table2 className="h-4 w-4 text-[#F59E0B]" />
              Sample Records ({analysis.sample_rows.length} rows preview)
            </span>
            {showTable ? (
              <ChevronUp className="h-4 w-4 text-gray-400" />
            ) : (
              <ChevronDown className="h-4 w-4 text-gray-400" />
            )}
          </button>

          {showTable && (
            <div className="overflow-x-auto border-t border-white/10">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#0B0D12] text-[11px] uppercase tracking-wider text-gray-400">
                  <tr>
                    {columns.map((col) => (
                      <th key={col} className="whitespace-nowrap px-4 py-2.5 font-semibold">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5 text-gray-300">
                  {analysis.sample_rows.map((row, idx) => (
                    <tr key={idx} className="hover:bg-white/[0.02]">
                      {columns.map((col) => (
                        <td key={col} className="whitespace-nowrap px-4 py-2 font-mono text-[11px]">
                          {row[col] === null || row[col] === undefined
                            ? "—"
                            : String(row[col])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
