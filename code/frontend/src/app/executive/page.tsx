"use client";

import React, { useEffect, useState } from "react";
import { Download, Presentation, Sparkles } from "lucide-react";
import { API_BASE, fetchApi } from "@/lib/api";
import { Badge, Card, SectionHeader } from "@/components/ui/primitives";

interface DecisionSummary {
  case_id: string;
  brand: string;
  question: string;
}

interface ExecutiveDetail {
  context: { brief: { title: string }; request: { case_id: string } };
  executive_brief: {
    campaign: string;
    case_id: string;
    decision: string;
    budget_usd: number;
    requested_budget_usd: number;
    confidence_pct: number;
    why_selected: string[];
    expected_outcome: number | null;
    expected_outcome_label: string;
    expected_outcome_basis: string;
    key_strategic_insight: string;
    next_recommended_action: string;
    rationale: string;
  };
  confidence_decomposition: {
    components: Array<{ name: string; score: number; basis: string }>;
    note: string;
  };
  why_creative_won: Array<{
    ad_id: string;
    final_score: number;
    narrative_archetype: string;
    winning_factors: string[];
    compared_against: Array<{
      ad_id: string;
      final_score: number;
      story_score: number;
      creative_quality_score: number;
      primary_value: number | null;
      primary_name: string;
    }>;
  }>;
  counterfactuals: Array<{
    alternative_ad_id: string;
    scope_id: string;
    expected_cost_efficiency_change_pct: number | null;
    expected_outcome_difference: number | null;
    expected_outcome_basis: string;
    reasons: string[];
  }>;
  plan: { evidence_refs: Array<{ source_id: string; detail: string }> };
}

