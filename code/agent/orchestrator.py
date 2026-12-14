"""LangGraph StateGraph orchestration connecting all 10 AI Marketing Decision modules."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from .budget_agent import allocate_budget
from .campaign_engine import understand_campaign
from .explanation_engine import (
    analyze_completed_ab_tests,
    build_creative_and_proposed_tests,
    build_decision_metrics,
    build_evidence_refs,
    build_rationale_and_strategist_summary,
    analyze_completed_ab_tests,
)
from .image_analyzer import analyze_image_creative
from .models import (
    AllocationItem,
    CampaignContext,
    CandidateEvaluation,
    DecisionPlan,
    ImageCreativeScore,
    MarketingRequest,
    StoryImpactScore,
    TokenUsageStats,
    VideoCreativeScore,
    VideoSegmentInsight,
)
from .sql_engine import SQLIntelligenceStore, evaluate_delivery_metrics, get_sql_store
from .story_analyzer import analyze_story_impact
from .strategy_engine import score_and_rank_candidates
from .video_analyzer import analyze_video_creative


class AgentState(TypedDict, total=False):
    request: MarketingRequest
    use_live_vision: bool
    token_tracker: TokenUsageStats
    context: CampaignContext
    client_candidates: list[CandidateEvaluation]
    peer_candidates: list[CandidateEvaluation]
    image_scores: dict[str, ImageCreativeScore]
    video_scores: dict[str, VideoCreativeScore]
    video_segments_by_ad: dict[str, list[VideoSegmentInsight]]
    story_scores: dict[str, StoryImpactScore]
    ranked_candidates: list[CandidateEvaluation]
    allocations: list[AllocationItem]
    unallocated_budget_usd: int | float
    ab_findings: list[dict[str, Any]]
    creative_recommendations: list[dict[str, Any]]
    comparisons: list[dict[str, Any]]
    decision_metrics: list[dict[str, Any]]
    evidence_refs: list[dict[str, str]]
    rationale: str
    strategist_summary: str
    plan: DecisionPlan
    ab_findings: list[dict[str, Any]]
    agent_trace: list[dict[str, Any]]


def _trace_step(
    state: AgentState,
    step: int,
    name: str,
    agent: str,
    output: dict[str, Any],
    evidence_refs: list[str] | None = None,
) -> list[dict[str, Any]]:
    trace = list(state.get("agent_trace", []))
    trace.append({
        "step": step,
        "name": name,
        "agent": agent,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "completed",
        "output": output,
        "evidence_refs": evidence_refs or [],
    })
    return trace


def _node_campaign_understanding(state: AgentState) -> dict[str, Any]:
    ctx = understand_campaign(state["request"])
    return {
        "context": ctx,
        "agent_trace": _trace_step(
            state,
            1,
            "Campaign Brief Retrieved",
            "Campaign Understanding Agent",
            {
                "campaign_id": ctx.request.campaign_id,
                "brand": ctx.brief.brand,
                "brief_file": ctx.brief.brief_file,
                "objective": ctx.request.objective,
                "constraints": ctx.constraints_summary,
            },
            [ctx.brief.brief_file],
        ),
    }


def _node_sql_intelligence(state: AgentState) -> dict[str, Any]:
    store: SQLIntelligenceStore = get_sql_store()
    req = state["request"]
    ctx = state["context"]
    client_cands, peer_cands = evaluate_delivery_metrics(store, req, ctx)
    trace = _trace_step(
        state,
        2,
        "Relevant Scope Retrieved",
        "SQL Intelligence Agent",
        {
            "scope_count": len(store.scopes_by_case.get(req.case_id, [])),
            "scopes": [s["scope_id"] for s in store.scopes_by_case.get(req.case_id, [])],
        },
        [s["scope_id"] for s in store.scopes_by_case.get(req.case_id, [])],
    )
    trace = _trace_step(
        {"agent_trace": trace},
        3,
        "Performance Reports Retrieved",
        "SQL Intelligence Agent",
        {
            "client_candidates": len(client_cands),
            "peer_candidates": len(peer_cands),
            "deliveries": sorted({d for c in client_cands + peer_cands for d in c.delivery_ids}),
            "outcome_reports": sorted({r for c in client_cands + peer_cands for r in c.outcome_report_ids}),
            "secondary_reports": sorted({r for c in client_cands + peer_cands for r in c.secondary_report_ids}),
        },
        sorted({
            r
            for c in client_cands + peer_cands
            for r in c.outcome_report_ids + c.secondary_report_ids
        }),
    )
    ab_findings = analyze_completed_ab_tests(store, ctx)
    trace = _trace_step(
        {"agent_trace": trace},
        4,
        "A/B Test Reports Retrieved",
        "SQL Intelligence Agent",
        {"comparison_count": len(ab_findings), "comparisons": ab_findings},
        [str(x.get("comparison_id")) for x in ab_findings if x.get("comparison_id")],
    )
    return {
        "client_candidates": client_cands,
        "peer_candidates": peer_cands,
        "ab_findings": ab_findings,
        "agent_trace": trace,
    }


def _node_multimodal_creative_and_story(state: AgentState) -> dict[str, Any]:
    store = get_sql_store()
    req = state["request"]
    ctx = state["context"]
    tracker = state.get("token_tracker")
    use_live = bool(state.get("use_live_vision", False))

    all_cands = state["client_candidates"] + state["peer_candidates"]
    img_scores: dict[str, ImageCreativeScore] = {}
    vid_scores: dict[str, VideoCreativeScore] = {}
    vid_segs_by_ad: dict[str, list[VideoSegmentInsight]] = {}
    st_scores: dict[str, StoryImpactScore] = {}

    # Inspect unique ads in this case
    seen_ads: set[str] = set()
    for c in all_cands:
        if c.ad_id in seen_ads:
            continue
        seen_ads.add(c.ad_id)
        ad = store.ads_by_id.get(c.ad_id, {"ad_id": c.ad_id, "brand": c.brand, "ad_copy": "", "cta": "", "media_path": ""})

        # Gather video segments across deliveries of this ad in this case
        segs_raw = []
        for did in c.delivery_ids:
            segs_raw.extend(store.get_video_segments(did, req.as_of))

        im_s = analyze_image_creative(ad, token_tracker=tracker, use_live_vision=use_live)
        vd_s, seg_insights = analyze_video_creative(ad, segs_raw)
        st_s = analyze_story_impact(ad, ctx.brief.summary, im_s, vd_s)

        img_scores[c.ad_id] = im_s
        vid_scores[c.ad_id] = vd_s
        vid_segs_by_ad[c.ad_id] = seg_insights
        st_scores[c.ad_id] = st_s

    trace = _trace_step(
        state,
        5,
        "Creative Analysis Completed",
        "Creative Vision Agent",
        {
            "analyzed_ads": sorted(img_scores),
            "scores": {ad_id: score.creative_quality_score for ad_id, score in img_scores.items()},
        },
        sorted(img_scores),
    )
    trace = _trace_step(
        {"agent_trace": trace},
        6,
        "Narrative Analysis Completed",
        "Story Intelligence Agent",
        {
            "analyzed_ads": sorted(st_scores),
            "scores": {ad_id: score.story_score for ad_id, score in st_scores.items()},
            "archetypes": {ad_id: score.narrative_archetype for ad_id, score in st_scores.items()},
        },
        sorted(st_scores),
    )
    return {
        "image_scores": img_scores,
        "video_scores": vid_scores,
        "video_segments_by_ad": vid_segs_by_ad,
        "story_scores": st_scores,
        "agent_trace": trace,
    }


def _node_strategy_and_budget(state: AgentState) -> dict[str, Any]:
    store = get_sql_store()
    ctx = state["context"]
    ranked = score_and_rank_candidates(
        state["client_candidates"],
        store.ads_by_id,
        state["image_scores"],
        state["video_scores"],
        state["story_scores"],
        ctx,
    )
    allocs, unalloc = allocate_budget(ranked, ctx)
    trace = _trace_step(
        state,
        7,
        "Constraint Validation Completed",
        "Constraint Engine",
        {
            "passed": sum(1 for c in ranked if c.gate_passed),
            "failed": sum(1 for c in ranked if not c.gate_passed),
            "failures": {
                c.ad_id: c.gate_failure_reasons for c in ranked if not c.gate_passed
            },
        },
        [c.ad_id for c in ranked],
    )
    trace = _trace_step(
        {"agent_trace": trace},
        8,
        "Campaign Scoring Generated",
        "Decision Agent",
        {
            "ranked_candidates": len(ranked),
            "top_candidates": [
                {"ad_id": c.ad_id, "scope_id": c.scope_id, "score": c.final_campaign_score}
                for c in ranked[:5]
            ],
        },
        [c.ad_id for c in ranked[:5]],
    )
    trace = _trace_step(
        {"agent_trace": trace},
        9,
        "Budget Recommendation Generated",
        "Budget Allocation Agent",
        {
            "allocations": [a.model_dump() for a in allocs],
            "unallocated_budget_usd": unalloc,
        },
        [a.ad_variant_id for a in allocs],
    )
    return {
        "ranked_candidates": ranked,
        "allocations": allocs,
        "unallocated_budget_usd": unalloc,
        "agent_trace": trace,
    }


def _node_explanation_and_output(state: AgentState) -> dict[str, Any]:
    store = get_sql_store()
    req = state["request"]
    ctx = state["context"]
    ranked = state["ranked_candidates"]
    allocs = state["allocations"]
    unalloc = state["unallocated_budget_usd"]

    decision_metrics = build_decision_metrics(ranked, ctx)
    ab_findings = state["ab_findings"]
    creative_recs, proposed_cmps = build_creative_and_proposed_tests(
        store,
        ranked,
        state["peer_candidates"],
        allocs,
        unalloc,
        store.ads_by_id,
        state["video_segments_by_ad"],
        state["video_scores"],
        state["story_scores"],
        ctx,
    )
    comparisons = ab_findings + proposed_cmps
    evidence_refs = build_evidence_refs(ranked, ab_findings, creative_recs, ctx)
    rationale, strategist_summary = build_rationale_and_strategist_summary(
        allocs,
        unalloc,
        ranked,
        state["story_scores"],
        state["image_scores"],
        state["video_scores"],
        ab_findings,
        proposed_cmps,
        ctx,
    )

    # Confidence score (0-100) based on settled data coverage, secondary clarity, and compliance
    eligible_cands = [c for c in ranked if c.eligible_scope]
    if eligible_cands:
        settled_cnt = sum(1 for c in eligible_cands if c.primary_status == "confirmed" and c.secondary_status == "confirmed")
        confidence = round(min(99.0, 62.0 + 34.0 * (settled_cnt / len(eligible_cands))), 1)
    else:
        confidence = 50.0

    plan = DecisionPlan(
        case_id=req.case_id,
        campaign_id=req.campaign_id,
        allocations=allocs,
        unallocated_budget_usd=unalloc,
        decision_metrics=decision_metrics,
        creative_recommendations=creative_recs,
        comparisons=comparisons,
        evidence_refs=evidence_refs,
        rationale=rationale,
        strategist_summary=strategist_summary,
        ranked_candidates=ranked,
        ab_test_findings=ab_findings,
        confidence_score=confidence,
        agent_trace=state.get("agent_trace", []),
    )
    return {"plan": plan}


def build_marketing_agent_graph():
    """Compile the LangGraph StateGraph for the AI Marketing Decision Agent."""
    builder = StateGraph(AgentState)
    builder.add_node("campaign_understanding", _node_campaign_understanding)
    builder.add_node("sql_intelligence", _node_sql_intelligence)
    builder.add_node("multimodal_creative_story", _node_multimodal_creative_and_story)
    builder.add_node("strategy_budget", _node_strategy_and_budget)
    builder.add_node("explanation", _node_explanation_and_output)

    builder.add_edge(START, "campaign_understanding")
    builder.add_edge("campaign_understanding", "sql_intelligence")
    builder.add_edge("sql_intelligence", "multimodal_creative_story")
    builder.add_edge("multimodal_creative_story", "strategy_budget")
    builder.add_edge("strategy_budget", "explanation")
    builder.add_edge("explanation", END)
    return builder.compile()


_COMPILED_GRAPH = None


def run_case(
    req: MarketingRequest,
    token_tracker: TokenUsageStats | None = None,
    use_live_vision: bool = False,
) -> DecisionPlan:
    """Execute the full LangGraph decision pipeline for a single marketing request."""
    global _COMPILED_GRAPH
    if _COMPILED_GRAPH is None:
        _COMPILED_GRAPH = build_marketing_agent_graph()

    final_state = _COMPILED_GRAPH.invoke(
        {
            "request": req,
            "use_live_vision": use_live_vision,
            "token_tracker": token_tracker or TokenUsageStats(),
        }
    )
    return final_state["plan"]
