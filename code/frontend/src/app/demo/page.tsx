"use client";

import React, { useEffect, useState } from "react";
import { ArrowLeft, ArrowRight, Download, Play } from "lucide-react";
import { API_BASE, fetchApi } from "@/lib/api";
import { Badge, Card, SectionHeader } from "@/components/ui/primitives";

interface DemoCase {
  case_id: string;
  brand: string;
}

interface DemoDetail {
  context: {
    request: { case_id: string; question: string; budget_usd: number; objective: string; as_of: string };
    brief: { title: string; summary: string };
  };
  plan: {
    allocations: Array<{ ad_variant_id: string; allocation_usd: number }>;
    evidence_refs: Array<{ source_id: string; detail: string }>;
  };
  ranked_candidates: Array<{
    ad_id: string;
    final_campaign_score: number;
    creative?: {
      image_analysis?: { creative_quality_score: number };
      video_analysis?: { video_impact_score: number };
      story_analysis?: { story_score: number; narrative_archetype: string; persuasion_explanation: string };
    };
  }>;
  evaluation: { verdict: string; reason: string };
  executive_brief: { decision: string; budget_usd: number; confidence_pct: number; expected_outcome: number | null };
}

const STEPS = [
  "Campaign Brief",
  "Evidence Retrieval",
  "Creative Analysis",
  "Narrative Intelligence",
  "Decision Generation",
  "Evaluation",
  "Export Output",
];