export default function ExecutivePage() {
  const [cases, setCases] = useState<DecisionSummary[]>([]);
  const [caseId, setCaseId] = useState("");
  const [detail, setDetail] = useState<ExecutiveDetail | null>(null);
  const [boardroom, setBoardroom] = useState(false);

  useEffect(() => {
    fetchApi<{ items: DecisionSummary[] }>("/api/decisions?limit=500").then((response) => {
      setCases(response.items);
      if (response.items.length) setCaseId(response.items[0].case_id);
    });
  }, []);

  useEffect(() => {
    if (!caseId) return;
    setDetail(null);
    fetchApi<ExecutiveDetail>(`/api/decisions/${caseId}`).then(setDetail);
  }, [caseId]);

  const brief = detail?.executive_brief;
  const reportUrl = caseId ? `${API_BASE}/api/decisions/${caseId}/report.md` : "#";
  if (!brief || !detail) {
    return <div className="h-96 animate-pulse rounded-2xl bg-white/5" />;
  }

  return (
    <div className="space-y-6">
      <SectionHeader
        title={boardroom ? "Boardroom Mode" : "Executive Campaign Report"}
        subtitle={boardroom ? "Decision-ready summary · technical details hidden" : "Evidence-backed campaign decision brief with shareable report export."}
        action={
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={caseId}
              onChange={(event) => setCaseId(event.target.value)}
              className="max-w-56 rounded-xl border border-white/10 bg-[#0D111A] px-3 py-2 text-xs text-white"
            >
              {cases.map((item) => <option key={item.case_id} value={item.case_id}>{item.case_id} · {item.brand}</option>)}
            </select>
            <a href={reportUrl} className="inline-flex items-center gap-2 rounded-xl border border-blue-500/30 bg-blue-500/10 px-3 py-2 text-xs font-medium text-blue-200">
              <Download className="h-4 w-4" /> Export report
            </a>
            <button
              onClick={() => setBoardroom((enabled) => !enabled)}
              className={`inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-xs font-medium ${boardroom ? "border-violet-400/40 bg-violet-500/20 text-violet-100" : "border-white/10 bg-white/5 text-slate-200"}`}
            >
              <Presentation className="h-4 w-4" /> {boardroom ? "Exit boardroom" : "Boardroom mode"}
            </button>
          </div>
        }
      />

      <Card className="border-blue-500/25 bg-gradient-to-br from-blue-500/[0.12] via-transparent to-violet-500/[0.12] p-6 sm:p-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.2em] text-blue-200/70">{brief.campaign} · {brief.case_id}</p>
            <h2 className="mt-2 text-3xl font-semibold text-white">{brief.decision}</h2>
            <p className="mt-2 text-sm text-slate-300">{detail.context.brief.title}</p>
          </div>
          <Badge variant="info">Confidence {brief.confidence_pct}%</Badge>
        </div>
        <div className="mt-6 grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-white/10 bg-black/20 p-4">
            <p className="text-xs text-slate-400">Recommended budget</p>
            <p className="mt-1 text-2xl font-semibold text-white">${brief.budget_usd.toLocaleString()}</p>
            <p className="text-xs text-slate-500">of ${brief.requested_budget_usd.toLocaleString()} requested</p>
          </div>
          <div className="rounded-xl border border-white/10 bg-black/20 p-4">
            <p className="text-xs text-slate-400">Expected outcome</p>
            <p className="mt-1 text-2xl font-semibold text-white">{brief.expected_outcome ?? "Not projected"}</p>
            <p className="text-xs text-slate-500">{brief.expected_outcome !== null ? brief.expected_outcome_label : "Insufficient confirmed data"}</p>
          </div>
        </div>
      </Card>

      <div className={`grid gap-6 ${boardroom ? "lg:grid-cols-2" : "lg:grid-cols-2"}`}>
        <Card>
          <h3 className="mb-3 flex items-center gap-2 text-base font-semibold text-white">
            <Sparkles className="h-4 w-4 text-amber-300" /> Why it won
          </h3>
          <ul className="space-y-2">
            {brief.why_selected.map((reason) => (
              <li key={reason} className="flex gap-2 text-sm text-slate-200">
                <span className="text-emerald-300">✓</span>{reason}
              </li>
            ))}
          </ul>
          <p className="mt-4 rounded-xl border border-violet-500/20 bg-violet-500/[0.06] p-3 text-sm text-violet-100">
            {brief.key_strategic_insight}
          </p>
        </Card>

        <Card>
          <h3 className="mb-3 text-base font-semibold text-white">Top evidence</h3>
          <div className="space-y-2">
            {detail.plan.evidence_refs.slice(0, 5).map((evidence) => (
              <div key={evidence.source_id} className="rounded-lg border border-white/5 bg-white/[0.03] p-3">
                <p className="font-mono text-xs text-emerald-300">{evidence.source_id}</p>
                <p className="mt-1 text-xs text-slate-400">{evidence.detail}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {!boardroom && (
        <>
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <h3 className="mb-3 text-base font-semibold text-white">Creative comparison</h3>
              {detail.why_creative_won.map((winner) => (
                <div key={`${winner.ad_id}-${winner.narrative_archetype}`} className="mb-4 last:mb-0">
                  <p className="font-mono text-sm font-semibold text-emerald-300">Why {winner.ad_id} won</p>
                  <p className="mt-1 text-xs text-slate-400">{winner.narrative_archetype}</p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {winner.winning_factors.map((factor) => <Badge key={factor} variant="success">{factor}</Badge>)}
                  </div>
                  <div className="mt-3 space-y-2">
                    {winner.compared_against.map((candidate) => (
                      <div key={`${candidate.ad_id}-${candidate.final_score}`} className="grid grid-cols-2 gap-2 rounded-lg border border-white/5 bg-white/[0.02] p-2 text-xs">
                        <span className="text-slate-300">{winner.ad_id}</span><strong className="text-blue-200">Score {winner.final_score}</strong>
                        <span className="text-slate-300">{candidate.ad_id}</span><strong className="text-slate-400">Score {candidate.final_score}</strong>
                        <span className="text-slate-500">Story / creative</span><span className="text-slate-400">{candidate.story_score} / {candidate.creative_quality_score}</span>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </Card>

            <Card>
              <h3 className="mb-3 text-base font-semibold text-white">Decision confidence signals</h3>
              <p className="mb-3 text-xs text-slate-500">{detail.confidence_decomposition.note}</p>
              <div className="space-y-3">
                {detail.confidence_decomposition.components.map((component) => (
                  <div key={component.name}>
                    <div className="mb-1 flex justify-between text-xs"><span className="text-slate-300">{component.name}</span><strong className="text-white">{component.score}%</strong></div>
                    <div className="h-1.5 rounded-full bg-white/10"><div className="h-1.5 rounded-full bg-gradient-to-r from-blue-500 to-violet-500" style={{ width: `${Math.min(100, component.score)}%` }} /></div>
                    <p className="mt-1 text-[11px] text-slate-500">{component.basis}</p>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          <Card>
            <h3 className="mb-3 text-base font-semibold text-white">Counterfactual: alternative funding</h3>
            <div className="grid gap-3 md:grid-cols-3">
              {detail.counterfactuals.map((item) => (
                <div key={`${item.alternative_ad_id}-${item.scope_id}`} className="rounded-xl border border-amber-500/15 bg-amber-500/[0.04] p-4">
                  <p className="font-mono font-semibold text-amber-200">What if {item.alternative_ad_id}?</p>
                  <p className="mt-2 text-xs text-slate-300">Cost efficiency: {item.expected_cost_efficiency_change_pct === null ? "Not estimable" : `${item.expected_cost_efficiency_change_pct > 0 ? "+" : ""}${item.expected_cost_efficiency_change_pct}%`}</p>
                  <p className="mt-1 text-xs text-slate-300">Outcome difference: {item.expected_outcome_difference === null ? "Not estimable" : `${item.expected_outcome_difference > 0 ? "+" : ""}${item.expected_outcome_difference}`}</p>
                  <p className="mt-2 text-[11px] text-slate-500">{item.expected_outcome_basis}</p>
                  <ul className="mt-2 list-inside list-disc text-xs text-slate-400">{item.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <h3 className="text-base font-semibold text-white">Next recommended action</h3>
            <p className="mt-2 text-sm text-slate-300">{brief.next_recommended_action}</p>
            <p className="mt-2 text-xs text-slate-500">{brief.expected_outcome_basis}</p>
          </Card>
        </>
      )}
    </div>
  );
}
