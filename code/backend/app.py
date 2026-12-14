"""Production FastAPI server exposing all 10 AI Marketing Strategist modules & media assets."""

from __future__ import annotations

import csv
import json
import sys
import zipfile
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

CODE_DIR = Path(__file__).resolve().parent.parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from agent.campaign_engine import load_all_briefs, understand_campaign
from agent.config import DATASET_DIR, GEMINI_API_KEY, MEDIA_DIR, OPENAI_API_KEY, REPO_ROOT
from agent.image_analyzer import analyze_image_creative
from agent.models import DecisionPlan, MarketingRequest, TokenUsageStats
from agent.orchestrator import run_case
from agent.output_generator import (
    load_requests_csv,
    validate_output_csv,
    write_output_csv,
)
from agent.sql_engine import get_sql_store
from agent.story_analyzer import analyze_story_impact
from agent.video_analyzer import analyze_video_creative
from evaluation.main import evaluate_single_row, run_evaluation, write_usage_report
from backend.enhancements import build_case_enhancements, creative_improvements

app = FastAPI(
    title="OrchestrateAI — Multimodal Marketing Decision Strategist",
    version="1.0.0",
    description="LangGraph + FastAPI AI Marketing Decision Agent for HackerRank Orchestrate",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if MEDIA_DIR.exists():
    app.mount("/media", StaticFiles(directory=str(MEDIA_DIR)), name="media")


@lru_cache(maxsize=1)
def _load_requests_map() -> dict[str, MarketingRequest]:
    reqs = load_requests_csv(DATASET_DIR / "marketing_requests.csv")
    return {r.case_id: r for r in reqs}


@lru_cache(maxsize=1)
def _get_cached_plans() -> dict[str, DecisionPlan]:
    """Run and cache all 500 LangGraph DecisionPlans in memory on startup/first call."""
    reqs = list(_load_requests_map().values())
    plans: dict[str, DecisionPlan] = {}
    for req in reqs:
        plan = run_case(req)
        plans[req.case_id] = plan
    return plans


@lru_cache(maxsize=1)
def _get_creative_catalog() -> list[dict[str, Any]]:
    """Analyze and cache Creative Quality, Video Impact, and Story Impact for all 221 ads."""
    store = get_sql_store()
    briefs = load_all_briefs()
    catalog: list[dict[str, Any]] = []

    # Aggregate historical delivery performance per ad
    perf_by_ad: dict[str, dict[str, float]] = {}
    for d in store.deliveries_by_id.values():
        aid = d["ad_id"]
        p = perf_by_ad.setdefault(aid, {"spend": 0.0, "impressions": 0.0, "clicks": 0.0, "outcomes": 0.0, "deliveries": 0.0})
        p["spend"] += float(d["spend_usd"])
        p["impressions"] += float(d["impressions"])
        p["clicks"] += float(d["clicks"])
        p["deliveries"] += 1.0
        for o in store.outcomes_by_delivery.get(d["delivery_id"], []):
            if o["stage"] == "outcome" and o["count"] is not None:
                p["outcomes"] += float(o["count"])

    for ad_id, ad in sorted(store.ads_by_id.items()):
        brief = briefs.get(ad["campaign_id"])
        # Gather any video segments linked to deliveries of this ad
        segs = []
        for d in store.deliveries_by_id.values():
            if d["ad_id"] == ad_id:
                segs.extend(store.video_segments_by_delivery.get(d["delivery_id"], []))

        img_s = analyze_image_creative(ad)
        vid_s, seg_insights = analyze_video_creative(ad, segs)
        story_s = analyze_story_impact(ad, brief.summary if brief else "", img_s, vid_s)

        raw_media = (ad.get("media_path") or "").strip()
        media_files = [m.strip() for m in raw_media.splitlines() if m.strip()]
        media_urls = [
            "/" + m if m.startswith("media/") else f"/media/{m}"
            for m in media_files
        ]
        media_type = "text"
        if media_files:
            media_type = "video" if media_files[0].endswith(".mp4") else ("carousel" if len(media_files) > 1 else "image")

        p = perf_by_ad.get(ad_id, {"spend": 0.0, "impressions": 0.0, "clicks": 0.0, "outcomes": 0.0, "deliveries": 0.0})
        ctr = round((p["clicks"] / p["impressions"]) * 100.0, 2) if p["impressions"] > 0 else 0.0
        cpo = round(p["spend"] / p["outcomes"], 2) if p["outcomes"] > 0 else None

        catalog.append({
            "ad_id": ad_id,
            "campaign_id": ad["campaign_id"],
            "brand": ad["brand"],
            "ad_source": ad["ad_source"],
            "ad_copy": ad.get("ad_copy") or "",
            "cta": ad.get("cta") or "None",
            "media_type": media_type,
            "media_files": media_files,
            "media_urls": media_urls,
            "image_analysis": img_s.model_dump(),
            "video_analysis": vid_s.model_dump(),
            "video_segments": [s.model_dump() for s in seg_insights[:12]],
            "story_analysis": story_s.model_dump(),
            "improvement_recommendations": creative_improvements({
                "image_analysis": img_s.model_dump(),
                "video_analysis": vid_s.model_dump(),
                "story_analysis": story_s.model_dump(),
            }),
            "improvement_impact_note": "Recommendations are score-guided; validate lift with a controlled test.",
            "performance": {
                "deliveries": int(p["deliveries"]),
                "spend_usd": round(p["spend"], 2),
                "impressions": int(p["impressions"]),
                "clicks": int(p["clicks"]),
                "ctr_pct": ctr,
                "outcomes": int(p["outcomes"]),
                "avg_cpo_usd": cpo,
            },
        })
    return catalog


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "vision_provider": "gemini" if GEMINI_API_KEY else ("openai" if OPENAI_API_KEY else "cv+verified-multimodal"),
        "requests_count": len(_load_requests_map()),
        "campaigns_count": len(load_all_briefs()),
    }


