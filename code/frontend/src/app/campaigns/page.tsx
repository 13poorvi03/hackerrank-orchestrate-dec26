"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { FolderKanban, ArrowRight, Film, Image as ImageIcon, FileText } from "lucide-react";
import { fetchApi, mediaUrl } from "@/lib/api";
import { Badge, Card, ScoreBar, SectionHeader } from "@/components/ui/primitives";

interface CampaignSummary {
  campaign_id: string;
  brand: string;
  title: string;
  summary: string;
  requests: number;
  budget_usd: number;
  allocated_usd: number;
  ads_count: number;
  final_score: number;
  story_score: number;
  creative_score: number;
}

interface CampaignDetail {
  brief: {
    campaign_id: string;
    title: string;
    brand: string;
    summary: string;
    primary_metric_desc: string;
    qualifying_outcome_desc: string;
    total_budget_usd: number | null;
    testing_allowance_usd: number | null;
    decision_deadline_desc: string;
  };
  creatives: Array<{
    ad_id: string;
    ad_source: string;
    ad_copy: string;
    cta: string;
    media_type: string;
    media_urls: string[];
    image_analysis: { creative_quality_score: number; visual_summary: string };
    video_analysis: { video_impact_score: number; video_summary: string };
    story_analysis: { story_score: number; narrative_archetype: string; persuasion_explanation: string };
    performance: { spend_usd: number; impressions: number; clicks: number; ctr_pct: number; outcomes: number; avg_cpo_usd: number | null };
  }>;
  cases: Array<{
    case_id: string;
    question: string;
    as_of: string;
    budget_usd: number;
    allocated_usd: number;
    unallocated_budget_usd: number;
    objective: string;
    rationale: string;
    confidence_score: number;
  }>;
}

