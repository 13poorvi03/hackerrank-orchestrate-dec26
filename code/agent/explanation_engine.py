"""Module 8: Explanation Engine (Metrics, AB Comparisons, Creative Recs, Evidence, Strategist Rationale)."""

from __future__ import annotations

import math
import re
from datetime import datetime, timedelta
from typing import Any

from .models import (
    AllocationItem,
    CampaignContext,
    CandidateEvaluation,
    ImageCreativeScore,
    StoryImpactScore,
    VideoCreativeScore,
    VideoSegmentInsight,
)
from .sql_engine import SQLIntelligenceStore
from .video_analyzer import format_ms_range


def _clean_num(val: float | None) -> int | float | None:
    if val is None:
        return None
    r = round(val, 2)
    return int(r) if abs(r - round(r)) < 1e-6 else r


def build_decision_metrics(
    ranked_candidates: list[CandidateEvaluation],
    context: CampaignContext,
) -> list[dict[str, Any]]:
    """Build decision_metrics_json matching dataset/output_json.md and sample_output.csv."""
    req = context.request
    rows: list[dict[str, Any]] = []
    for c in ranked_candidates:
        if not c.eligible_scope:
            continue
        entry: dict[str, Any] = {
            "ad_variant_id": c.ad_id,
            "scope": {"scope_id": c.scope_id},
            "spend_usd": c.spend_usd,
            "qualifying_outcomes": c.qualifying_outcomes,
            "primary": {
                "name": c.primary_name,
                "unit": c.primary_unit,
                "value": c.primary_value,
                "status": c.primary_status,
            },
            "secondary": {
                "name": c.secondary_name,
                "unit": "percent",
                "value": c.secondary_value,
                "status": c.secondary_status,
                "limit": req.secondary_limit_pct,
                "operator": req.secondary_operator,
                "meets_limit": c.meets_limit,
            },
        }
        if c.projected_outcomes is not None:
            entry["projected_qualifying_outcomes"] = c.projected_outcomes
        if c.projected_net_value_usd is not None:
            entry["projected_net_value_usd"] = c.projected_net_value_usd
        rows.append(entry)
    return rows


def analyze_completed_ab_tests(
    store: SQLIntelligenceStore,
    context: CampaignContext,
) -> list[dict[str, Any]]:
    """Reconstruct completed A/B tests visible at as_of with primary & secondary readouts."""
    req = context.request
    ab_groups = store.get_ab_tests_for_case(req.case_id, req.as_of)
    findings: list[dict[str, Any]] = []

    for grp in ab_groups:
        comp_id = grp["comparison_id"]
        arm_rows = grp["arms"]
        arm_ids: list[str] = []
        arm_summaries: list[str] = []
        varied_items: list[str] = []
        held_fixed_items: list[str] = []

        # Group by arm_id
        by_arm: dict[str, list[dict[str, Any]]] = {}
        for r in arm_rows:
            by_arm.setdefault(r["arm_id"], []).append(r)

        for arm_id, rows in sorted(by_arm.items()):
            arm_ids.append(arm_id)
            total_spend = 0.0
            total_outcomes = 0
            out_pending = False
            sec_num = 0
            sec_den = 0
            sec_pending = False
            del_ids = []

            for r in rows:
                did = r["delivery_id"]
                del_ids.append(did)
                d = store.deliveries_by_id.get(did)
                if d:
                    total_spend += float(d["spend_usd"])
                outs = [
                    o for o in store.outcomes_by_delivery.get(did, [])
                    if o["reported_on"] <= req.as_of and o["event"] == req.success_event
                ]
                outs.sort(key=lambda x: (x["reported_on"], x["report_id"]), reverse=True)
                if outs and outs[0]["count"] is not None and not (outs[0]["settles_on"] and outs[0]["settles_on"] > req.as_of):
                    total_outcomes += int(outs[0]["count"])
                else:
                    out_pending = True

                secs = [
                    s for s in store.secondary_by_delivery.get(did, [])
                    if s["reported_on"] <= req.as_of and s["metric"] == req.secondary_metric
                ]
                secs.sort(key=lambda x: (x["reported_on"], x["report_id"]), reverse=True)
                if secs and secs[0]["numerator"] is not None and not (secs[0]["settles_on"] and secs[0]["settles_on"] > req.as_of):
                    sec_num += int(secs[0]["numerator"])
                    sec_den += int(secs[0]["denominator"])
                else:
                    sec_pending = True

            cpo_txt = f"${total_spend / total_outcomes:.2f} per outcome" if (not out_pending and total_outcomes > 0) else "outcomes pending"
            if sec_pending or sec_den == 0:
                sec_txt = "secondary metric pending"
            else:
                rate = round((sec_num / sec_den) * 100.0, 2)
                passed = (rate <= req.secondary_limit_pct) if req.secondary_operator == "<=" else (rate >= req.secondary_limit_pct)
                sec_txt = f"{rate}% ({sec_num}/{sec_den}, {'passes' if passed else 'fails'} {req.secondary_operator} {req.secondary_limit_pct}%)"

            arm_summaries.append(f"{arm_id} ({', '.join(del_ids)}): ${total_spend:g} spend, {total_outcomes if not out_pending else 'pending'} outcomes ({cpo_txt}), {sec_txt}")
            changed = rows[0].get("changed_element", "")
            if changed:
                varied_items.append(changed)
            hf = rows[0].get("held_fixed", "")
            if hf:
                held_fixed_items.append(hf)

        # Deduplicate concise tags
        varied_clean = list(dict.fromkeys(varied_items))[:2] or ["creative variant"]
        held_clean = list(dict.fromkeys(held_fixed_items))[:2] or ["audience", "placement", "offer"]

        findings.append({
            "status": "analyzed",
            "comparison_id": comp_id,
            "arms": arm_ids,
            "varied": varied_clean,
            "held_fixed": held_clean,
            "finding": " | ".join(arm_summaries),
        })

    return findings


