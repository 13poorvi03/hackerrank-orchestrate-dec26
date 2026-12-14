"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Download, FileCheck2, PackageCheck, RefreshCw } from "lucide-react";
import { API_BASE, fetchApi } from "@/lib/api";
import { Badge, Card, SectionHeader, StatTile } from "@/components/ui/primitives";

interface SubmissionStatus {
  submission_status: string;
  marketing_requests: number;
  processed: number;
  validation: "PASS" | "FAIL";
  output_csv: "Generated" | "Missing";
  chat_transcript: "Generated" | "Missing";
  ready_for_submission: "YES" | "NO";
  logs_available: boolean;
  evaluation_available: boolean;
  generation_timestamp: string | null;
  schema: {
    valid: boolean;
    row_count: number;
    issues: string[];
  };
}

interface SubmissionPreview {
  columns: string[];
  rows: Array<Record<string, string>>;
  total_rows: number;
  schema_validation: "PASS" | "FAIL";
  schema_issues: string[];
  generation_timestamp: string | null;
}

interface ReadinessResponse {
  status: "READY FOR SUBMISSION" | "ISSUES FOUND";
  ready: boolean;
  issues: string[];
}

const agentTrace = [
  "Campaign Brief Retrieval",
  "Data Retrieval",
  "Creative Analysis",
  "Narrative Analysis",
  "Constraint Validation",
  "Decision Generation",
  "Evaluation",
  "Output Generation",
];