@app.get("/api/dashboard")
def get_dashboard() -> dict[str, Any]:
    plans = _get_cached_plans()
    reqs = _load_requests_map()
    creatives = _get_creative_catalog()
    briefs = load_all_briefs()

    total_budget = sum(r.budget_usd for r in reqs.values())
    total_allocated = sum(sum(float(a.allocation_usd) for a in p.allocations) for p in plans.values())
    total_unallocated = sum(float(p.unallocated_budget_usd) for p in plans.values())
    avg_confidence = round(sum(p.confidence_score for p in plans.values()) / max(1, len(plans)), 1)

    camp_creatives = [c for c in creatives if c["ad_source"] == "campaign"]
    avg_creative_q = round(sum(c["image_analysis"]["creative_quality_score"] for c in camp_creatives) / max(1, len(camp_creatives)), 2)
    avg_story = round(sum(c["story_analysis"]["story_score"] for c in camp_creatives) / max(1, len(camp_creatives)), 2)

    # Campaign rankings aggregation
    by_camp: dict[str, dict[str, Any]] = {}
    for cid, brief in briefs.items():
        by_camp[cid] = {
            "campaign_id": cid,
            "brand": brief.brand,
            "title": brief.title,
            "requests": 0,
            "budget_usd": 0.0,
            "allocated_usd": 0.0,
            "unallocated_usd": 0.0,
            "avg_final_score": [],
            "avg_story_score": [],
            "avg_creative_score": [],
        }
    for case_id, plan in plans.items():
        r = reqs[case_id]
        bc = by_camp[r.campaign_id]
        bc["requests"] += 1
        bc["budget_usd"] += r.budget_usd
        bc["allocated_usd"] += sum(float(a.allocation_usd) for a in plan.allocations)
        bc["unallocated_usd"] += float(plan.unallocated_budget_usd)
        if plan.ranked_candidates:
            bc["avg_final_score"].append(plan.ranked_candidates[0].final_campaign_score)

    for c in camp_creatives:
        bc = by_camp.get(c["campaign_id"])
        if bc:
            bc["avg_story_score"].append(c["story_analysis"]["story_score"])
            bc["avg_creative_score"].append(c["image_analysis"]["creative_quality_score"])

    campaign_rankings = []
    for cid, bc in by_camp.items():
        fs = round(sum(bc["avg_final_score"]) / max(1, len(bc["avg_final_score"])), 1)
        ss = round(sum(bc["avg_story_score"]) / max(1, len(bc["avg_story_score"])), 2)
        cs = round(sum(bc["avg_creative_score"]) / max(1, len(bc["avg_creative_score"])), 2)
        campaign_rankings.append({
            "campaign_id": cid,
            "brand": bc["brand"],
            "title": bc["title"],
            "requests": bc["requests"],
            "budget_usd": round(bc["budget_usd"], 2),
            "allocated_usd": round(bc["allocated_usd"], 2),
            "unallocated_usd": round(bc["unallocated_usd"], 2),
            "utilization_pct": round((bc["allocated_usd"] / max(1.0, bc["budget_usd"])) * 100.0, 1),
            "final_score": fs,
            "story_score": ss,
            "creative_score": cs,
        })
    campaign_rankings.sort(key=lambda x: x["final_score"], reverse=True)

    # Top performing creatives (by win frequency + story/creative quality)
    win_counts: dict[str, int] = {}
    win_spend: dict[str, float] = {}
    for p in plans.values():
        for a in p.allocations:
            win_counts[a.ad_variant_id] = win_counts.get(a.ad_variant_id, 0) + 1
            win_spend[a.ad_variant_id] = win_spend.get(a.ad_variant_id, 0.0) + float(a.allocation_usd)

    top_creatives = []
    for c in camp_creatives:
        aid = c["ad_id"]
        if aid in win_counts:
            top_creatives.append({
                "ad_id": aid,
                "campaign_id": c["campaign_id"],
                "brand": c["brand"],
                "media_type": c["media_type"],
                "media_url": c["media_urls"][0] if c["media_urls"] else None,
                "cta": c["cta"],
                "wins": win_counts[aid],
                "allocated_total_usd": round(win_spend[aid], 2),
                "creative_quality_score": c["image_analysis"]["creative_quality_score"],
                "story_score": c["story_analysis"]["story_score"],
                "video_impact_score": c["video_analysis"]["video_impact_score"],
                "avg_cpo_usd": c["performance"]["avg_cpo_usd"],
                "ctr_pct": c["performance"]["ctr_pct"],
            })
    top_creatives.sort(key=lambda x: (x["wins"], x["story_score"]), reverse=True)

    return {
        "kpis": {
            "total_campaigns": len(briefs),
            "total_requests": len(plans),
            "total_budget_usd": round(total_budget, 2),
            "recommended_spend_usd": round(total_allocated, 2),
            "unallocated_reserve_usd": round(total_unallocated, 2),
            "utilization_pct": round((total_allocated / max(1.0, total_budget)) * 100.0, 1),
            "avg_creative_quality": avg_creative_q,
            "avg_story_score": avg_story,
            "avg_confidence": avg_confidence,
        },
        "campaign_rankings": campaign_rankings,
        "top_creatives": top_creatives[:12],
        "objective_breakdown": [
            {"objective": "cost_per_outcome", "count": sum(1 for r in reqs.values() if r.objective == "cost_per_outcome")},
            {"objective": "net_value", "count": sum(1 for r in reqs.values() if r.objective == "net_value")},
            {"objective": "max_confirmed_outcomes", "count": sum(1 for r in reqs.values() if r.objective == "max_confirmed_outcomes")},
        ],
    }


