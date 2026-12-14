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
import { Lightbulb, Trophy, Sparkles, TrendingUp } from "lucide-react";
import { fetchApi, mediaUrl } from "@/lib/api";
import { Badge, Card, SectionHeader } from "@/components/ui/primitives";

interface InsightsData {
  best_narratives: Array<{
    ad_id: string;
    campaign_id: string;
    brand: string;
    media_type: string;
    media_url: string | null;
    story_score: number;
    creative_quality_score: number;
    archetype: string;
    triggers: string[];
    persuasion_explanation: string;
    wins: number;
  }>;
  best_performing: Array<{
    ad_id: string;
    campaign_id: string;
    brand: string;
    cta: string;
    wins: number;
    avg_cpo_usd: number;
    ctr_pct: number;
    outcomes: number;
    story_score: number;
    creative_quality_score: number;
  }>;
  emotional_triggers: Array<{
    trigger: string;
    ads: number;
    total_wins: number;
    avg_story_score: number;
  }>;
  winning_structures: Array<{
    archetype: string;
    ads: number;
    total_wins: number;
    avg_creative_quality: number;
    avg_story_score: number;
  }>;
  creative_dna: Array<{
    characteristic: string;
    frequency: number;
    exposure_cases: number;
    winning_cases: number;
    win_rate_pct: number;
    avg_story_score: number;
    avg_allocation_usd: number;
    measurement_note: string;
  }>;
}

