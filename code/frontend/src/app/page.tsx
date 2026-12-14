"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  Layers,
  CheckCircle2,
  DollarSign,
  Sparkles,
  ArrowUpRight,
  Film,
  ImageIcon,
  FileText,
} from "lucide-react";
import { fetchApi, mediaUrl } from "@/lib/api";
import { Badge, Card, ScoreBar, SectionHeader, StatTile } from "@/components/ui/primitives";

interface DashboardData {
  kpis: {
    total_campaigns: number;
    total_requests: number;
    total_budget_usd: number;
    recommended_spend_usd: number;
    unallocated_reserve_usd: number;
    utilization_pct: number;
    avg_creative_quality: number;
    avg_story_score: number;
    avg_confidence: number;
  };
  campaign_rankings: Array<{
    campaign_id: string;
    brand: string;
    title: string;
    requests: number;
    budget_usd: number;
    allocated_usd: number;
    unallocated_usd: number;
    utilization_pct: number;
    final_score: number;
    story_score: number;
    creative_score: number;
  }>;
  top_creatives: Array<{
    ad_id: string;
    campaign_id: string;
    brand: string;
    media_type: string;
    media_url: string | null;
    cta: string;
    wins: number;
    allocated_total_usd: number;
    creative_quality_score: number;
    story_score: number;
    video_impact_score: number;
    avg_cpo_usd: number | null;
    ctr_pct: number;
  }>;
  objective_breakdown: Array<{ objective: string; count: number }>;
}

