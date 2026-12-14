"use client";

import React, { useEffect, useState } from "react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { Sparkles, Eye, Video, BookOpen } from "lucide-react";
import { fetchApi, mediaUrl } from "@/lib/api";
import { Badge, Card, ScoreBar, SectionHeader } from "@/components/ui/primitives";

interface CreativeItem {
  ad_id: string;
  campaign_id: string;
  brand: string;
  ad_source: string;
  ad_copy: string;
  cta: string;
  media_type: string;
  media_urls: string[];
  image_analysis: {
    product_visibility: number;
    brand_visibility: number;
    logo_visibility: number;
    cta_visibility: number;
    text_density: number;
    visual_clarity: number;
    information_overload_risk: number;
    color_contrast: number;
    product_prominence: number;
    visual_hierarchy: number;
    creative_quality_score: number;
    detected_elements: string[];
    visual_summary: string;
    analysis_mode: string;
  };
  video_analysis: {
    opening_hook: number;
    product_appearance: number;
    brand_exposure_duration: number;
    cta_timing: number;
    engagement_moments: number;
    scene_transitions: number;
    product_demonstration: number;
    visual_storytelling: number;
    video_impact_score: number;
    peak_segment_ref: string | null;
    peak_segment_cta_rate: number | null;
    video_summary: string;
  };
  video_segments: Array<{
    segment_report_id: string;
    start_ms: number;
    end_ms: number;
    retention_pct: number;
    cta_rate_per_100: number;
  }>;
  story_analysis: {
    problem_presence: number;
    solution_presence: number;
    product_integration: number;
    transformation_before_after: number;
    emotional_triggers: string[];
    emotional_trigger_score: number;
    cta_strength: number;
    story_score: number;
    narrative_archetype: string;
    persuasion_explanation: string;
  };
  improvement_recommendations: Array<{ area: string; recommendation: string }>;
  improvement_impact_note: string;
}