export default function SubmissionPage() {
  const [status, setStatus] = useState<SubmissionStatus | null>(null);
  const [preview, setPreview] = useState<SubmissionPreview | null>(null);
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refresh = async () => {
    const [nextStatus, nextPreview] = await Promise.all([
      fetchApi<SubmissionStatus>("/api/submission/status"),
      fetchApi<SubmissionPreview>("/api/submission/preview"),
    ]);
    setStatus(nextStatus);
    setPreview(nextPreview);
  };

  useEffect(() => {
    refresh().catch((reason) => setError(String(reason)));
  }, []);

  const generate = async () => {
    setBusy(true);
    setError("");
    try {
      await fetchApi("/api/submission/generate", { method: "POST" });
      await refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setBusy(false);
    }
  };

  const checkReadiness = async () => {
    setError("");
    try {
      setReadiness(await fetchApi<ReadinessResponse>("/api/submission/readiness", { method: "POST" }));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    }
  };

  if (!status || !preview) {
    return <div className="h-96 animate-pulse rounded-2xl bg-white/5" />;
  }

  return (
    <div className="space-y-8">
      <SectionHeader
        title="Submission Center"
        subtitle="Official HackerRank submission generation, validation, and transcript packaging"
        action={
          <div className="flex flex-wrap gap-2">
            <button
              onClick={generate}
              disabled={busy}
              className="inline-flex items-center gap-2 rounded-xl border border-blue-500/30 bg-blue-500/15 px-4 py-2 text-sm font-medium text-blue-100 transition hover:bg-blue-500/25 disabled:cursor-wait disabled:opacity-60"
            >
              <RefreshCw className={`h-4 w-4 ${busy ? "animate-spin" : ""}`} />
              {busy ? "Generating..." : "Generate Submission CSV"}
            </button>
            <button
              onClick={checkReadiness}
              className="inline-flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2 text-sm font-medium text-emerald-100 transition hover:bg-emerald-500/20"
            >
              <FileCheck2 className="h-4 w-4" />
              Check Submission Readiness
            </button>
          </div>
        }
      />

      {error && (
        <Card className="border-rose-500/30 bg-rose-500/10 text-sm text-rose-200">
          {error}
        </Card>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatTile label="Marketing Requests" value={status.marketing_requests} subtext="From marketing_requests.csv" icon={<PackageCheck className="h-5 w-5 text-blue-400" />} />
        <StatTile label="Processed" value={status.processed} subtext={`Out of ${status.marketing_requests} requests`} icon={<CheckCircle2 className="h-5 w-5 text-emerald-400" />} accent="from-emerald-500/30 to-teal-500/10" />
        <StatTile label="Validation" value={status.validation} subtext={status.schema.issues.length ? status.schema.issues[0] : "Schema and row checks passed"} icon={status.validation === "PASS" ? <CheckCircle2 className="h-5 w-5 text-emerald-400" /> : <AlertTriangle className="h-5 w-5 text-amber-400" />} accent={status.validation === "PASS" ? "from-emerald-500/30 to-teal-500/10" : "from-amber-500/30 to-orange-500/10"} />
        <StatTile label="Ready for Submission" value={status.ready_for_submission} subtext={`Output CSV: ${status.output_csv}`} icon={<FileCheck2 className="h-5 w-5 text-violet-400" />} accent="from-violet-500/30 to-fuchsia-500/10" />
      </div>

      {readiness && (
        <Card className={readiness.ready ? "border-emerald-500/30 bg-emerald-500/[0.08]" : "border-rose-500/30 bg-rose-500/[0.08]"}>
          <div className="flex items-start gap-3">
            {readiness.ready ? <CheckCircle2 className="mt-0.5 h-5 w-5 text-emerald-400" /> : <AlertTriangle className="mt-0.5 h-5 w-5 text-rose-400" />}
            <div>
              <h2 className="font-semibold text-white">{readiness.status}</h2>
              {readiness.issues.length > 0 ? (
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-300">
                  {readiness.issues.map((issue) => <li key={issue}>{issue}</li>)}
                </ul>
              ) : (
                <p className="mt-1 text-sm text-slate-300">Output, schema, processed cases, logs, and evaluation are available.</p>
              )}
            </div>
          </div>
        </Card>
      )}

      <div className="grid gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-semibold text-white">Output Preview</h2>
              <p className="mt-1 text-xs text-slate-400">
                {preview.total_rows} total rows · {preview.generation_timestamp || "No generation timestamp"}
              </p>
            </div>
            <Badge variant={preview.schema_validation === "PASS" ? "success" : "danger"}>
              Schema: {preview.schema_validation}
            </Badge>
          </div>
          {preview.rows.length > 0 ? (
            <div className="overflow-auto rounded-xl border border-white/10">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#0D111A] text-slate-400">
                  <tr>{preview.columns.map((column) => <th key={column} className="whitespace-nowrap px-3 py-2">{column}</th>)}</tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {preview.rows.map((row, index) => (
                    <tr key={row.case_id || index} className="hover:bg-white/[0.02]">
                      {preview.columns.map((column) => (
                        <td key={column} className="max-w-[260px] truncate px-3 py-2 font-mono text-slate-300" title={row[column]}>
                          {row[column]}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="rounded-xl border border-dashed border-white/10 p-6 text-center text-sm text-slate-500">output.csv has not been generated.</p>
          )}
        </Card>

        <Card>
          <h2 className="mb-4 text-base font-semibold text-white">Downloads</h2>
          <div className="space-y-3">
            <a href={`${API_BASE}/api/submission/download/output.csv`} className="flex items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/5 px-3 py-2.5 text-sm text-slate-200 transition hover:bg-white/10">
              <Download className="h-4 w-4 text-blue-400" /> Download output.csv
            </a>
            <a href={`${API_BASE}/api/submission/download/log.txt`} className="flex items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/5 px-3 py-2.5 text-sm text-slate-200 transition hover:bg-white/10">
              <Download className="h-4 w-4 text-violet-400" /> Download log.txt
            </a>
            <a href={`${API_BASE}/api/submission/download/chat-transcript.zip`} className="flex items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/5 px-3 py-2.5 text-sm text-slate-200 transition hover:bg-white/10">
              <Download className="h-4 w-4 text-emerald-400" /> Download chat_transcript.zip
            </a>
          </div>
          <div className="mt-5 border-t border-white/10 pt-4 text-xs text-slate-400">
            <p>Log: {status.logs_available ? "Available" : "Missing"}</p>
            <p className="mt-1">Evaluation: {status.evaluation_available ? "Completed" : "Missing"}</p>
            <p className="mt-1">Transcript: {status.chat_transcript}</p>
          </div>
        </Card>
      </div>

      <Card>
        <h2 className="mb-4 text-base font-semibold text-white">Agent Trace</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {agentTrace.map((name, index) => (
            <div key={name} className="rounded-xl border border-blue-500/15 bg-blue-500/[0.05] p-3">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-blue-300">Step {index + 1}</span>
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              </div>
              <p className="mt-2 text-xs font-medium text-slate-200">{name}</p>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