const PIE_COLORS = ["#3B82F6", "#8B5CF6", "#10B981"];

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchApi<DashboardData>("/api/dashboard")
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (error) {
    return (
      <Card className="border-rose-500/30 bg-rose-500/10 text-rose-200">
        Backend connection error: {error}. Ensure FastAPI is running on port 8000.
      </Card>
    );
  }

  if (!data) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-10 w-72 rounded-xl bg-white/5" />
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-32 rounded-2xl bg-white/5" />
          ))}
        </div>
        <div className="h-96 rounded-2xl bg-white/5" />
      </div>
    );
  }

  const { kpis, campaign_rankings, top_creatives, objective_breakdown } = data;

  return (
    <div className="space-y-8">
      <SectionHeader
        title="Executive Strategy Overview"
        subtitle="Multimodal AI Marketing Strategist across 30 client campaigns and 500 budget allocation decisions"
        action={
          <div className="flex items-center gap-2">
            <Badge variant="success">Confidence {kpis.avg_confidence}%</Badge>
            <Link
              href="/decisions"
              className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-medium text-white shadow-lg shadow-blue-600/25 transition hover:bg-blue-500"
            >
              Open Decision Center
              <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        }
      />

      {/* Top KPI Row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatTile
          label="Total Campaigns"
          value={kpis.total_campaigns}
          subtext={`${kpis.total_requests} scored requests analyzed`}
          icon={<Layers className="h-5 w-5 text-blue-400" />}
          accent="from-blue-500/30 to-cyan-500/10"
        />
        <StatTile
          label="Budget Recommended"
          value={`$${kpis.recommended_spend_usd.toLocaleString()}`}
          subtext={`${kpis.utilization_pct}% of $${kpis.total_budget_usd.toLocaleString()} ($${kpis.unallocated_reserve_usd.toLocaleString()} held)`}
          icon={<DollarSign className="h-5 w-5 text-emerald-400" />}
          accent="from-emerald-500/30 to-teal-500/10"
        />
        <StatTile
          label="Avg Story Score"
          value={`${kpis.avg_story_score}/10`}
          subtext={`Creative Quality avg ${kpis.avg_creative_quality}/10`}
          icon={<Sparkles className="h-5 w-5 text-violet-400" />}
          accent="from-violet-500/30 to-fuchsia-500/10"
        />
        <StatTile
          label="Constraint Integrity"
          value="100%"
          subtext={`Avg confidence ${kpis.avg_confidence}/100 across all plans`}
          icon={<CheckCircle2 className="h-5 w-5 text-amber-400" />}
          accent="from-amber-500/30 to-orange-500/10"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-white">
                Campaign Strategy Rankings & Budget Allocation
              </h2>
              <p className="text-xs text-slate-400">
                Top 12 campaigns by Weighted Final Campaign Score (40/20/20/10/10)
              </p>
            </div>
            <Link href="/campaigns" className="text-xs text-blue-400 hover:text-blue-300">
              Explore all 30 →
            </Link>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={campaign_rankings.slice(0, 12)}>
                <XAxis
                  dataKey="brand"
                  tick={{ fill: "#94A3B8", fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fill: "#94A3B8", fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0F172A",
                    border: "1px solid rgba(255,255,255,0.12)",
                    borderRadius: "12px",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="final_score" name="Final Score" fill="#3B82F6" radius={[6, 6, 0, 0]} />
                <Bar dataKey="utilization_pct" name="Budget Util %" fill="#8B5CF6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h2 className="text-base font-semibold text-white">Request Objectives Mix</h2>
          <p className="text-xs text-slate-400">
            Distribution of 500 marketing requests by optimization goal
          </p>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={objective_breakdown}
                  dataKey="count"
                  nameKey="objective"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={80}
                  paddingAngle={4}
                >
                  {objective_breakdown.map((_, idx) => (
                    <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0F172A",
                    border: "1px solid rgba(255,255,255,0.12)",
                    borderRadius: "12px",
                    fontSize: "12px",
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-2">
            {objective_breakdown.map((o, i) => (
              <div key={o.objective} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span
                    className="h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: PIE_COLORS[i % PIE_COLORS.length] }}
                  />
                  <span className="text-slate-300 font-mono">{o.objective}</span>
                </div>
                <span className="font-semibold text-white">{o.count} cases</span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* Top Performing Creatives */}
      <div>
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-white">
              Top Performing Funded Creatives
            </h2>
            <p className="text-xs text-slate-400">
              Ranked by funding frequency, narrative persuasion, and creative quality
            </p>
          </div>
          <Link href="/creatives" className="text-xs text-blue-400 hover:text-blue-300">
            Open Creative Intelligence →
          </Link>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {top_creatives.slice(0, 6).map((c) => {
            const src = mediaUrl(c.media_url);
            return (
              <Card key={c.ad_id} hover className="flex flex-col justify-between gap-4">
                <div className="flex items-start gap-4">
                  <div className="relative h-20 w-20 shrink-0 overflow-hidden rounded-xl border border-white/10 bg-slate-900">
                    {src && c.media_type === "video" ? (
                      <video
                        src={src}
                        muted
                        playsInline
                        className="h-full w-full object-cover"
                      />
                    ) : src ? (
                      <img
                        src={src}
                        alt={c.ad_id}
                        className="h-full w-full object-cover"
                      />
                    ) : (
                      <div className="flex h-full w-full items-center justify-center text-slate-500">
                        <FileText className="h-6 w-6" />
                      </div>
                    )}
                    <span className="absolute bottom-1 right-1 rounded bg-black/75 p-1 text-white">
                      {c.media_type === "video" ? (
                        <Film className="h-3 w-3" />
                      ) : (
                        <ImageIcon className="h-3 w-3" />
                      )}
                    </span>
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-white">{c.brand}</span>
                      <Badge variant="success">{c.wins} wins</Badge>
                    </div>
                    <p className="text-xs text-slate-400 font-mono">
                      {c.ad_id} · {c.campaign_id}
                    </p>
                    <p className="mt-1.5 text-xs text-slate-300">
                      Funded{" "}
                      <span className="font-semibold text-emerald-300">
                        ${c.allocated_total_usd.toLocaleString()}
                      </span>{" "}
                      · CTA: <span className="text-blue-300">{c.cta}</span>
                    </p>
                  </div>
                </div>

                <div className="space-y-2 pt-1">
                  <ScoreBar label="Story Score" value={c.story_score} />
                  <ScoreBar
                    label="Creative Quality"
                    value={c.creative_quality_score}
                    color="bg-gradient-to-r from-emerald-500 to-teal-400"
                  />
                </div>
              </Card>
            );
          })}
        </div>
      </div>

      {/* Campaign Rankings Table */}
      <Card>
        <h2 className="mb-4 text-base font-semibold text-white">
          Full Campaign Leaderboard
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-white/10 text-slate-400">
                <th className="pb-3 font-medium">Campaign</th>
                <th className="pb-3 font-medium">Requests</th>
                <th className="pb-3 font-medium">Recommended Spend</th>
                <th className="pb-3 font-medium">Unallocated</th>
                <th className="pb-3 font-medium">Creative Quality</th>
                <th className="pb-3 font-medium">Story Score</th>
                <th className="pb-3 font-medium">Final Score</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {campaign_rankings.slice(0, 15).map((r) => (
                <tr key={r.campaign_id} className="hover:bg-white/[0.02]">
                  <td className="py-3">
                    <Link
                      href={`/campaigns?id=${r.campaign_id}`}
                      className="font-medium text-white hover:text-blue-400"
                    >
                      {r.brand}
                    </Link>
                    <span className="ml-2 font-mono text-[11px] text-slate-500">
                      {r.campaign_id}
                    </span>
                  </td>
                  <td className="py-3 text-slate-300">{r.requests}</td>
                  <td className="py-3 font-medium text-emerald-300">
                    ${r.allocated_usd.toLocaleString()} ({r.utilization_pct}%)
                  </td>
                  <td className="py-3 text-slate-400">${r.unallocated_usd.toLocaleString()}</td>
                  <td className="py-3 text-slate-200">{r.creative_score}/10</td>
                  <td className="py-3 text-violet-300">{r.story_score}/10</td>
                  <td className="py-3">
                    <Badge variant="info">{r.final_score}/100</Badge>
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
