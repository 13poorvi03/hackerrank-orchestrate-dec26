"use client";

import React from "react";
import { ArrowDown, Database, Workflow } from "lucide-react";
import { Badge, Card, SectionHeader } from "@/components/ui/primitives";

const stages = [
  ["Marketing Request", "Case, objective, budget, cutoff, success event, and guardrail."],
  ["Campaign Understanding Agent", "Loads the campaign brief and parses directives."],
  ["SQL Intelligence Agent", "Retrieves eligible scopes, performance, outcomes, limits, and A/B evidence."],
  ["Creative Vision Agent", "Scores image and visual quality from available creative assets."],
  ["Video Analysis Agent", "Combines video creative analysis with timestamped segment metrics."],
  ["Story Intelligence Agent", "Scores problem, solution, product integration, transformation, emotion, and CTA."],
  ["Constraint Engine", "Checks scope eligibility, budget caps, ad limits, and secondary-metric rules."],
  ["Decision Agent", "Ranks candidates using the weighted campaign score."],
  ["Evaluation Agent", "Checks output, evidence, cutoff, allocation, and constraint consistency."],
  ["Output Generator", "Produces the decision response and the submission CSV."],
];

const databases = [
  "ads.sqlite",
  "case_scopes.sqlite",
  "delivery_report.sqlite",
  "outcome_reports.sqlite",
  "secondary_reports.sqlite",
  "ad_limits.sqlite",
  "ab_tests.sqlite",
  "video_segment_metrics.sqlite",
];

const graphNodes = [
  ["campaign_understanding", "Brief + directive parsing"],
  ["sql_intelligence", "Scopes, delivery, outcome, and A/B evidence"],
  ["multimodal_creative_story", "Image, video, and narrative analysis"],
  ["strategy_budget", "Constraint gates, weighted ranking, allocation"],
  ["explanation", "Citations, comparisons, rationale, and output"],
];

export default function ArchitecturePage() {
  return (
    <div className="space-y-7">
      <SectionHeader
        title="System Architecture"
        subtitle="A transparent view of the existing LangGraph decision pipeline and the evidence passed between its agents."
        action={<Badge variant="violet">LangGraph · FastAPI · Next.js</Badge>}
      />

      <Card className="overflow-hidden border-blue-500/20 bg-gradient-to-br from-blue-500/[0.08] via-transparent to-violet-500/[0.08]">
        <div className="mb-5 flex items-center gap-2">
          <Workflow className="h-5 w-5 text-blue-300" />
          <h2 className="text-base font-semibold text-white">Decision Flow</h2>
        </div>
        <div className="mx-auto max-w-3xl">
          {stages.map(([title, description], index) => (
            <React.Fragment key={title}>
              <div className="rounded-2xl border border-white/10 bg-[#0B1019]/80 p-4 shadow-lg shadow-black/10">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="font-semibold text-white">{title}</h3>
                  <Badge variant={index === 0 || index === stages.length - 1 ? "info" : "violet"}>
                    {String(index + 1).padStart(2, "0")}
                  </Badge>
                </div>
                <p className="mt-1 text-sm text-slate-400">{description}</p>
              </div>
              {index < stages.length - 1 && (
                <div className="flex justify-center py-1.5">
                  <ArrowDown className="h-4 w-4 text-blue-400" />
                </div>
              )}
            </React.Fragment>
          ))}
        </div>
        <p className="mx-auto mt-4 max-w-3xl text-xs leading-relaxed text-slate-500">
          The ten displayed responsibilities are implemented by five sequential LangGraph nodes.
          Creative, video, and story analysis share a multimodal node; constraint checks, ranking,
          and budget allocation share the strategy node. The diagram shows logical work, not
          separate model calls.
        </p>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="mb-4 flex items-center gap-2 text-base font-semibold text-white">
            <Database className="h-4 w-4 text-emerald-300" /> Inputs
          </h2>
          <div className="space-y-2 text-sm text-slate-300">
            <p className="rounded-lg border border-white/5 bg-white/[0.03] p-3">Marketing requests CSV — decision parameters and reporting cutoff</p>
            <p className="rounded-lg border border-white/5 bg-white/[0.03] p-3">Campaign briefs — goals, target audiences, success criteria, and deadlines</p>
            <p className="rounded-lg border border-white/5 bg-white/[0.03] p-3">Creative media and ad catalog — copy, CTA, image, and video assets</p>
            <p className="rounded-lg border border-white/5 bg-white/[0.03] p-3">Historical delivery and reporting evidence — read-only SQLite databases</p>
          </div>
        </Card>

        <Card>
          <h2 className="mb-4 flex items-center gap-2 text-base font-semibold text-white">
            <Database className="h-4 w-4 text-violet-300" /> Evidence Stores
          </h2>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {databases.map((database) => (
              <div key={database} className="rounded-lg border border-white/5 bg-white/[0.03] px-3 py-2 font-mono text-xs text-slate-300">
                {database}
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs text-slate-500">
            Reports are filtered by the request’s as-of date; evidence citations are returned with each case.
          </p>
        </Card>
      </div>

      <Card>
        <h2 className="mb-4 text-base font-semibold text-white">LangGraph Orchestration Nodes</h2>
        <div className="grid gap-3 md:grid-cols-5">
          {graphNodes.map(([node, responsibility], index) => (
            <div key={node} className="rounded-xl border border-blue-500/15 bg-blue-500/[0.05] p-3">
              <p className="font-mono text-[11px] text-blue-300">{index + 1}. {node}</p>
              <p className="mt-2 text-xs leading-relaxed text-slate-300">{responsibility}</p>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <h2 className="mb-3 text-base font-semibold text-white">Outputs</h2>
          <ul className="space-y-2 text-sm text-slate-300">
            <li>Per-case allocation and unallocated budget</li>
            <li>Decision metrics, creative recommendations, and A/B findings</li>
            <li>Evidence references, narrative rationale, and agent trace</li>
            <li>Evaluation verdict and output.csv download</li>
          </ul>
        </Card>
        <Card>
          <h2 className="mb-3 text-base font-semibold text-white">Agent Responsibilities</h2>
          <p className="text-sm leading-relaxed text-slate-300">
            The pipeline uses deterministic evidence retrieval and scoring, plus multimodal creative
            analysis when configured. The explanation layer assembles evidence-backed rationale and
            the evaluator validates the generated decision; it does not replace the original
            decision or submission flow.
          </p>
        </Card>
      </div>
    </div>
  );
}