export default function CampaignsPage() {
  const [campaigns, setCampaigns] = useState<CampaignSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string>("campaign_03");
  const [detail, setDetail] = useState<CampaignDetail | null>(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const idParam = params.get("id");
    if (idParam) setSelectedId(idParam);
    fetchApi<CampaignSummary[]>("/api/campaigns").then(setCampaigns);
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    fetchApi<CampaignDetail>(`/api/campaigns/${selectedId}`).then(setDetail);
  }, [selectedId]);

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Campaign Explorer"
        subtitle="Inspect client briefs, qualifying outcome definitions, performance telemetry, and live image/video creatives"
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left Campaign List */}
        <Card className="lg:col-span-4 max-h-[82vh] overflow-y-auto space-y-2 p-3">
          {campaigns.map((c) => {
            const active = c.campaign_id === selectedId;
            return (
              <button
                key={c.campaign_id}
                onClick={() => setSelectedId(c.campaign_id)}
                className={`w-full rounded-xl border p-3 text-left transition ${
                  active
                    ? "border-blue-500/40 bg-blue-500/15"
                    : "border-white/5 bg-white/[0.02] hover:bg-white/5"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-white text-sm">{c.brand}</span>
                  <Badge variant={active ? "info" : "default"}>{c.campaign_id}</Badge>
                </div>
                <p className="mt-1 line-clamp-1 text-xs text-slate-400">{c.summary}</p>
                <div className="mt-2 flex items-center justify-between text-[11px] text-slate-400">
                  <span>{c.ads_count} creatives</span>
                  <span>{c.requests} requests</span>
                  <span className="text-emerald-300 font-medium">
                    Score {c.final_score}
                  </span>
                </div>
              </button>
            );
          })}
        </Card>

        {/* Right Campaign Detail */}
        <div className="lg:col-span-8 space-y-6">
          {detail && (
            <>
              <Card>
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <FolderKanban className="h-5 w-5 text-blue-400" />
                      <h2 className="text-xl font-semibold text-white">{detail.brief.title}</h2>
                    </div>
                    <p className="mt-2 text-sm text-slate-300 leading-relaxed">
                      {detail.brief.summary}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    {detail.brief.total_budget_usd && (
                      <Badge variant="success">Brief Budget ${detail.brief.total_budget_usd}</Badge>
                    )}
                    {detail.brief.testing_allowance_usd && (
                      <Badge variant="violet">Test Cap ${detail.brief.testing_allowance_usd}</Badge>
                    )}
                  </div>
                </div>

                <div className="mt-5 grid grid-cols-1 gap-4 border-t border-white/10 pt-4 sm:grid-cols-2">
                  <div>
                    <p className="text-[11px] uppercase tracking-wider text-slate-500">
                      Primary Metric Definition
                    </p>
                    <p className="mt-1 text-xs text-slate-300">
                      {detail.brief.primary_metric_desc}
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] uppercase tracking-wider text-slate-500">
                      Qualifying Outcome Window
                    </p>
                    <p className="mt-1 text-xs text-slate-300">
                      {detail.brief.qualifying_outcome_desc}
                    </p>
                  </div>
                </div>
              </Card>

              {/* Creatives Grid */}
              <div>
                <h3 className="mb-3 text-base font-semibold text-white">
                  Creative Variants & Peer Benchmarks ({detail.creatives.length})
                </h3>
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  {detail.creatives.map((cr) => {
                    const src = mediaUrl(cr.media_urls[0]);
                    return (
                      <Card key={cr.ad_id} className="space-y-3">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-sm font-semibold text-white">
                              {cr.ad_id}
                            </span>
                            <Badge variant={cr.ad_source === "peer" ? "warning" : "info"}>
                              {cr.ad_source}
                            </Badge>
                          </div>
                          <Badge>{cr.cta}</Badge>
                        </div>

                        {src ? (
                          <div className="overflow-hidden rounded-xl border border-white/10 bg-black/50">
                            {cr.media_type === "video" ? (
                              <video
                                src={src}
                                controls
                                className="h-48 w-full object-contain bg-black"
                              />
                            ) : (
                              <img
                                src={src}
                                alt={cr.ad_id}
                                className="h-48 w-full object-contain bg-black/40"
                              />
                            )}
                          </div>
                        ) : (
                          <div className="flex h-24 items-center justify-center rounded-xl border border-dashed border-white/10 text-xs text-slate-500">
                            <FileText className="mr-2 h-4 w-4" /> Text-only creative variant
                          </div>
                        )}

                        <p className="text-xs text-slate-300 line-clamp-3">
                          {cr.ad_copy || "No ad copy"}
                        </p>

                        <div className="grid grid-cols-3 gap-2 rounded-xl bg-white/[0.03] p-2.5 text-center text-xs">
                          <div>
                            <p className="text-slate-500">CTR</p>
                            <p className="font-semibold text-white">{cr.performance.ctr_pct}%</p>
                          </div>
                          <div>
                            <p className="text-slate-500">Outcomes</p>
                            <p className="font-semibold text-emerald-300">{cr.performance.outcomes}</p>
                          </div>
                          <div>
                            <p className="text-slate-500">Avg CPO</p>
                            <p className="font-semibold text-blue-300">
                              {cr.performance.avg_cpo_usd ? `$${cr.performance.avg_cpo_usd}` : "N/A"}
                            </p>
                          </div>
                        </div>

                        <div className="space-y-1.5">
                          <ScoreBar label="Creative Quality" value={cr.image_analysis.creative_quality_score} />
                          <ScoreBar
                            label="Story Impact"
                            value={cr.story_analysis.story_score}
                            color="bg-gradient-to-r from-violet-500 to-fuchsia-500"
                          />
                          <ScoreBar
                            label="Media / Video Impact"
                            value={cr.video_analysis.video_impact_score}
                            color="bg-gradient-to-r from-emerald-500 to-cyan-500"
                          />
                        </div>
                      </Card>
                    );
                  })}
                </div>
              </div>

              {/* Associated Cases */}
              <Card>
                <h3 className="mb-3 text-base font-semibold text-white">
                  Scored Marketing Requests ({detail.cases.length})
                </h3>
                <div className="space-y-2.5">
                  {detail.cases.slice(0, 10).map((cs) => (
                    <Link
                      key={cs.case_id}
                      href={`/decisions?case_id=${cs.case_id}`}
                      className="block rounded-xl border border-white/10 bg-white/[0.02] p-3 transition hover:border-blue-500/40 hover:bg-white/[0.04]"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-xs font-semibold text-blue-400">
                            {cs.case_id}
                          </span>
                          <Badge>{cs.objective}</Badge>
                          <span className="text-[11px] text-slate-500">as_of {cs.as_of}</span>
                        </div>
                        <div className="flex items-center gap-2 text-xs">
                          <span className="text-emerald-300 font-medium">
                            ${cs.allocated_usd} / ${cs.budget_usd}
                          </span>
                          <ArrowRight className="h-3.5 w-3.5 text-slate-400" />
                        </div>
                      </div>
                      <p className="mt-1.5 text-xs text-slate-300 line-clamp-2">{cs.rationale}</p>
                    </Link>
                  ))}
                </div>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