@app.get("/api/campaigns")
def list_campaigns() -> list[dict[str, Any]]:
    dash = get_dashboard()
    briefs = load_all_briefs()
    creatives = _get_creative_catalog()
    out = []
    for item in dash["campaign_rankings"]:
        cid = item["campaign_id"]
        b = briefs[cid]
        ads_for_c = [c for c in creatives if c["campaign_id"] == cid]
        out.append({
            **item,
            "summary": b.summary,
            "primary_metric_desc": b.primary_metric_desc,
            "total_brief_budget_usd": b.total_budget_usd,
            "testing_allowance_usd": b.testing_allowance_usd,
            "ads_count": len(ads_for_c),
        })
    out.sort(key=lambda x: x["campaign_id"])
    return out


@app.get("/api/campaigns/{campaign_id}")
def get_campaign_detail(campaign_id: str) -> dict[str, Any]:
    briefs = load_all_briefs()
    if campaign_id not in briefs:
        raise HTTPException(status_code=404, detail="Campaign not found")
    brief = briefs[campaign_id]
    creatives = [c for c in _get_creative_catalog() if c["campaign_id"] == campaign_id]
    reqs = [r for r in _load_requests_map().values() if r.campaign_id == campaign_id]
    plans = _get_cached_plans()

    cases = []
    for r in reqs:
        p = plans[r.case_id]
        cases.append({
            "case_id": r.case_id,
            "question": r.question,
            "as_of": r.as_of,
            "budget_usd": r.budget_usd,
            "objective": r.objective,
            "allocated_usd": sum(float(a.allocation_usd) for a in p.allocations),
            "unallocated_budget_usd": p.unallocated_budget_usd,
            "allocations": [a.model_dump() for a in p.allocations],
            "rationale": p.rationale,
            "confidence_score": p.confidence_score,
        })

    return {
        "brief": brief.model_dump(),
        "creatives": creatives,
        "cases": cases,
    }


@app.get("/api/creatives")
def list_creatives(
    campaign_id: Optional[str] = Query(default=None),
    media_type: Optional[str] = Query(default=None),
    ad_source: Optional[str] = Query(default=None),
) -> list[dict[str, Any]]:
    items = _get_creative_catalog()
    if campaign_id:
        items = [c for c in items if c["campaign_id"] == campaign_id]
    if media_type:
        items = [c for c in items if c["media_type"] == media_type]
    if ad_source:
        items = [c for c in items if c["ad_source"] == ad_source]
    return items