export default function DemoPage() {
  const [cases, setCases] = useState<DemoCase[]>([]);
  const [caseId, setCaseId] = useState("");
  const [detail, setDetail] = useState<DemoDetail | null>(null);
  const [step, setStep] = useState(0);

  useEffect(() => {
    fetchApi<{ items: DemoCase[] }>("/api/decisions?limit=500").then((response) => {
      setCases(response.items);
      if (response.items.length) setCaseId(response.items[0].case_id);
    });
  }, []);

  useEffect(() => {
    if (!caseId) return;
    setDetail(null);
    fetchApi<DemoDetail>(`/api/decisions/${caseId}`).then(setDetail);
  }, [caseId]);

  const candidate = detail?.ranked_candidates[0];
  if (!detail) return <div className="h-96 animate-pulse rounded-2xl bg-white/5" />;

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Hackathon Demo Mode"
        subtitle="A short, judge-friendly walkthrough from campaign brief to verified allocation."
        action={
          <div className="flex items-center gap-2">
            <select value={caseId} onChange={(event) => { setCaseId(event.target.value); setStep(0); }} className="max-w-56 rounded-xl border border-white/10 bg-[#0D111A] px-3 py-2 text-xs text-white">
              {cases.map((item) => <option key={item.case_id} value={item.case_id}>{item.case_id} · {item.brand}</option>)}
            </select>
            <Badge variant="violet"><Play className="h-3 w-3" /> Guided demo</Badge>
          </div>
        }
      />

      <Card className="border-violet-500/20">
        <div className="grid gap-2 sm:grid-cols-7">
          {STEPS.map((title, index) => (
            <button key={title} onClick={() => setStep(index)} className={`rounded-xl border p-3 text-left transition ${step === index ? "border-violet-400/40 bg-violet-500/15" : "border-white/5 bg-white/[0.02] hover:bg-white/[0.06]"}`}>
              <span className="text-[10px] uppercase tracking-widest text-slate-500">Step {index + 1}</span>
              <p className={`mt-1 text-xs font-medium ${step === index ? "text-white" : "text-slate-400"}`}>{title}</p>
            </button>
          ))}
        </div>
        <div className="mt-4 flex justify-between border-t border-white/5 pt-4">
          <button onClick={() => setStep((current) => Math.max(0, current - 1))} disabled={step === 0} className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-xs text-slate-300 disabled:opacity-30"><ArrowLeft className="h-3.5 w-3.5" /> Previous</button>
          <button onClick={() => setStep((current) => Math.min(STEPS.length - 1, current + 1))} disabled={step === STEPS.length - 1} className="inline-flex items-center gap-2 rounded-lg bg-violet-500/15 px-3 py-2 text-xs text-violet-200 disabled:opacity-30">Next <ArrowRight className="h-3.5 w-3.5" /></button>
        </div>
      </Card>

      <Card className="min-h-64 p-6 sm:p-8">
        <p className="text-xs uppercase tracking-[0.2em] text-violet-300">Step {step + 1} · {STEPS[step]}</p>
        {step === 0 && (
          <div className="mt-4 max-w-3xl">
            <h2 className="text-2xl font-semibold text-white">{detail.context.brief.title}</h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-300">{detail.context.brief.summary}</p>
            <p className="mt-4 rounded-xl border border-white/10 bg-white/[0.03] p-3 text-sm text-slate-300">{detail.context.request.question}</p>
            <p className="mt-3 text-xs text-slate-500">Objective: {detail.context.request.objective} · Budget: ${detail.context.request.budget_usd} · Evidence cutoff: {detail.context.request.as_of}</p>
          </div>
        )}
        {step === 1 && (
          <div className="mt-4">
            <h2 className="text-xl font-semibold text-white">Evidence retrieved for this case</h2>
            <div className="mt-4 grid gap-2 md:grid-cols-2">
              {detail.plan.evidence_refs.slice(0, 8).map((reference) => <div key={reference.source_id} className="rounded-xl border border-white/5 bg-white/[0.03] p-3"><p className="font-mono text-xs text-emerald-300">{reference.source_id}</p><p className="mt-1 text-xs text-slate-400">{reference.detail}</p></div>)}
            </div>
          </div>
        )}
        {step === 2 && (
          <div className="mt-4 grid gap-3 md:grid-cols-3">
            <Score label="Creative quality" value={candidate?.creative?.image_analysis?.creative_quality_score} />
            <Score label="Video impact" value={candidate?.creative?.video_analysis?.video_impact_score} />
            <div className="rounded-xl border border-white/5 bg-white/[0.03] p-4"><p className="text-xs text-slate-400">Visual analysis</p><p className="mt-2 text-sm text-white">Image, copy, CTA, and media evidence is inspected for the case’s candidate ads.</p></div>
          </div>
        )}
        {step === 3 && (
          <div className="mt-4">
            <h2 className="text-xl font-semibold text-white">{candidate?.creative?.story_analysis?.narrative_archetype ?? "Narrative analysis"}</h2>
            <Score label="Story impact" value={candidate?.creative?.story_analysis?.story_score} />
            <p className="mt-4 max-w-3xl text-sm leading-relaxed text-slate-300">{candidate?.creative?.story_analysis?.persuasion_explanation ?? "Narrative details are unavailable for the leading candidate."}</p>
          </div>
        )}
        {step === 4 && (
          <div className="mt-4">
            <h2 className="text-2xl font-semibold text-white">{detail.executive_brief.decision}</h2>
            <p className="mt-2 text-slate-300">Allocate ${detail.executive_brief.budget_usd} · confidence {detail.executive_brief.confidence_pct}%</p>
            <p className="mt-3 text-sm text-slate-400">Top candidate score: {candidate?.final_campaign_score ?? "n/a"} / 100</p>
          </div>
        )}
        {step === 5 && (
          <div className="mt-4">
            <Badge variant={detail.evaluation.verdict === "PASS" ? "success" : "warning"}>{detail.evaluation.verdict}</Badge>
            <p className="mt-3 max-w-3xl text-sm leading-relaxed text-slate-300">{detail.evaluation.reason}</p>
            <p className="mt-3 text-xs text-slate-500">The evaluator checks evidence, decision logic, and budget/constraint adherence.</p>
          </div>
        )}
        {step === 6 && (
          <div className="mt-4">
            <h2 className="text-xl font-semibold text-white">Ready to export</h2>
            <p className="mt-2 text-sm text-slate-400">Download the full scored decision output or this case’s executive brief.</p>
            <div className="mt-5 flex flex-wrap gap-3">
              <a href={`${API_BASE}/api/export/output.csv`} className="inline-flex items-center gap-2 rounded-xl bg-blue-500/15 px-4 py-3 text-sm text-blue-200"><Download className="h-4 w-4" /> output.csv</a>
              <a href={`${API_BASE}/api/decisions/${caseId}/report.md`} className="inline-flex items-center gap-2 rounded-xl bg-violet-500/15 px-4 py-3 text-sm text-violet-200"><Download className="h-4 w-4" /> Executive brief</a>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}

function Score({ label, value }: { label: string; value?: number }) {
  return <div className="rounded-xl border border-white/5 bg-white/[0.03] p-4"><p className="text-xs text-slate-400">{label}</p><p className="mt-2 text-3xl font-semibold text-white">{value === undefined ? "n/a" : `${value}/10`}</p></div>;
}