export default function InsightsPage() {
  const [data, setData] = useState<InsightsData | null>(null);

  useEffect(() => {
    fetchApi<InsightsData>("/api/insights").then(setData);
  }, []);

  if (!data) {
    return <div className="h-96 animate-pulse rounded-2xl bg-white/5" />;
  }

  return (
    <div className="space-y-8">
      <SectionHeader
        title="Cross-Campaign Strategist Insights"
        subtitle="Winning ad structures, top persuasive narratives, emotional trigger effectiveness, and cost-efficiency patterns"
      />

      {/* Charts: Emotional Triggers & Winning Structures */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <div className="mb-4 flex items-center gap-2">
            <Lightbulb className="h-5 w-5 text-amber-400" />
            <div>
              <h2 className="text-base font-semibold text-white">
                Emotional Trigger Win Volume
              </h2>
              <p className="text-xs text-slate-400">
                Total funded allocation wins across 500 cases by psychological trigger
              </p>
            </div>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.emotional_triggers}>
                <XAxis dataKey="trigger" tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <YAxis tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0F172A",
                    border: "1px solid rgba(255,255,255,0.12)",
                    borderRadius: "10px",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="total_wins" name="Funded Wins" fill="#F59E0B" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <div className="mb-4 flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-violet-400" />
            <div>
              <h2 className="text-base font-semibold text-white">
                Winning Narrative Archetypes
              </h2>
              <p className="text-xs text-slate-400">
                Structural patterns driving both Story Score and budget allocation wins
              </p>
            </div>
          </div>
          <div className="space-y-3">
            {data.winning_structures.map((s) => (
              <div
                key={s.archetype}
                className="rounded-xl border border-white/10 bg-white/[0.03] p-3.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium text-white text-sm">{s.archetype}</span>
                  <Badge variant="violet">{s.total_wins} funded wins</Badge>
                </div>
                <div className="mt-2 flex flex-wrap gap-4 text-xs text-slate-400">
                  <span>{s.ads} creatives</span>
                  <span>Avg Story: <strong className="text-violet-300">{s.avg_story_score}/10</strong></span>
                  <span>Avg Quality: <strong className="text-blue-300">{s.avg_creative_quality}/10</strong></span>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card>
        <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-white">Winning Creative DNA</h2>
            <p className="mt-1 text-xs text-slate-400">Cross-campaign prevalence, eligible-case win rate, narrative score, and average funded allocation.</p>
          </div>
          <Badge variant="info">Descriptive · not causal</Badge>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead><tr className="border-b border-white/10 text-slate-400">
              <th className="pb-3">Characteristic</th><th className="pb-3">Frequency</th><th className="pb-3">Eligible cases</th><th className="pb-3">Win rate</th><th className="pb-3">Avg story</th><th className="pb-3">Avg allocation</th>
            </tr></thead>
            <tbody className="divide-y divide-white/5">
              {data.creative_dna.map((pattern) => (
                <tr key={pattern.characteristic}>
                  <td className="py-3 font-medium text-white">{pattern.characteristic}<p className="mt-1 max-w-sm text-[10px] font-normal text-slate-500">{pattern.measurement_note}</p></td>
                  <td className="py-3 text-slate-300">{pattern.frequency} creatives</td>
                  <td className="py-3 text-slate-300">{pattern.exposure_cases}</td>
                  <td className="py-3 font-semibold text-emerald-300">{pattern.win_rate_pct}%</td>
                  <td className="py-3 text-violet-300">{pattern.avg_story_score}/10</td>
                  <td className="py-3 text-blue-200">${pattern.avg_allocation_usd}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Best Narratives */}
      <div>
        <div className="mb-4 flex items-center gap-2">
          <Trophy className="h-5 w-5 text-violet-400" />
          <h2 className="text-lg font-semibold text-white">Top Persuasive Narratives</h2>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {data.best_narratives.slice(0, 6).map((n) => {
            const src = mediaUrl(n.media_url);
            return (
              <Card key={n.ad_id} hover className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    {src && (
                      <div className="h-14 w-14 overflow-hidden rounded-xl border border-white/10 bg-black">
                        {n.media_type === "video" ? (
                          <video src={src} muted className="h-full w-full object-cover" />
                        ) : (
                          <img src={src} alt={n.ad_id} className="h-full w-full object-cover" />
                        )}
                      </div>
                    )}
                    <div>
                      <p className="font-semibold text-white">
                        {n.brand} · <span className="font-mono text-xs text-slate-400">{n.ad_id}</span>
                      </p>
                      <p className="text-xs text-violet-300">{n.archetype}</p>
                    </div>
                  </div>
                  <Badge variant="violet">Story {n.story_score}/10</Badge>
                </div>

                <p className="text-xs text-slate-300 leading-relaxed">{n.persuasion_explanation}</p>

                <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                  <div className="flex flex-wrap gap-1.5">
                    {n.triggers.map((t) => (
                      <Badge key={t} variant="info">{t}</Badge>
                    ))}
                  </div>
                  <span className="text-xs text-emerald-300 font-medium">{n.wins} allocation wins</span>
                </div>
              </Card>
            );
          })}
        </div>
      </div>

      {/* Best Performing Creatives Table */}
      <Card>
        <div className="mb-4 flex items-center gap-2">
          <TrendingUp className="h-5 w-5 text-emerald-400" />
          <h2 className="text-base font-semibold text-white">
            Most Efficient High-Volume Creatives
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-white/10 text-slate-400">
                <th className="pb-3">Creative</th>
                <th className="pb-3">CTA</th>
                <th className="pb-3">Funded Wins</th>
                <th className="pb-3">Avg CPO</th>
                <th className="pb-3">CTR</th>
                <th className="pb-3">Outcomes</th>
                <th className="pb-3">Story Score</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {data.best_performing.map((p) => (
                <tr key={p.ad_id} className="hover:bg-white/[0.02]">
                  <td className="py-3 font-medium text-white">
                    {p.brand} <span className="ml-1 font-mono text-slate-400">{p.ad_id}</span>
                  </td>
                  <td className="py-3 text-blue-300">{p.cta}</td>
                  <td className="py-3 font-semibold text-emerald-300">{p.wins}</td>
                  <td className="py-3 text-white">${p.avg_cpo_usd}</td>
                  <td className="py-3 text-slate-300">{p.ctr_pct}%</td>
                  <td className="py-3 text-slate-300">{p.outcomes}</td>
                  <td className="py-3 text-violet-300">{p.story_score}/10</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
