"use client";

import React, { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import {
  Scale,
  CheckCircle2,
  XCircle,
  FlaskConical,
  Sparkles,
  FileSearch,
  RefreshCw,
} from "lucide-react";
import { API_BASE, fetchApi } from "@/lib/api";
import { Badge, Card, SectionHeader } from "@/components/ui/primitives";

interface DecisionListItem {
  case_id: string;
  campaign_id: string;
  brand: string;
  as_of: string;
  objective: string;
  budget_usd: number;
  allocated_usd: number;
  unallocated_budget_usd: number;
  top_score: number;
  confidence_score: number;
  has_ab_test: boolean;
  has_creative_rec: boolean;
  question: string;
  rationale: string;
}

interface DecisionDetail {
  context: {
    business_kpi: string;
    constraints_summary: string[];
    request: {
      case_id: string;
      campaign_id: string;
      question: string;
      as_of: string;
      decision_deadline: string;
      budget_usd: number;
      objective: string;
      success_event: string;
      secondary_metric: string;
      secondary_operator: string;
      secondary_limit_pct: number;
    };
    brief: { brand: string; title: string; summary: string };
  };
  plan: {
    allocations: Array<{ ad_variant_id: string; scope: { scope_id: string }; allocation_usd: number }>;
    unallocated_budget_usd: number;
    creative_recommendations: Array<Record<string, unknown>>;
    comparisons: Array<Record<string, unknown>>;
    evidence_refs: Array<{ source_id: string; detail: string }>;
    rationale: string;
    strategist_summary: string;
    confidence_score: number;
    agent_trace: Array<{
      step: number;
      name: string;
      agent: string;
      timestamp: string;
      status: string;
      output: Record<string, unknown>;
      evidence_refs: string[];
    }>;
  };
  ranked_candidates: Array<{
    ad_id: string;
    scope_id: string;
    region: string;
    eligible_scope: boolean;
    spend_usd: number;
    qualifying_outcomes: number | null;
    primary_value: number | null;
    primary_status: string;
    secondary_value: number | null;
    secondary_status: string;
    meets_limit: boolean | null;
    business_performance_score: number;
    creative_quality_score: number;
    story_score: number;
    media_impact_score: number;
    constraint_compliance_score: number;
    final_campaign_score: number;
    gate_passed: boolean;
    gate_failure_reasons: string[];
  }>;
  evaluation: {
    verdict: string;
    confidence: number;
    reason: string;
  };
  executive_brief: {
    decision: string;
    budget_usd: number;
    requested_budget_usd: number;
    expected_outcome: number | null;
    expected_outcome_label: string;
    expected_outcome_basis: string;
    why_selected: string[];
    key_strategic_insight: string;
    next_recommended_action: string;
  };
  why_creative_won: Array<{
    ad_id: string;
    winning_factors: string[];
    compared_against: Array<{
      ad_id: string;
      final_score: number;
      story_score: number;
      creative_quality_score: number;
    }>;
  }>;
  counterfactuals: Array<{
    alternative_ad_id: string;
    expected_cost_efficiency_change_pct: number | null;
    expected_outcome_difference: number | null;
    reasons: string[];
    expected_outcome_basis: string;
  }>;
  confidence_decomposition: {
    components: Array<{ name: string; score: number; basis: string }>;
    note: string;
  };
  creative_improvements: Array<{
    ad_id: string;
    story_score: number;
    creative_score: number;
    recommendations: Array<{ area: string; recommendation: string }>;
    impact_note: string;
  }>;
}

export default function DecisionsPage() {
  const [list, setList] = useState<DecisionListItem[]>([]);
  const [selectedId, setSelectedId] = useState<string>("case_71");
  const [detail, setDetail] = useState<DecisionDetail | null>(null);
  const [search, setSearch] = useState<string>("");
  const [rerunning, setRerunning] = useState<boolean>(false);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const cid = params.get("case_id");
    if (cid) setSelectedId(cid);
    fetchApi<{ items: DecisionListItem[] }>("/api/decisions?limit=500").then((res) => {
      setList(res.items);
      if (!cid && res.items.length > 0) {
        const firstRich = res.items.find((x) => x.has_ab_test || x.has_creative_rec) || res.items[0];
        setSelectedId(firstRich.case_id);
      }
    });
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    fetchApi<DecisionDetail>(`/api/decisions/${selectedId}`).then(setDetail);
  }, [selectedId]);

  const handleRerun = async () => {
    if (!selectedId) return;
    setRerunning(true);
    try {
      await fetchApi(`/api/decisions/${selectedId}/rerun`, { method: "POST" });
      const fresh = await fetchApi<DecisionDetail>(`/api/decisions/${selectedId}`);
      setDetail(fresh);
    } finally {
      setRerunning(false);
    }
  };

  const filtered = list.filter((item) => {
    if (!search) return true;
    const s = search.toLowerCase();
    return (
      item.case_id.toLowerCase().includes(s) ||
      item.brand.toLowerCase().includes(s) ||
      item.question.toLowerCase().includes(s)
    );
  });

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Decision Center"
        subtitle="Inspect LangGraph multi-agent reasoning, 40/20/20/10/10 weighted candidate rankings, budget splits, and A/B test plans"
        action={
          <div className="flex items-center gap-2">
            <input
              type="text"
              placeholder="Filter case_id, brand, or topic..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="rounded-xl border border-white/10 bg-white/5 px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
            />
            <button
              onClick={handleRerun}
              disabled={rerunning}
              className="inline-flex items-center gap-1.5 rounded-xl border border-blue-500/40 bg-blue-500/15 px-3 py-1.5 text-xs font-medium text-blue-200 transition hover:bg-blue-500/25 disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${rerunning ? "animate-spin" : ""}`} />
              Re-run LangGraph
            </button>
          </div>
        }
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left Case Selector */}
        <Card className="lg:col-span-4 max-h-[84vh] overflow-y-auto space-y-2 p-3">
          {filtered.slice(0, 120).map((item) => {
            const active = item.case_id === selectedId;
            return (
              <button
                key={item.case_id}
                onClick={() => setSelectedId(item.case_id)}
                className={`w-full rounded-xl border p-3 text-left transition ${
                  active
                    ? "border-blue-500/40 bg-blue-500/15"
                    : "border-white/5 bg-white/[0.02] hover:bg-white/5"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold text-blue-400">
                    {item.case_id} · {item.brand}
                  </span>
                  <Badge variant={item.allocated_usd > 0 ? "success" : "warning"}>
                    ${item.allocated_usd} / ${item.budget_usd}
                  </Badge>
                </div>
                <p className="mt-1 line-clamp-2 text-xs text-slate-300">{item.question}</p>
                <div className="mt-2 flex items-center gap-2 text-[10px] text-slate-500">
                  <span>{item.objective}</span>
                  {item.has_ab_test && <Badge variant="violet">A/B</Badge>}
                  {item.has_creative_rec && <Badge variant="info">Creative Edit</Badge>}
                </div>
              </button>
            );
          })}
        </Card>

        {/* Right Decision Inspector */}
        {detail && (
          <div className="lg:col-span-8 space-y-6">
            {/* Client Request & Strategist Verdict */}
            <Card className="border-blue-500/25">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <Scale className="h-5 w-5 text-blue-400" />
                    <h2 className="text-lg font-semibold text-white">
                      {detail.context.request.case_id} — {detail.context.brief.title}
                    </h2>
                  </div>
                  <p className="mt-2 text-xs text-slate-300 leading-relaxed">
                    {detail.context.request.question}
                  </p>
                </div>
                <div className="flex gap-2">
                  <Badge variant="success">Eval: {detail.evaluation.verdict}</Badge>
                  <Badge variant="info">Confidence {detail.plan.confidence_score}%</Badge>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap gap-2">
                {detail.context.constraints_summary.map((c, idx) => (
                  <Badge key={idx}>{c}</Badge>
                ))}
              </div>

              {/* Strategist Reasoning Box */}
              <div className="mt-5 rounded-xl border border-violet-500/25 bg-gradient-to-br from-violet-500/10 to-blue-500/10 p-4 space-y-2">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-violet-300">
                  <Sparkles className="h-4 w-4" />
                  AI Marketing Strategist Reasoning
                </div>
                <p className="text-sm text-white leading-relaxed">
                  {detail.plan.strategist_summary}
                </p>
                <p className="text-xs text-slate-300 border-t border-white/10 pt-2">
                  <strong>Submission Rationale:</strong> {detail.plan.rationale}
                </p>
              </div>
            </Card>

            {/* Budget Allocation & Weighted Score Chart */}
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <Card>
                <h3 className="mb-3 text-sm font-semibold text-white">
                  Recommended Budget Allocation (${detail.context.request.budget_usd})
                </h3>
                {detail.plan.allocations.length === 0 ? (
                  <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-200">
                    All ${detail.plan.unallocated_budget_usd} intentionally left unallocated — no eligible candidate cleared constraints at {detail.context.request.as_of}.
                  </div>
                ) : (
                  <div className="space-y-2.5">
                    {detail.plan.allocations.map((a, i) => (
                      <div
                        key={i}
                        className="flex items-center justify-between rounded-xl border border-emerald-500/25 bg-emerald-500/10 px-4 py-3"
                      >
                        <div>
                          <p className="font-mono text-sm font-semibold text-white">
                            {a.ad_variant_id}
                          </p>
                          <p className="text-xs text-emerald-200/80">Scope: {a.scope.scope_id}</p>
                        </div>
                        <span className="text-lg font-bold text-emerald-300">
                          ${a.allocation_usd}
                        </span>
                      </div>
                    ))}
                    <div className="flex items-center justify-between rounded-xl border border-white/10 bg-white/[0.03] px-4 py-2.5 text-xs">
                      <span className="text-slate-400">Unallocated Reserve</span>
                      <span className="font-semibold text-slate-200">
                        ${detail.plan.unallocated_budget_usd}
                      </span>
                    </div>
                  </div>
                )}
              </Card>

              <Card>
                <h3 className="mb-3 text-sm font-semibold text-white">
                  Candidate Final Campaign Scores (0–100)
                </h3>
                <div className="h-52 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={detail.ranked_candidates.slice(0, 6).map((c) => ({
                        name: `${c.ad_id} (${c.region.slice(0, 6)})`,
                        score: c.final_campaign_score,
                      }))}
                    >
                      <XAxis dataKey="name" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                      <YAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 10 }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0F172A",
                          border: "1px solid rgba(255,255,255,0.12)",
                          borderRadius: "10px",
                          fontSize: "11px",
                        }}
                      />
                      <Bar dataKey="score" fill="#8B5CF6" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            </div>

            {/* Candidate Ranking Matrix */}
            <Card>
              <h3 className="mb-3 text-sm font-semibold text-white">
                Multi-Factor Candidate Evaluation Matrix
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-white/10 text-slate-400">
                      <th className="pb-2">Ad · Scope</th>
                      <th className="pb-2">Primary</th>
                      <th className="pb-2">Secondary</th>
                      <th className="pb-2">Creative</th>
                      <th className="pb-2">Story</th>
                      <th className="pb-2">Final Score</th>
                      <th className="pb-2">Gate Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {detail.ranked_candidates.map((c, idx) => (
                      <tr key={idx} className="hover:bg-white/[0.02]">
                        <td className="py-2.5">
                          <span className="font-mono font-semibold text-white">{c.ad_id}</span>
                          <span className="ml-1.5 text-slate-400">{c.region}</span>
                        </td>
                        <td className="py-2.5 text-slate-200">
                          {c.primary_value !== null ? c.primary_value : c.primary_status}
                        </td>
                        <td className="py-2.5">
                          {c.secondary_value !== null ? `${c.secondary_value}%` : c.secondary_status}
                        </td>
                        <td className="py-2.5 text-slate-300">{c.creative_quality_score}/10</td>
                        <td className="py-2.5 text-violet-300">{c.story_score}/10</td>
                        <td className="py-2.5 font-semibold text-blue-300">{c.final_campaign_score}</td>
                        <td className="py-2.5">
                          {c.gate_passed ? (
                            <span className="inline-flex items-center gap-1 text-emerald-400">
                              <CheckCircle2 className="h-3.5 w-3.5" /> Eligible
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 text-rose-400">
                              <XCircle className="h-3.5 w-3.5" /> {c.gate_failure_reasons[0] || "Blocked"}
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>

            {/* A/B Comparisons & Creative Recommendations */}
            {(detail.plan.comparisons.length > 0 || detail.plan.creative_recommendations.length > 0) && (
              <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                {detail.plan.comparisons.length > 0 && (
                  <Card>
                    <div className="mb-3 flex items-center gap-2">
                      <FlaskConical className="h-4 w-4 text-violet-400" />
                      <h3 className="text-sm font-semibold text-white">A/B Comparisons & Tests</h3>
                    </div>
                    <div className="space-y-3">
                      {detail.plan.comparisons.map((cmp, i) => (
                        <div key={i} className="rounded-xl border border-white/10 bg-white/[0.03] p-3 text-xs space-y-1.5">
                          <div className="flex items-center justify-between">
                            <Badge variant={cmp.status === "analyzed" ? "info" : "violet"}>
                              {String(cmp.status)}
                            </Badge>
                            {Boolean(cmp.comparison_id) && (
                              <span className="font-mono text-slate-400">{String(cmp.comparison_id)}</span>
                            )}
                          </div>
                          <p className="text-slate-200">
                            {String(cmp.finding || cmp.decision_rule || "")}
                          </p>
                        </div>
                      ))}
                    </div>
                  </Card>
                )}

                {detail.plan.creative_recommendations.length > 0 && (
                  <Card>
                    <div className="mb-3 flex items-center gap-2">
                      <Sparkles className="h-4 w-4 text-blue-400" />
                      <h3 className="text-sm font-semibold text-white">Creative Recommendations</h3>
                    </div>
                    <div className="space-y-3">
                      {detail.plan.creative_recommendations.map((cr, i) => (
                        <div key={i} className="rounded-xl border border-white/10 bg-white/[0.03] p-3 text-xs space-y-1">
                          <div className="flex items-center justify-between">
                            <span className="font-mono font-semibold text-blue-300">
                              {String(cr.ad_variant_id)} · {String(cr.element)}
                            </span>
                            {Boolean(cr.reference) && <Badge>{String(cr.reference).slice(0, 28)}</Badge>}
                          </div>
                          <p className="text-white">{String(cr.proposed_change)}</p>
                          {Boolean(cr.reason) && <p className="text-slate-400">{String(cr.reason)}</p>}
                        </div>
                      ))}
                    </div>
                  </Card>
                )}
              </div>
            )}

            <Card className="border-emerald-500/20 bg-gradient-to-br from-emerald-500/[0.07] to-blue-500/[0.04]">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h3 className="text-sm font-semibold uppercase tracking-wider text-emerald-200">AI Executive Brief</h3>
                  <p className="mt-2 text-lg font-semibold text-white">{detail.executive_brief.decision}</p>
                  <p className="mt-1 text-xs text-slate-400">
                    Budget ${detail.executive_brief.budget_usd} / ${detail.executive_brief.requested_budget_usd}
                    {" · "}Expected outcome: {detail.executive_brief.expected_outcome === null ? "not projected" : `${detail.executive_brief.expected_outcome} ${detail.executive_brief.expected_outcome_label}`}
                  </p>
                </div>
                <a href={`${API_BASE}/api/decisions/${selectedId}/report.md`} className="rounded-lg border border-emerald-400/20 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-200">
                  Export executive report
                </a>
              </div>
              <div className="mt-4 grid gap-4 md:grid-cols-2">
                <div>
                  <p className="mb-2 text-xs font-semibold text-slate-300">Why selected</p>
                  <ul className="space-y-1.5 text-xs text-slate-300">{detail.executive_brief.why_selected.map((reason) => <li key={reason}>✓ {reason}</li>)}</ul>
                </div>
                <div>
                  <p className="mb-2 text-xs font-semibold text-slate-300">Strategic insight & next action</p>
                  <p className="text-xs text-slate-300">{detail.executive_brief.key_strategic_insight}</p>
                  <p className="mt-2 text-xs text-blue-200">{detail.executive_brief.next_recommended_action}</p>
                </div>
              </div>
              <p className="mt-3 border-t border-white/10 pt-2 text-[11px] text-slate-500">{detail.executive_brief.expected_outcome_basis}</p>
            </Card>

            <div className="grid gap-6 xl:grid-cols-2">
              <Card>
                <h3 className="mb-3 text-sm font-semibold text-white">Why this creative won</h3>
                {detail.why_creative_won.map((winner) => (
                  <div key={winner.ad_id} className="space-y-2">
                    <p className="font-mono text-sm font-semibold text-emerald-300">{winner.ad_id}</p>
                    <div className="flex flex-wrap gap-1.5">{winner.winning_factors.map((factor) => <Badge key={factor} variant="success">{factor}</Badge>)}</div>
                    {winner.compared_against.map((other) => (
                      <div key={`${other.ad_id}-${other.final_score}`} className="grid grid-cols-2 gap-2 rounded-lg border border-white/5 bg-white/[0.02] p-2 text-xs">
                        <span className="text-slate-300">{winner.ad_id}</span><strong className="text-blue-200">Score {detail.ranked_candidates.find((c) => c.ad_id === winner.ad_id)?.final_campaign_score}</strong>
                        <span className="text-slate-300">{other.ad_id}</span><strong className="text-slate-400">Score {other.final_score}</strong>
                        <span className="text-slate-500">Story · Creative</span><span className="text-slate-400">{other.story_score} · {other.creative_quality_score}</span>
                      </div>
                    ))}
                  </div>
                ))}
              </Card>

              <Card>
                <h3 className="mb-3 text-sm font-semibold text-white">Decision confidence decomposition</h3>
                <p className="mb-3 text-[11px] text-slate-500">{detail.confidence_decomposition.note}</p>
                <div className="space-y-3">
                  {detail.confidence_decomposition.components.map((component) => (
                    <div key={component.name}>
                      <div className="flex justify-between text-xs"><span className="text-slate-300">{component.name}</span><strong className="text-white">{component.score}%</strong></div>
                      <div className="mt-1 h-1 rounded bg-white/10"><div className="h-1 rounded bg-violet-400" style={{ width: `${Math.min(100, component.score)}%` }} /></div>
                      <p className="mt-1 text-[10px] text-slate-500">{component.basis}</p>
                    </div>
                  ))}
                </div>
              </Card>
            </div>

            <div className="grid gap-6 xl:grid-cols-2">
              <Card>
                <h3 className="mb-3 text-sm font-semibold text-white">What-if counterfactuals</h3>
                <div className="space-y-3">
                  {detail.counterfactuals.map((alternative) => (
                    <div key={`${alternative.alternative_ad_id}-${alternative.expected_outcome_difference}`} className="rounded-xl border border-amber-500/15 bg-amber-500/[0.04] p-3">
                      <p className="font-mono text-xs font-semibold text-amber-200">If {alternative.alternative_ad_id} were funded instead</p>
                      <p className="mt-1 text-xs text-slate-300">Efficiency change: {alternative.expected_cost_efficiency_change_pct === null ? "not estimable" : `${alternative.expected_cost_efficiency_change_pct}%`} · Outcome difference: {alternative.expected_outcome_difference === null ? "not estimable" : alternative.expected_outcome_difference}</p>
                      <p className="mt-1 text-[10px] text-slate-500">{alternative.expected_outcome_basis}</p>
                      <p className="mt-1 text-xs text-slate-400">{alternative.reasons.join(" · ")}</p>
                    </div>
                  ))}
                </div>
              </Card>

              <Card>
                <h3 className="mb-3 text-sm font-semibold text-white">Creative improvement recommendations</h3>
                <div className="space-y-3">
                  {detail.creative_improvements.map((creative) => (
                    <div key={creative.ad_id} className="rounded-xl border border-violet-500/15 bg-violet-500/[0.04] p-3">
                      <div className="flex justify-between text-xs"><span className="font-mono text-violet-200">{creative.ad_id}</span><span className="text-slate-400">Story {creative.story_score} · Creative {creative.creative_score}</span></div>
                      <ul className="mt-2 space-y-1 text-xs text-slate-300">{creative.recommendations.map((item) => <li key={item.area}>• {item.recommendation}</li>)}</ul>
                      <p className="mt-2 text-[10px] text-slate-500">{creative.impact_note}</p>
                    </div>
                  ))}
                </div>
              </Card>
            </div>

            <Card>
              <h3 className="mb-3 text-sm font-semibold text-white">Agent Trace Visibility</h3>
              <div className="space-y-3">
                {detail.plan.agent_trace.map((trace) => (
                  <div key={`${trace.step}-${trace.name}`} className="relative rounded-xl border border-white/10 bg-white/[0.02] p-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2"><Badge variant={trace.status === "passed" ? "success" : "info"}>Step {trace.step}</Badge><span className="text-sm font-medium text-white">{trace.name}</span></div>
                      <time className="text-[10px] text-slate-500">{new Date(trace.timestamp).toLocaleString()}</time>
                    </div>
                    <p className="mt-1 text-[11px] text-blue-300">{trace.agent}</p>
                    <pre className="mt-2 max-h-36 overflow-auto rounded-lg bg-black/30 p-2 text-[10px] text-slate-300">{JSON.stringify(trace.output, null, 2)}</pre>
                    {trace.evidence_refs.length > 0 && <p className="mt-2 break-all text-[10px] text-emerald-300">Evidence: {trace.evidence_refs.join(", ")}</p>}
                  </div>
                ))}
              </div>
            </Card>

            {/* Evidence Citations */}
            <Card>
              <div className="mb-3 flex items-center gap-2">
                <FileSearch className="h-4 w-4 text-emerald-400" />
                <h3 className="text-sm font-semibold text-white">
                  Retrieved Evidence Citations ({detail.plan.evidence_refs.length})
                </h3>
              </div>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                {detail.plan.evidence_refs.map((ev, i) => (
                  <div key={i} className="rounded-xl border border-white/10 bg-white/[0.02] p-2.5 text-xs">
                    <span className="font-mono font-semibold text-emerald-300">{ev.source_id}</span>
                    <p className="mt-0.5 text-slate-400">{ev.detail}</p>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        )}
      </div>
    </div>
  );
}