export default function CreativesPage() {
  const [items, setItems] = useState<CreativeItem[]>([]);
  const [selected, setSelected] = useState<CreativeItem | null>(null);
  const [filterType, setFilterType] = useState<string>("all");
  const [search, setSearch] = useState<string>("");

  useEffect(() => {
    fetchApi<CreativeItem[]>("/api/creatives").then((res) => {
      setItems(res);
      if (res.length > 0) setSelected(res[0]);
    });
  }, []);

  const filtered = items.filter((c) => {
    if (filterType !== "all" && c.media_type !== filterType) return false;
    if (search) {
      const s = search.toLowerCase();
      return (
        c.ad_id.toLowerCase().includes(s) ||
        c.brand.toLowerCase().includes(s) ||
        c.campaign_id.toLowerCase().includes(s)
      );
    }
    return true;
  });

  const src = selected ? mediaUrl(selected.media_urls[0]) : null;

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Creative Intelligence"
        subtitle="Multimodal Image Quality (10 dims), Video Impact & Segment Telemetry (8 dims), and Story Impact Engine (6 narrative dims)"
        action={
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="text"
              placeholder="Search ad_id or brand..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="rounded-xl border border-white/10 bg-white/5 px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
            />
            {["all", "image", "video", "carousel", "text"].map((t) => (
              <button
                key={t}
                onClick={() => setFilterType(t)}
                className={`rounded-xl px-3 py-1.5 text-xs font-medium capitalize transition ${
                  filterType === t
                    ? "bg-blue-600 text-white"
                    : "bg-white/5 text-slate-400 hover:bg-white/10"
                }`}
              >
                {t}
              </button>
            ))}
          </div>
        }
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Creative Catalog Selector */}
        <Card className="lg:col-span-4 max-h-[82vh] overflow-y-auto space-y-2 p-3">
          {filtered.slice(0, 80).map((c) => {
            const active = selected?.ad_id === c.ad_id;
            return (
              <button
                key={c.ad_id}
                onClick={() => setSelected(c)}
                className={`w-full rounded-xl border p-3 text-left transition ${
                  active
                    ? "border-violet-500/40 bg-violet-500/15"
                    : "border-white/5 bg-white/[0.02] hover:bg-white/5"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-white text-sm">
                    {c.brand} <span className="font-mono text-xs text-slate-400">{c.ad_id}</span>
                  </span>
                  <Badge variant={c.media_type === "video" ? "violet" : "info"}>
                    {c.media_type}
                  </Badge>
                </div>
                <div className="mt-2 grid grid-cols-3 gap-2 text-[11px]">
                  <span className="text-slate-400">
                    Quality <strong className="text-white">{c.image_analysis.creative_quality_score}</strong>
                  </span>
                  <span className="text-slate-400">
                    Story <strong className="text-violet-300">{c.story_analysis.story_score}</strong>
                  </span>
                  <span className="text-slate-400">
                    Media <strong className="text-emerald-300">{c.video_analysis.video_impact_score}</strong>
                  </span>
                </div>
              </button>
            );
          })}
        </Card>

        {/* Detailed Multimodal Breakdown */}
        {selected && (
          <div className="lg:col-span-8 space-y-6">
            <Card>
              <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                <div className="overflow-hidden rounded-xl border border-white/10 bg-black/60 flex items-center justify-center min-h-[260px]">
                  {src && selected.media_type === "video" ? (
                    <video src={src} controls className="max-h-72 w-full object-contain" />
                  ) : src ? (
                    <img src={src} alt={selected.ad_id} className="max-h-72 w-full object-contain" />
                  ) : (
                    <p className="text-xs text-slate-500">Text-Only Creative Variant</p>
                  )}
                </div>

                <div className="space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h2 className="text-xl font-semibold text-white">
                        {selected.brand} · {selected.ad_id}
                      </h2>
                      <p className="text-xs text-slate-400">
                        {selected.campaign_id} · Mode: {selected.image_analysis.analysis_mode}
                      </p>
                    </div>
                    <Badge variant="violet">{selected.cta}</Badge>
                  </div>

                  <p className="rounded-xl border border-white/10 bg-white/[0.03] p-3 text-xs text-slate-300 leading-relaxed">
                    {selected.ad_copy || "No copy provided."}
                  </p>

                  <div className="grid grid-cols-3 gap-3 text-center">
                    <div className="rounded-xl border border-blue-500/20 bg-blue-500/10 p-3">
                      <p className="text-[11px] text-blue-200">Creative Quality</p>
                      <p className="mt-1 text-2xl font-bold text-white">
                        {selected.image_analysis.creative_quality_score}
                      </p>
                    </div>
                    <div className="rounded-xl border border-violet-500/20 bg-violet-500/10 p-3">
                      <p className="text-[11px] text-violet-200">Story Score</p>
                      <p className="mt-1 text-2xl font-bold text-white">
                        {selected.story_analysis.story_score}
                      </p>
                    </div>
                    <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-3">
                      <p className="text-[11px] text-emerald-200">Video Impact</p>
                      <p className="mt-1 text-2xl font-bold text-white">
                        {selected.video_analysis.video_impact_score}
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </Card>

            {/* Story Impact Analyzer Panel */}
            <Card className="border-violet-500/25">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <BookOpen className="h-5 w-5 text-violet-400" />
                  <h3 className="text-base font-semibold text-white">
                    Story Impact Analyzer — Narrative Understanding
                  </h3>
                </div>
                <Badge variant="violet">{selected.story_analysis.narrative_archetype}</Badge>
              </div>

              <p className="mb-4 rounded-xl bg-violet-500/10 border border-violet-500/20 p-3.5 text-sm text-slate-200 leading-relaxed">
                {selected.story_analysis.persuasion_explanation}
              </p>

              <div className="mb-4 flex flex-wrap gap-2">
                <span className="text-xs text-slate-400">Emotional Triggers:</span>
                {selected.story_analysis.emotional_triggers.map((t) => (
                  <Badge key={t} variant="info">
                    {t}
                  </Badge>
                ))}
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <ScoreBar label="1. Problem Presence" value={selected.story_analysis.problem_presence} />
                <ScoreBar label="2. Solution Presence" value={selected.story_analysis.solution_presence} />
                <ScoreBar label="3. Product Integration" value={selected.story_analysis.product_integration} />
                <ScoreBar label="4. Transformation (Before → After)" value={selected.story_analysis.transformation_before_after} />
                <ScoreBar label="5. Emotional Trigger Density" value={selected.story_analysis.emotional_trigger_score} />
                <ScoreBar label="6. CTA Persuasion Strength" value={selected.story_analysis.cta_strength} />
              </div>
            </Card>

            <Card className="border-amber-500/20">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-white">Creative Improvement Recommendations</h3>
                <Badge variant="warning">Designer guidance</Badge>
              </div>
              <div className="mb-3 flex gap-4 text-xs text-slate-400">
                <span>Current Story Score: <strong className="text-violet-200">{selected.story_analysis.story_score}/10</strong></span>
                <span>Creative Score: <strong className="text-blue-200">{selected.image_analysis.creative_quality_score}/10</strong></span>
              </div>
              <div className="grid gap-2 sm:grid-cols-2">
                {selected.improvement_recommendations.map((item) => (
                  <div key={item.area} className="rounded-xl border border-white/5 bg-white/[0.03] p-3">
                    <p className="text-xs font-semibold text-amber-200">{item.area}</p>
                    <p className="mt-1 text-xs leading-relaxed text-slate-300">{item.recommendation}</p>
                  </div>
                ))}
              </div>
              <p className="mt-3 text-[11px] text-slate-500">{selected.improvement_impact_note}</p>
            </Card>

            {/* Image & Video Sub-dimensions */}
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <Card>
                <div className="mb-3 flex items-center gap-2">
                  <Eye className="h-4 w-4 text-blue-400" />
                  <h3 className="text-sm font-semibold text-white">
                    Image / Visual Quality Breakdown
                  </h3>
                </div>
                <p className="mb-3 text-xs text-slate-400">{selected.image_analysis.visual_summary}</p>
                <div className="space-y-2.5">
                  <ScoreBar label="Product Visibility" value={selected.image_analysis.product_visibility} />
                  <ScoreBar label="Brand Visibility" value={selected.image_analysis.brand_visibility} />
                  <ScoreBar label="Logo Visibility" value={selected.image_analysis.logo_visibility} />
                  <ScoreBar label="CTA Visibility" value={selected.image_analysis.cta_visibility} />
                  <ScoreBar label="Visual Clarity" value={selected.image_analysis.visual_clarity} />
                  <ScoreBar label="Color Contrast" value={selected.image_analysis.color_contrast} />
                  <ScoreBar label="Visual Hierarchy" value={selected.image_analysis.visual_hierarchy} />
                </div>
              </Card>

              <Card>
                <div className="mb-3 flex items-center gap-2">
                  <Video className="h-4 w-4 text-emerald-400" />
                  <h3 className="text-sm font-semibold text-white">
                    Video Creative Breakdown
                  </h3>
                </div>
                <p className="mb-3 text-xs text-slate-400">{selected.video_analysis.video_summary}</p>
                <div className="space-y-2.5">
                  <ScoreBar label="Opening Hook" value={selected.video_analysis.opening_hook} color="bg-emerald-500" />
                  <ScoreBar label="Product Appearance" value={selected.video_analysis.product_appearance} color="bg-emerald-500" />
                  <ScoreBar label="Brand Exposure Duration" value={selected.video_analysis.brand_exposure_duration} color="bg-emerald-500" />
                  <ScoreBar label="CTA Timing" value={selected.video_analysis.cta_timing} color="bg-emerald-500" />
                  <ScoreBar label="Engagement Moments" value={selected.video_analysis.engagement_moments} color="bg-emerald-500" />
                  <ScoreBar label="Product Demonstration" value={selected.video_analysis.product_demonstration} color="bg-emerald-500" />
                  <ScoreBar label="Visual Storytelling" value={selected.video_analysis.visual_storytelling} color="bg-emerald-500" />
                </div>

                {selected.video_segments.length > 0 && (
                  <div className="mt-4 pt-4 border-t border-white/10">
                    <p className="mb-2 text-xs font-medium text-slate-300">
                      Video Segment CTA Click Rate / 100 Playbacks
                    </p>
                    <div className="h-36 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <AreaChart
                          data={selected.video_segments.map((s) => ({
                            window: `${(s.start_ms / 1000).toFixed(1)}s`,
                            ctaRate: s.cta_rate_per_100,
                            retention: s.retention_pct,
                          }))}
                        >
                          <XAxis dataKey="window" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                          <YAxis tick={{ fill: "#94A3B8", fontSize: 10 }} />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: "#0F172A",
                              border: "1px solid rgba(255,255,255,0.12)",
                              borderRadius: "10px",
                              fontSize: "11px",
                            }}
                          />
                          <Area type="monotone" dataKey="ctaRate" stroke="#10B981" fill="#10B98133" />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                )}
              </Card>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