@app.get("/api/decisions")
def list_decisions(
    campaign_id: Optional[str] = Query(default=None),
    objective: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    reqs = list(_load_requests_map().values())
    plans = _get_cached_plans()
    briefs = load_all_briefs()

    filtered = []
    for r in reqs:
        if campaign_id and r.campaign_id != campaign_id:
            continue
        if objective and r.objective != objective:
            continue
        if search:
            s_l = search.lower()
            if s_l not in r.case_id.lower() and s_l not in r.question.lower() and s_l not in r.campaign_id.lower():
                continue
        p = plans[r.case_id]
        alloc_sum = sum(float(a.allocation_usd) for a in p.allocations)
        top_cand = p.ranked_candidates[0] if p.ranked_candidates else None
        filtered.append({
            "case_id": r.case_id,
            "campaign_id": r.campaign_id,
            "brand": briefs[r.campaign_id].brand if r.campaign_id in briefs else r.campaign_id,
            "as_of": r.as_of,
            "objective": r.objective,
            "budget_usd": r.budget_usd,
            "allocated_usd": round(alloc_sum, 2),
            "unallocated_budget_usd": p.unallocated_budget_usd,
            "allocations": [a.model_dump() for a in p.allocations],
            "top_score": top_cand.final_campaign_score if top_cand else 0.0,
            "confidence_score": p.confidence_score,
            "has_ab_test": len(p.ab_test_findings) > 0,
            "has_creative_rec": len(p.creative_recommendations) > 0,
            "question": r.question,
            "rationale": p.rationale,
        })

    return {
        "total": len(filtered),
        "items": filtered[offset : offset + limit],
    }


@app.get("/api/decisions/{case_id}")
def get_decision_detail(case_id: str) -> dict[str, Any]:
    reqs = _load_requests_map()
    if case_id not in reqs:
        raise HTTPException(status_code=404, detail="Case not found")
    req = reqs[case_id]
    ctx = understand_campaign(req)
    plan = _get_cached_plans()[case_id]
    creatives_map = {c["ad_id"]: c for c in _get_creative_catalog()}

    # Enrich ranked candidates with creative & story details
    enriched_candidates = []
    for c in plan.ranked_candidates:
        cr = creatives_map.get(c.ad_id)
        enriched_candidates.append({
            **c.model_dump(),
            "creative": cr,
        })

    # Live evaluation check
    row_dict = {
        "case_id": plan.case_id,
        "allocations_json": json.dumps([a.model_dump() for a in plan.allocations]),
        "unallocated_budget_usd": str(plan.unallocated_budget_usd),
        "decision_metrics_json": json.dumps(plan.decision_metrics),
        "creative_recommendations_json": json.dumps(plan.creative_recommendations),
        "comparisons_json": json.dumps(plan.comparisons),
        "evidence_refs_json": json.dumps(plan.evidence_refs),
        "rationale": plan.rationale,
    }
    eval_verdict = evaluate_single_row(row_dict, req)

    trace = list(plan.agent_trace)
    trace.append({
        "step": 10,
        "name": "Evaluation Passed" if eval_verdict.get("verdict") == "PASS" else "Evaluation Needs Review",
        "agent": "Evaluation Agent",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "passed" if eval_verdict.get("verdict") == "PASS" else "review",
        "output": eval_verdict,
        "evidence_refs": [str(x.get("source_id")) for x in plan.evidence_refs if x.get("source_id")],
    })
    detail = {
        "context": ctx.model_dump(),
        "plan": {
            "case_id": plan.case_id,
            "campaign_id": plan.campaign_id,
            "allocations": [a.model_dump() for a in plan.allocations],
            "unallocated_budget_usd": plan.unallocated_budget_usd,
            "decision_metrics": plan.decision_metrics,
            "creative_recommendations": plan.creative_recommendations,
            "comparisons": plan.comparisons,
            "evidence_refs": plan.evidence_refs,
            "rationale": plan.rationale,
            "strategist_summary": plan.strategist_summary,
            "confidence_score": plan.confidence_score,
            "agent_trace": trace,
        },
        "ranked_candidates": enriched_candidates,
        "evaluation": eval_verdict,
    }
    detail.update(build_case_enhancements(ctx.model_dump(), detail["plan"], enriched_candidates, eval_verdict))
    return detail


@app.get("/api/decisions/{case_id}/report.md")
def download_executive_report(case_id: str) -> Response:
    detail = get_decision_detail(case_id)
    brief = detail["executive_brief"]
    why_lines = "\n".join(f"- {item}" for item in brief["why_selected"])
    refs = "\n".join(
        f"- `{item['source_id']}` — {item['detail']}"
        for item in detail["plan"]["evidence_refs"][:12]
    ) or "- No evidence references available."
    expected = (
        f"{brief['expected_outcome']} {brief['expected_outcome_label']}"
        if brief["expected_outcome"] is not None
        else "Not projected: confirmed outcome data is insufficient."
    )
    markdown = (
        f"# Executive Campaign Brief — {brief['campaign']}\n\n"
        f"**Case:** {brief['case_id']}  \n"
        f"**Decision:** {brief['decision']}  \n"
        f"**Budget:** ${brief['budget_usd']:,.2f} of ${brief['requested_budget_usd']:,.2f}  \n"
        f"**Decision confidence:** {brief['confidence_pct']}%\n\n"
        f"## Why selected\n{why_lines}\n\n"
        f"## Expected outcome\n{expected}\n\n"
        f"*{brief['expected_outcome_basis']}*\n\n"
        f"## Strategic insight\n{brief['key_strategic_insight']}\n\n"
        f"## Next recommended action\n{brief['next_recommended_action']}\n\n"
        f"## Top evidence\n{refs}\n\n"
        f"## Rationale\n{brief['rationale']}\n"
    )
    return Response(
        content=markdown,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{case_id}-executive-brief.md"'},
    )


@app.post("/api/decisions/{case_id}/rerun")
def rerun_decision(case_id: str, use_live_vision: bool = False) -> dict[str, Any]:
    reqs = _load_requests_map()
    if case_id not in reqs:
        raise HTTPException(status_code=404, detail="Case not found")
    tracker = TokenUsageStats()
    plan = run_case(reqs[case_id], token_tracker=tracker, use_live_vision=use_live_vision)
    return {
        "case_id": case_id,
        "token_usage": tracker.model_dump(),
        "plan": plan.model_dump(),
    }


@app.get("/api/insights")
def get_insights() -> dict[str, Any]:
    creatives = [c for c in _get_creative_catalog() if c["ad_source"] == "campaign"]
    plans = _get_cached_plans()

    win_counts: dict[str, int] = {}
    for p in plans.values():
        for a in p.allocations:
            win_counts[a.ad_variant_id] = win_counts.get(a.ad_variant_id, 0) + 1

    # Best narratives
    best_narratives = sorted(
        creatives,
        key=lambda c: (c["story_analysis"]["story_score"], win_counts.get(c["ad_id"], 0)),
        reverse=True,
    )[:10]

    # Best performing creatives
    with_cpo = [c for c in creatives if c["performance"]["avg_cpo_usd"] is not None]
    best_performing = sorted(
        with_cpo,
        key=lambda c: (-win_counts.get(c["ad_id"], 0), c["performance"]["avg_cpo_usd"]),
    )[:10]

    # Emotional trigger breakdown
    trig_stats: dict[str, dict[str, Any]] = {}
    for c in creatives:
        wins = win_counts.get(c["ad_id"], 0)
        for trig in c["story_analysis"]["emotional_triggers"]:
            t = trig_stats.setdefault(trig, {"trigger": trig, "ads": 0, "wins": 0, "story_sum": 0.0})
            t["ads"] += 1
            t["wins"] += wins
            t["story_sum"] += c["story_analysis"]["story_score"]

    trigger_patterns = [
        {
            "trigger": v["trigger"],
            "ads": v["ads"],
            "total_wins": v["wins"],
            "avg_story_score": round(v["story_sum"] / max(1, v["ads"]), 2),
        }
        for v in trig_stats.values()
    ]
    trigger_patterns.sort(key=lambda x: x["total_wins"], reverse=True)

    # Winning ad structures (archetypes)
    arch_stats: dict[str, dict[str, Any]] = {}
    for c in creatives:
        arch = c["story_analysis"]["narrative_archetype"]
        a = arch_stats.setdefault(arch, {"archetype": arch, "ads": 0, "wins": 0, "quality_sum": 0.0, "story_sum": 0.0})
        a["ads"] += 1
        a["wins"] += win_counts.get(c["ad_id"], 0)
        a["quality_sum"] += c["image_analysis"]["creative_quality_score"]
        a["story_sum"] += c["story_analysis"]["story_score"]

    winning_structures = [
        {
            "archetype": v["archetype"],
            "ads": v["ads"],
            "total_wins": v["wins"],
            "avg_creative_quality": round(v["quality_sum"] / max(1, v["ads"]), 2),
            "avg_story_score": round(v["story_sum"] / max(1, v["ads"]), 2),
        }
        for v in arch_stats.values()
    ]
    winning_structures.sort(key=lambda x: x["total_wins"], reverse=True)

    win_cases: dict[str, set[str]] = {}
    exposure_cases: dict[str, set[str]] = {}
    allocation_amounts: dict[str, list[float]] = {}
    for case_id, plan in plans.items():
        for candidate in plan.ranked_candidates:
            if candidate.eligible_scope:
                exposure_cases.setdefault(candidate.ad_id, set()).add(case_id)
        for allocation in plan.allocations:
            win_cases.setdefault(allocation.ad_variant_id, set()).add(case_id)
            allocation_amounts.setdefault(allocation.ad_variant_id, []).append(float(allocation.allocation_usd))

    pattern_definitions = {
        "Prominent product": lambda c: c["image_analysis"]["product_visibility"] >= 7,
        "Single explicit CTA": lambda c: bool(c.get("cta") and c["cta"].strip().lower() not in {"none", "n/a"}),
        "Concise copy (under 18 words)": lambda c: len((c.get("ad_copy") or "").split()) < 18,
        "Value-first messaging": lambda c: any(
            word in (c.get("ad_copy") or "").lower().split()
            for word in {"save", "free", "deal", "value", "bonus", "offer", "price"}
        ),
        "Explicit customer problem": lambda c: c["story_analysis"]["problem_presence"] >= 7,
        "Transformation structure": lambda c: c["story_analysis"]["transformation_before_after"] >= 7,
    }
    creative_dna = []
    for label, matches in pattern_definitions.items():
        matching = [c for c in creatives if matches(c)]
        ad_ids = {c["ad_id"] for c in matching}
        exposures = set().union(*(exposure_cases.get(aid, set()) for aid in ad_ids)) if ad_ids else set()
        wins = set().union(*(win_cases.get(aid, set()) for aid in ad_ids)) if ad_ids else set()
        creative_dna.append({
            "characteristic": label,
            "frequency": len(matching),
            "exposure_cases": len(exposures),
            "winning_cases": len(wins),
            "win_rate_pct": round(len(wins) / max(1, len(exposures)) * 100, 1),
            "avg_story_score": round(sum(c["story_analysis"]["story_score"] for c in matching) / max(1, len(matching)), 2),
            "avg_allocation_usd": round(
                sum(amount for aid in ad_ids for amount in allocation_amounts.get(aid, []))
                / max(1, sum(len(allocation_amounts.get(aid, [])) for aid in ad_ids)),
                2,
            ),
            "measurement_note": "Win rate is winning cases divided by cases where a matching ad was eligible; descriptive, not causal.",
        })
    creative_dna.sort(key=lambda x: (x["win_rate_pct"], x["frequency"]), reverse=True)

    return {
        "best_narratives": [
            {
                "ad_id": c["ad_id"],
                "campaign_id": c["campaign_id"],
                "brand": c["brand"],
                "media_type": c["media_type"],
                "media_url": c["media_urls"][0] if c["media_urls"] else None,
                "story_score": c["story_analysis"]["story_score"],
                "creative_quality_score": c["image_analysis"]["creative_quality_score"],
                "archetype": c["story_analysis"]["narrative_archetype"],
                "triggers": c["story_analysis"]["emotional_triggers"],
                "persuasion_explanation": c["story_analysis"]["persuasion_explanation"],
                "wins": win_counts.get(c["ad_id"], 0),
            }
            for c in best_narratives
        ],
        "best_performing": [
            {
                "ad_id": c["ad_id"],
                "campaign_id": c["campaign_id"],
                "brand": c["brand"],
                "cta": c["cta"],
                "wins": win_counts.get(c["ad_id"], 0),
                "avg_cpo_usd": c["performance"]["avg_cpo_usd"],
                "ctr_pct": c["performance"]["ctr_pct"],
                "outcomes": c["performance"]["outcomes"],
                "story_score": c["story_analysis"]["story_score"],
                "creative_quality_score": c["image_analysis"]["creative_quality_score"],
            }
            for c in best_performing
        ],
        "emotional_triggers": trigger_patterns,
        "winning_structures": winning_structures,
        "creative_dna": creative_dna,
    }


@app.get("/api/evaluation")
def get_evaluation() -> dict[str, Any]:
    out_csv = REPO_ROOT / "output.csv"
    if not out_csv.exists():
        plans = list(_get_cached_plans().values())
        write_output_csv(plans, out_csv)
        write_usage_report(TokenUsageStats(), len(plans))
    summary = run_evaluation(output_csv_path=out_csv, requests_csv_path=DATASET_DIR / "marketing_requests.csv")
    usage_path = CODE_DIR / "evaluation" / "usage_report.md"
    usage_md = usage_path.read_text(encoding="utf-8") if usage_path.exists() else ""
    return {
        **summary,
        "usage_report_markdown": usage_md,
    }


@app.get("/api/export/output.csv")
def download_output_csv() -> FileResponse:
    out_csv = REPO_ROOT / "output.csv"
    if not out_csv.exists():
        plans = list(_get_cached_plans().values())
        write_output_csv(plans, out_csv)
    return FileResponse(path=str(out_csv), filename="output.csv", media_type="text/csv")


def _submission_paths() -> tuple[Path, Path, Path, Path]:
    return (
        REPO_ROOT / "output.csv",
        REPO_ROOT / "submission",
        REPO_ROOT / "log.txt",
        REPO_ROOT / "chat_transcript.zip",
    )


def _schema_status(output_path: Path, request_count: int) -> dict[str, Any]:
    if not output_path.exists():
        return {"valid": False, "schema": [], "actual_schema": [], "row_count": 0,
                "expected_row_count": request_count, "issues": ["output.csv does not exist"]}
    return validate_output_csv(output_path, REPO_ROOT, request_count)


def _build_chat_transcript(plans: list[DecisionPlan]) -> tuple[Path, Path]:
    _, submission_dir, log_path, zip_path = _submission_paths()
    submission_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        f"[{datetime.now(timezone.utc).isoformat()}] HackerRank Submission Chat Transcript",
        "",
    ]
    trace_names = [
        ("1", "Campaign Brief Retrieval"),
        ("2", "Data Retrieval"),
        ("3", "Creative Analysis"),
        ("4", "Narrative Analysis"),
        ("5", "Constraint Validation"),
        ("6", "Decision Generation"),
        ("7", "Evaluation"),
        ("8", "Output Generation"),
    ]
    lines.append("## Agent Trace")
    for number, name in trace_names:
        lines.append(f"Step {number}: {name}")
    lines.append("")

    for plan in plans:
        lines.append(f"## Case {plan.case_id}")
        for trace in plan.agent_trace:
            lines.append(
                f"[{trace.get('timestamp', '')}] Step {trace.get('step')}: "
                f"{trace.get('name')} | {trace.get('agent')} | {trace.get('status')}"
            )
            lines.append(f"Output: {json.dumps(trace.get('output', {}), ensure_ascii=False)}")
            refs = trace.get("evidence_refs", [])
            if refs:
                lines.append(f"Retrieved evidence: {json.dumps(refs, ensure_ascii=False)}")
        lines.append(f"Final recommendation: {plan.rationale}")
        lines.append(f"Allocations: {json.dumps([a.model_dump() for a in plan.allocations], ensure_ascii=False)}")
        lines.append(f"Creative recommendations: {json.dumps(plan.creative_recommendations, ensure_ascii=False)}")
        lines.append(f"Evidence: {json.dumps(plan.evidence_refs, ensure_ascii=False)}")
        lines.append("")

    evaluation_md = CODE_DIR / "evaluation" / "evaluation.md"
    if evaluation_md.exists():
        lines.append("## Evaluation Results")
        lines.append(evaluation_md.read_text(encoding="utf-8"))

    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    submission_log = submission_dir / "log.txt"
    submission_log.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.write(log_path, arcname="log.txt")
        if evaluation_md.exists():
            archive.write(evaluation_md, arcname="evaluation/evaluation.md")
        usage_md = CODE_DIR / "evaluation" / "usage_report.md"
        if usage_md.exists():
            archive.write(usage_md, arcname="evaluation/usage_report.md")
    submission_zip = submission_dir / "chat_transcript.zip"
    with zipfile.ZipFile(submission_zip, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.write(log_path, arcname="log.txt")
        if evaluation_md.exists():
            archive.write(evaluation_md, arcname="evaluation/evaluation.md")
        usage_md = CODE_DIR / "evaluation" / "usage_report.md"
        if usage_md.exists():
            archive.write(usage_md, arcname="evaluation/usage_report.md")
    return log_path, submission_zip


@app.get("/api/submission/status")
def get_submission_status() -> dict[str, Any]:
    requests = list(_load_requests_map().values())
    output_path, submission_dir, log_path, zip_path = _submission_paths()
    schema = _schema_status(output_path, len(requests))
    output_exists = output_path.exists()
    processed = 0
    if output_exists:
        with output_path.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        processed = len(rows)
    log_available = log_path.exists() or (submission_dir / "log.txt").exists()
    evaluation_available = (CODE_DIR / "evaluation" / "evaluation.md").exists()
    timestamp = (
        datetime.fromtimestamp(output_path.stat().st_mtime, tz=timezone.utc).isoformat()
        if output_exists else None
    )
    return {
        "submission_status": "READY" if output_exists and schema["valid"] and processed == len(requests) else "NOT READY",
        "marketing_requests": len(requests),
        "processed": processed,
        "validation": "PASS" if schema["valid"] else "FAIL",
        "output_csv": "Generated" if output_exists else "Missing",
        "chat_transcript": "Generated" if zip_path.exists() else "Missing",
        "ready_for_submission": "YES" if output_exists and schema["valid"] and processed == len(requests) else "NO",
        "logs_available": log_available,
        "evaluation_available": evaluation_available,
        "generation_timestamp": timestamp,
        "schema": schema,
    }


@app.get("/api/submission/preview")
def get_submission_preview() -> dict[str, Any]:
    requests = list(_load_requests_map().values())
    output_path, _, _, _ = _submission_paths()
    schema = _schema_status(output_path, len(requests))
    rows: list[dict[str, Any]] = []
    if output_path.exists():
        with output_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            rows = [row for _, row in zip(range(20), reader)]
    timestamp = (
        datetime.fromtimestamp(output_path.stat().st_mtime, tz=timezone.utc).isoformat()
        if output_path.exists() else None
    )
    return {
        "columns": schema["schema"],
        "rows": rows,
        "total_rows": schema["row_count"],
        "schema_validation": "PASS" if schema["valid"] else "FAIL",
        "schema_issues": schema["issues"],
        "generation_timestamp": timestamp,
    }


@app.post("/api/submission/generate")
def generate_submission() -> dict[str, Any]:
    requests = list(_load_requests_map().values())
    tracker = TokenUsageStats()
    plans: list[DecisionPlan] = []
    for request in requests:
        plans.append(run_case(request, token_tracker=tracker, use_live_vision=False))

    if len(plans) != len(requests):
        raise HTTPException(status_code=500, detail="Not all marketing requests were processed")

    output_path, submission_dir, _, _ = _submission_paths()
    submission_dir.mkdir(parents=True, exist_ok=True)
    submission_output = submission_dir / "output.csv"
    write_output_csv(plans, output_path, REPO_ROOT)
    write_output_csv(plans, submission_output, REPO_ROOT)
    write_usage_report(tracker, len(requests))
    run_evaluation(output_csv_path=output_path, requests_csv_path=DATASET_DIR / "marketing_requests.csv")
    _build_chat_transcript(plans)

    validation = validate_output_csv(output_path, REPO_ROOT, len(requests))
    if not validation["valid"]:
        raise HTTPException(status_code=422, detail={"message": "Generated output failed validation", **validation})
    _get_cached_plans.cache_clear()
    return {
        "status": "Generated",
        "processed": len(plans),
        "marketing_requests": len(requests),
        "validation": "PASS",
        "output_paths": [str(output_path), str(submission_output)],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "schema": validation["schema"],
    }


@app.post("/api/submission/readiness")
def check_submission_readiness() -> dict[str, Any]:
    requests = list(_load_requests_map().values())
    output_path, submission_dir, log_path, zip_path = _submission_paths()
    issues: list[str] = []
    if not output_path.exists():
        issues.append("output.csv is missing")
    schema = _schema_status(output_path, len(requests))
    if not schema["valid"]:
        issues.extend(schema["issues"])
    if not (log_path.exists() or (submission_dir / "log.txt").exists()):
        issues.append("log.txt is missing")
    if not ((CODE_DIR / "evaluation" / "evaluation.md").exists()):
        issues.append("Evaluation has not completed")
    if not (zip_path.exists() or (submission_dir / "chat_transcript.zip").exists()):
        issues.append("chat_transcript.zip is missing")
    return {
        "status": "READY FOR SUBMISSION" if not issues else "ISSUES FOUND",
        "ready": not issues,
        "issues": issues,
    }


@app.get("/api/submission/download/output.csv")
def download_submission_output_csv() -> FileResponse:
    output_path, _, _, _ = _submission_paths()
    if not output_path.exists():
        raise HTTPException(status_code=404, detail="output.csv has not been generated")
    return FileResponse(path=str(output_path), filename="output.csv", media_type="text/csv")


@app.get("/api/submission/download/log.txt")
def download_submission_log() -> Response:
    _, submission_dir, log_path, _ = _submission_paths()
    path = log_path if log_path.exists() else submission_dir / "log.txt"
    if not path.exists():
        raise HTTPException(status_code=404, detail="log.txt has not been generated")
    return FileResponse(path=str(path), filename="log.txt", media_type="text/plain")


@app.get("/api/submission/download/chat-transcript.zip")
def download_chat_transcript() -> FileResponse:
    _, submission_dir, _, zip_path = _submission_paths()
    path = zip_path if zip_path.exists() else submission_dir / "chat_transcript.zip"
    if not path.exists():
        raise HTTPException(status_code=404, detail="chat_transcript.zip has not been generated")
    return FileResponse(path=str(path), filename="chat_transcript.zip", media_type="application/zip")
