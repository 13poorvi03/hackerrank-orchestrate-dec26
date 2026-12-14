"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ShieldCheck, CheckCircle2, AlertTriangle, Cpu } from "lucide-react";
import { fetchApi } from "@/lib/api";
import { Badge, Card, SectionHeader, StatTile } from "@/components/ui/primitives";

interface EvaluationResponse {
  total: number;
  passed: number;
  failed: number;
  pass_rate_pct: number;
  avg_confidence: number;
  usage_report_markdown: string;
  verdicts: Array<{
    case_id: string;
    campaign_id: string;
    verdict: string;
    confidence: number;
    evidence_ok: boolean;
    reasoning_ok: boolean;
    decision_ok: boolean;
    allocated_usd: number;
    unallocated_usd: number;
    reason: string;
  }>;
}

export default function EvaluationPage() {
  const [data, setData] = useState<EvaluationResponse | null>(null);
  const [search, setSearch] = useState("");

  useEffect(() => {
    fetchApi<EvaluationResponse>("/api/evaluation").then(setData);
  }, []);

  if (!data) {
    return <div className="h-96 animate-pulse rounded-2xl bg-white/5" />;
  }

  const filtered = data.verdicts.filter((v) => {
    if (!search) return true;
    const s = search.toLowerCase();
    return v.case_id.toLowerCase().includes(s) || v.campaign_id.toLowerCase().includes(s);
  });

  return (
    <div className="space-y-8">
      <SectionHeader
        title="Evaluation & Verification Audit"
        subtitle="Automated validation of evidence retrieval, as_of cutoff compliance, metric calculations, and ad/scope limits across all 500 cases"
        action={
          <input
            type="text"
            placeholder="Filter case_id or campaign_id..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="rounded-xl border border-white/10 bg-white/5 px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
          />
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatTile
          label="Total Evaluated"
          value={data.total}
          subtext="100% coverage of marketing_requests.csv"
          icon={<ShieldCheck className="h-5 w-5 text-blue-400" />}
        />
        <StatTile
          label="Pass Rate"
          value={`${data.pass_rate_pct}%`}
          subtext={`${data.passed} PASS · ${data.failed} FAIL`}
          icon={<CheckCircle2 className="h-5 w-5 text-emerald-400" />}
          accent="from-emerald-500/30 to-teal-500/10"
        />
        <StatTile
          label="Avg Confidence"
          value={`${data.avg_confidence}/100`}
          subtext="Weighted by settled report coverage"
          icon={<Cpu className="h-5 w-5 text-violet-400" />}
          accent="from-violet-500/30 to-fuchsia-500/10"
        />
        <StatTile
          label="Limit Violations"
          value={data.failed}
          subtext="Zero budget or secondary cap breaches"
          icon={<AlertTriangle className="h-5 w-5 text-amber-400" />}
          accent="from-amber-500/30 to-orange-500/10"
        />
      </div>

      {/* Token Usage Report */}
      <Card>
        <h2 className="mb-3 text-base font-semibold text-white">
          Token Usage & Cost Analysis (evaluation/usage_report.md)
        </h2>
        <pre className="overflow-x-auto rounded-xl border border-white/10 bg-black/50 p-4 text-xs text-slate-300 font-mono whitespace-pre-wrap">
          {data.usage_report_markdown}
        </pre>
      </Card>

      {/* Per-case Verdicts Table */}
      <Card>
        <h2 className="mb-4 text-base font-semibold text-white">
          Per-Case Evaluation Verdicts ({filtered.length})
        </h2>
        <div className="overflow-x-auto max-h-[60vh]">
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 bg-[#0D111A]">
              <tr className="border-b border-white/10 text-slate-400">
                <th className="pb-3">Case ID</th>
                <th className="pb-3">Campaign</th>
                <th className="pb-3">Verdict</th>
                <th className="pb-3">Evidence</th>
                <th className="pb-3">Reasoning</th>
                <th className="pb-3">Decision</th>
                <th className="pb-3">Confidence</th>
                <th className="pb-3">Allocated / Reserve</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {filtered.slice(0, 200).map((v) => (
                <tr key={v.case_id} className="hover:bg-white/[0.02]">
                  <td className="py-2.5 font-mono">
                    <Link
                      href={`/decisions?case_id=${v.case_id}`}
                      className="text-blue-400 hover:underline"
                    >
                      {v.case_id}
                    </Link>
                  </td>
                  <td className="py-2.5 font-mono text-slate-400">{v.campaign_id}</td>
                  <td className="py-2.5">
                    <Badge variant={v.verdict === "PASS" ? "success" : "danger"}>
                      {v.verdict}
                    </Badge>
                  </td>
                  <td className="py-2.5 text-emerald-300">{v.evidence_ok ? "PASS" : "FAIL"}</td>
                  <td className="py-2.5 text-emerald-300">{v.reasoning_ok ? "PASS" : "FAIL"}</td>
                  <td className="py-2.5 text-emerald-300">{v.decision_ok ? "PASS" : "FAIL"}</td>
                  <td className="py-2.5 font-semibold text-white">{v.confidence}%</td>
                  <td className="py-2.5 text-slate-300">
                    ${v.allocated_usd} / ${v.unallocated_usd}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