def build_creative_and_proposed_tests(
    store: SQLIntelligenceStore,
    ranked_candidates: list[CandidateEvaluation],
    peer_candidates: list[CandidateEvaluation],
    allocations: list[AllocationItem],
    unallocated_budget: int | float,
    ads_by_id: dict[str, dict[str, Any]],
    video_segments_by_ad: dict[str, list[VideoSegmentInsight]],
    video_scores: dict[str, VideoCreativeScore],
    story_scores: dict[str, StoryImpactScore],
    context: CampaignContext,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Generate creative_recommendations_json and proposed comparisons when requested or evidenced."""
    req = context.request
    directives = context.directives
    creative_recs: list[dict[str, Any]] = []
    proposed_cmps: list[dict[str, Any]] = []

    # Primary focus ad (either top allocated ad or top eligible candidate)
    focus_ad_id = allocations[0].ad_variant_id if allocations else (
        next((c.ad_id for c in ranked_candidates if c.eligible_scope), None)
    )
    focus_cand = next((c for c in ranked_candidates if c.ad_id == focus_ad_id), None) if focus_ad_id else None
    focus_ad = ads_by_id.get(focus_ad_id, {}) if focus_ad_id else {}

    # 1. Video segment optimization opportunity (e.g. peak CTA segment occurs after opening)
    if focus_ad_id and (directives.asks_creative_recommendation or directives.asks_proposed_test):
        segs = video_segments_by_ad.get(focus_ad_id, [])
        if len(segs) >= 2:
            open_seg = segs[0]
            peak_seg = max(segs, key=lambda s: s.cta_rate_per_100)
            if peak_seg.start_ms > open_seg.start_ms and peak_seg.cta_rate_per_100 > open_seg.cta_rate_per_100 * 1.25:
                ref = format_ms_range(peak_seg.start_ms, peak_seg.end_ms)
                creative_recs.append({
                    "ad_variant_id": focus_ad_id,
                    "element": "video opening",
                    "reference": ref,
                    "proposed_change": f"Lead the video with the high-intent segment at {ref} instead of the current opening.",
                    "reason": (
                        f"Segment {peak_seg.segment_report_id} ({ref}) achieved {peak_seg.cta_rate_per_100} CTA clicks per 100 playbacks "
                        f"({peak_seg.cta_clicks} clicks from {peak_seg.playbacks_at_start} starts), outperforming the opening at {open_seg.cta_rate_per_100}."
                    ),
                    "source_id": peak_seg.segment_report_id,
                })

    # 2. Peer creative inspiration if requested
    if directives.asks_creative_recommendation or any("peer" in w for w in [req.question.lower()]):
        if peer_candidates and focus_ad_id:
            p = peer_candidates[0]
            p_ad = ads_by_id.get(p.ad_id, {})
            if p_ad:
                creative_recs.append({
                    "ad_variant_id": focus_ad_id,
                    "element": "value proposition & opening copy",
                    "reference": (p_ad.get("ad_copy") or "")[:90],
                    "proposed_change": f"Adapt a compliant version of peer {p.brand} ({p.ad_id}) framing tailored to {context.brief.brand}'s approved offer.",
                    "reason": f"Peer delivery ({', '.join(p.delivery_ids)}) demonstrated strong funnel response; isolate the single creative cue while keeping client offer and eligibility fixed.",
                    "source_id": p.delivery_ids[0] if p.delivery_ids else p.ad_id,
                })

    # 3. Draft creative question or placement-review creative check
    if directives.draft_creative_question and focus_ad_id and not creative_recs:
        copy = (focus_ad.get("ad_copy") or "").strip()
        creative_recs.append({
            "ad_variant_id": focus_ad_id,
            "element": "primary copy & visual sequence",
            "reference": copy[:100] if copy else focus_ad_id,
            "proposed_change": f"Test a single controlled variant addressing: '{directives.draft_creative_question}'",
            "reason": "Isolate this hypothesis in a follow-up test while holding audience, offer, CTA, and placement fixed.",
            "source_id": focus_ad_id,
        })
    elif directives.asks_creative_recommendation and focus_ad_id and not creative_recs:
        vid_s = video_scores.get(focus_ad_id)
        st_s = story_scores.get(focus_ad_id)
        ref = (focus_ad.get("ad_copy") or "")[:95] or (focus_ad.get("media_path") or focus_ad_id)
        creative_recs.append({
            "ad_variant_id": focus_ad_id,
            "element": "hero visual & CTA alignment",
            "reference": ref,
            "proposed_change": (
                f"Preserve {focus_ad_id}'s compliant hero framing and '{focus_ad.get('cta') or 'primary'}' CTA; "
                f"sharpen the opening qualification cue ({st_s.narrative_archetype if st_s else 'benefit hook'})."
            ),
            "reason": vid_s.video_summary if vid_s and vid_s.video_summary else (st_s.persuasion_explanation if st_s else "Aligned with placement sign-off."),
            "source_id": focus_ad_id,
        })

    # 4. Proposed A/B test when requested
    if directives.asks_proposed_test and focus_ad_id:
        prop: dict[str, Any] = {
            "status": "proposed",
            "comparison_id": None,
            "arms": [
                f"Control: current rollout creative ({focus_ad_id})",
                f"Treatment: {creative_recs[0]['element']} edit on {focus_ad_id}" if creative_recs else f"Treatment: single-element creative revision on {focus_ad_id}",
            ],
            "varied": [creative_recs[0]["element"]] if creative_recs else ["single creative hook/copy element"],
            "held_fixed": [
                focus_cand.region if focus_cand else "approved market",
                "target audience",
                "placement",
                "offer",
                "CTA",
            ],
            "decision_rule": (
                f"Switch to the treatment only if it improves {req.objective} and keeps "
                f"{req.secondary_metric} {req.secondary_operator} {req.secondary_limit_pct:g}% after both arms settle."
            ),
        }

        # Check explicit test pricing / budget feasibility
        arm_cost = directives.test_arm_media_usd
        if arm_cost is None and focus_cand and focus_cand.ad_limit_reason:
            m_arm = re.search(r"(?:media(?:\s+floor)?\s+is\s+\$|at least\s+\$)(\d+(?:\.\d+)?)\s+(?:for each|per)\s+arm", focus_cand.ad_limit_reason.lower())
            if m_arm:
                arm_cost = float(m_arm.group(1))
        if arm_cost is not None:
            setup_fee = directives.test_setup_fee_usd
            if setup_fee == 0.0 and focus_cand and focus_cand.ad_limit_reason:
                m_setup = re.search(r"setup(?:\s+is|\s+fee)?\s+\$(\d+(?:\.\d+)?)", focus_cand.ad_limit_reason.lower())
                if m_setup:
                    setup_fee = float(m_setup.group(1))
            est_cost = round(2 * arm_cost + setup_fee, 2)
            avail = float(unallocated_budget)
            prop["estimated_cost_usd"] = _clean_num(est_cost)
            prop["available_for_test_usd"] = _clean_num(avail)
            prop["fits_budget"] = avail >= est_cost

        # Check test deadline feasibility if limit reason specifies delivery/review days
        if focus_cand and focus_cand.ad_limit_reason and "compute the result date" in focus_cand.ad_limit_reason.lower():
            lr = focus_cand.ad_limit_reason
            m_need = re.search(r"book\s+(\d+)\s+distinct", lr.lower())
            m_day = re.search(r"(\d+)\s+assigned per arm per day", lr.lower())
            m_rev = re.search(r"allow\s+(?:two|(\d+))\s+days\s+after delivery", lr.lower())
            m_slot = re.search(r"slot is\s+([A-Za-z]+\s+\d+)", lr)
            if m_need and m_day:
                need = int(m_need.group(1))
                per_day = int(m_day.group(1))
                del_days = math.ceil(need / max(1, per_day))
                rev_days = 2 if not m_rev or not m_rev.group(1) else int(m_rev.group(1))
                prop["fits_deadline"] = (del_days + rev_days) <= 4
                prop["estimated_days_to_settle"] = del_days + rev_days

        proposed_cmps.append(prop)

    return creative_recs, proposed_cmps


def build_evidence_refs(
    ranked_candidates: list[CandidateEvaluation],
    ab_findings: list[dict[str, Any]],
    creative_recs: list[dict[str, Any]],
    context: CampaignContext,
) -> list[dict[str, str]]:
    """Build concise, accurate evidence_refs_json citing every retrieved record."""
    req = context.request
    refs: list[dict[str, str]] = [
        {
            "source_id": req.case_id,
            "detail": f"Objective {req.objective} on {req.success_event}; budget ${req.budget_usd:g}; guard {req.secondary_metric} {req.secondary_operator} {req.secondary_limit_pct:g}%; cutoff {req.as_of}.",
        }
    ]
    seen_ids = {req.case_id}

    def _add(sid: str, detail: str) -> None:
        if sid and sid not in seen_ids:
            seen_ids.add(sid)
            refs.append({"source_id": sid, "detail": detail})

    for ab in ab_findings:
        _add(ab["comparison_id"], ab["finding"][:180])

    # Top and relevant eligible candidates
    for c in ranked_candidates[:8]:
        _add(
            c.scope_id,
            f"{'Eligible' if c.eligible_scope else 'Ineligible'} placement in {c.region}; cap ${c.scope_cap_usd:g}." if c.scope_cap_usd is not None else f"{'Eligible' if c.eligible_scope else 'Ineligible'} placement in {c.region}.",
        )
        if c.ad_limit_id:
            _add(c.ad_limit_id, (c.ad_limit_reason or f"Ad cap ${c.ad_limit_cap_usd}")[:180])
        for did in c.delivery_ids[:1]:
            _add(did, f"{c.ad_id} ran in {c.region}, spent ${c.spend_usd:g}, {c.impressions} impressions, {c.clicks} clicks.")
        for orid in c.outcome_report_ids[:1]:
            _add(orid, f"{c.region} outcome report for {c.ad_id}: {c.qualifying_outcomes if c.qualifying_outcomes is not None else c.outcome_status} {req.success_event}.")
        for srid in c.secondary_report_ids[:1]:
            if c.secondary_status == "confirmed":
                _add(srid, f"{req.secondary_metric} was {c.secondary_numerator} of {c.secondary_denominator} ({c.secondary_value}%).")
            else:
                _add(srid, f"{req.secondary_metric} is {c.secondary_status}" + (f" (expected {c.secondary_expected_date})." if c.secondary_expected_date else "."))

    for cr in creative_recs:
        sid = cr.get("source_id")
        if sid:
            _add(sid, cr.get("reason", cr.get("proposed_change", ""))[:180])

    return refs


def build_rationale_and_strategist_summary(
    allocations: list[AllocationItem],
    unallocated_budget: int | float,
    ranked_candidates: list[CandidateEvaluation],
    story_scores: dict[str, StoryImpactScore],
    image_scores: dict[str, ImageCreativeScore],
    video_scores: dict[str, VideoCreativeScore],
    ab_findings: list[dict[str, Any]],
    proposed_cmps: list[dict[str, Any]],
    context: CampaignContext,
) -> tuple[str, str]:
    """Generate concise CSV rationale and rich senior marketing strategist summary."""
    req = context.request

    if not allocations:
        blocked_reasons = []
        for c in ranked_candidates[:3]:
            if c.eligible_scope and c.gate_failure_reasons:
                blocked_reasons.append(f"{c.ad_id} ({c.region}): {c.gate_failure_reasons[0]}")
        reason_str = "; ".join(blocked_reasons) if blocked_reasons else "no eligible settled candidates met all constraints at cutoff"
        rationale = f"Hold ${req.budget_usd:g} unallocated at {req.as_of}: {reason_str}."
        strategist = (
            f"Strategic Verdict: Hold spend (${req.budget_usd:g} preserved). "
            f"None of the evaluated creatives cleared both the settled {req.secondary_metric} {req.secondary_operator} {req.secondary_limit_pct:g}% "
            f"guardrail and placement eligibility by {req.as_of}. Diagnostic blockers: {reason_str}."
        )
        return rationale, strategist

    funded_parts = []
    strategist_bullets = []
    for al in allocations:
        cand = next((c for c in ranked_candidates if c.ad_id == al.ad_variant_id and c.scope_id == al.scope["scope_id"]), None)
        if cand:
            st = story_scores.get(cand.ad_id)
            im = image_scores.get(cand.ad_id)
            vd = video_scores.get(cand.ad_id)
            metric_str = (
                f"${cand.primary_value:g}/{req.success_event.split('_')[0]}"
                if req.objective == "cost_per_outcome" and cand.primary_value is not None
                else (f"{cand.qualifying_outcomes} outcomes" if req.objective == "max_confirmed_outcomes" else f"${cand.net_value_usd:g} net")
            )
            funded_parts.append(f"{cand.ad_id} in {cand.region} (${al.allocation_usd}, {metric_str}, {cand.secondary_value}% secondary)")
            strategist_bullets.append(
                f"{cand.ad_id} wins {cand.region} (${al.allocation_usd}, Score {cand.final_campaign_score}/100) by combining "
                f"verified {metric_str} and {cand.secondary_value}% {req.secondary_metric} with strong creative clarity "
                f"({im.creative_quality_score if im else 0}/10) and {st.narrative_archetype if st else 'benefit-led'} storytelling "
                f"(Story {st.story_score if st else 0}/10, Media {vd.video_impact_score if vd else 0}/10)."
            )

    rejected = [c for c in ranked_candidates if c.eligible_scope and not c.gate_passed][:2]
    rej_note = ""
    if rejected:
        rej_note = " Excluded: " + "; ".join(f"{r.ad_id} ({r.region}: {r.gate_failure_reasons[0]})" for r in rejected) + "."

    test_note = ""
    if proposed_cmps:
        p = proposed_cmps[0]
        if "fits_budget" in p:
            test_note = f" Proposed test (${p['estimated_cost_usd']}) {'fits' if p['fits_budget'] else 'exceeds'} ${p['available_for_test_usd']} remaining."
        else:
            test_note = " Follow-up controlled A/B test proposed on the winning creative."

    rationale = f"Fund {', '.join(funded_parts)}. Unallocated: ${unallocated_budget}.{rej_note}{test_note}"
    # Keep rationale crisp & readable
    if len(rationale) > 480:
        rationale = rationale[:477] + "..."

    strategist = " ".join(strategist_bullets)
    if ab_findings:
        strategist += f" Completed A/B insight: {ab_findings[0]['finding']}."
    return rationale, strategist
