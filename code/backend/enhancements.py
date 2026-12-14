"""Derived executive and explainability views over existing decision evidence."""

from __future__ import annotations

from typing import Any


def _candidate_key(candidate: dict[str, Any]) -> tuple[str, str]:
    return candidate["ad_id"], candidate["scope_id"]


def _projected_outcomes(candidate: dict[str, Any], budget: float) -> float | None:
    observed = candidate.get("qualifying_outcomes")
    spend = candidate.get("spend_usd", 0)
    if observed is None or spend <= 0:
        return None
    return round(budget * observed / spend, 1)


def creative_improvements(creative: dict[str, Any]) -> list[dict[str, str]]:
    image = creative.get("image_analysis", {})
    story = creative.get("story_analysis", {})
    video = creative.get("video_analysis", {})
    suggestions: list[dict[str, str]] = []
    if video.get("media_path") and video.get("opening_hook", 10) < 7:
        suggestions.append({"area": "Opening hook", "recommendation": "Show the product or customer problem in the opening seconds."})
    if image.get("product_visibility", 10) < 7 or story.get("product_integration", 10) < 7:
        suggestions.append({"area": "Product integration", "recommendation": "Make the product visible earlier and connect it directly to the customer benefit."})
    if image.get("visual_clarity", 10) < 7 or image.get("information_overload_risk", 0) >= 7:
        suggestions.append({"area": "Visual clarity", "recommendation": "Reduce competing elements and give the primary message more breathing room."})
    if image.get("logo_visibility", 10) < 7 or image.get("brand_visibility", 10) < 7:
        suggestions.append({"area": "Brand presence", "recommendation": "Increase logo prominence while keeping it integrated with the focal product."})
    if story.get("problem_presence", 10) < 7:
        suggestions.append({"area": "Customer problem", "recommendation": "State the customer tension or need before presenting the solution."})
    if story.get("transformation_before_after", 10) < 7:
        suggestions.append({"area": "Transformation", "recommendation": "Show a specific before-and-after outcome to make the benefit tangible."})
    if story.get("cta_strength", 10) < 7 or image.get("cta_visibility", 10) < 7:
        suggestions.append({"area": "Call to action", "recommendation": "Use one explicit, visually prominent CTA aligned with the qualifying outcome."})
    if not suggestions:
        suggestions.append({"area": "Experimentation", "recommendation": "Preserve the current structure and test one CTA or opening-hook variation at a time."})
    return suggestions


def build_case_enhancements(
    context: dict[str, Any],
    plan: dict[str, Any],
    candidates: list[dict[str, Any]],
    evaluation: dict[str, Any],
) -> dict[str, Any]:
    request = context["request"]
    allocations = plan["allocations"]
    by_key = {_candidate_key(c): c for c in candidates}
    eligible = [c for c in candidates if c.get("eligible_scope") and c.get("gate_passed")]
    selected = []
    for allocation in allocations:
        key = (allocation["ad_variant_id"], allocation["scope"]["scope_id"])
        candidate = by_key.get(key)
        if candidate:
            selected.append((allocation, candidate))

    projected = [
        _projected_outcomes(candidate, float(allocation["allocation_usd"]))
        for allocation, candidate in selected
    ]
    expected = round(sum(x for x in projected if x is not None), 1) if projected and all(x is not None for x in projected) else None
    top_primary = next((c for _, c in selected if c.get("primary_value") is not None), None)
    reasons = [
        "Passed scope and campaign constraint gates" if selected else "No candidate cleared all eligibility and constraint gates",
        f"Selected candidate weighted score: {max(c.get('final_campaign_score', 0) for _, c in selected):.1f}/100" if selected else "Budget remains unallocated because evidence or constraints do not support funding",
    ]
    if top_primary and top_primary.get("primary_name") == "cost_per_outcome":
        reasons.insert(0, f"Observed cost per outcome: ${top_primary['primary_value']:.2f}")
    if selected:
        strongest_story = max(c.get("story_score", 0) for _, c in selected)
        reasons.append(f"Selected creative narrative score: {strongest_story:.1f}/10")

    selected_ads = {allocation["ad_variant_id"] for allocation, _ in selected}
    alternatives = [
        c for c in sorted(eligible, key=lambda x: x.get("final_campaign_score", 0), reverse=True)
        if c["ad_id"] not in selected_ads
    ][:3]
    win_comparisons: list[dict[str, Any]] = []
    for allocation, winner in selected:
        compared = []
        for other in alternatives:
            compared.append({
                "ad_id": other["ad_id"],
                "scope_id": other["scope_id"],
                "primary_value": other.get("primary_value"),
                "primary_name": other.get("primary_name"),
                "story_score": other.get("story_score", 0),
                "creative_quality_score": other.get("creative_quality_score", 0),
                "cta_strength": (other.get("creative") or {}).get("story_analysis", {}).get("cta_strength"),
                "final_score": other.get("final_campaign_score", 0),
                "eligible": other.get("eligible_scope") and other.get("gate_passed"),
            })
        story = (winner.get("creative") or {}).get("story_analysis", {})
        win_comparisons.append({
            "ad_id": winner["ad_id"],
            "scope_id": winner["scope_id"],
            "allocation_usd": allocation["allocation_usd"],
            "final_score": winner.get("final_campaign_score", 0),
            "winning_factors": [
                f"Final weighted score {winner.get('final_campaign_score', 0):.1f}/100",
                f"Story score {winner.get('story_score', 0):.1f}/10",
                f"Creative score {winner.get('creative_quality_score', 0):.1f}/10",
                "Eligible for the requested scope" if winner.get("eligible_scope") else "Scope eligibility unavailable",
                *([f"Observed cost per outcome ${winner['primary_value']:.2f}"] if winner.get("primary_name") == "cost_per_outcome" and winner.get("primary_value") is not None else []),
            ],
            "narrative_archetype": story.get("narrative_archetype", "Not available"),
            "compared_against": compared,
        })

    alternatives_analysis = []
    winner_for_projection = selected[0][1] if selected else None
    winner_budget = float(selected[0][0]["allocation_usd"]) if selected else 0.0
    winner_outcomes = _projected_outcomes(winner_for_projection, winner_budget) if winner_for_projection else None
    for other in alternatives:
        alt_cap = other.get("effective_cap_usd")
        alt_budget = min(winner_budget, float(alt_cap)) if alt_cap is not None and float(alt_cap) > 0 else winner_budget
        alt_outcomes = _projected_outcomes(other, alt_budget)
        efficiency_delta = None
        if (
            winner_for_projection
            and winner_for_projection.get("primary_name") == "cost_per_outcome"
            and winner_for_projection.get("primary_value", 0) > 0
            and other.get("primary_name") == "cost_per_outcome"
            and other.get("primary_value") is not None
        ):
            efficiency_delta = round(
                (winner_for_projection["primary_value"] - other["primary_value"])
                / winner_for_projection["primary_value"] * 100,
                1,
            )
        outcome_delta = (
            round(alt_outcomes - winner_outcomes, 1)
            if alt_outcomes is not None and winner_outcomes is not None
            else None
        )
        reasons_for_alt = []
        if winner_for_projection and other.get("final_campaign_score", 0) < winner_for_projection.get("final_campaign_score", 0):
            reasons_for_alt.append("Lower weighted campaign score")
        if winner_for_projection and other.get("story_score", 0) < winner_for_projection.get("story_score", 0):
            reasons_for_alt.append("Lower narrative strength")
        alt_cta = (other.get("creative") or {}).get("story_analysis", {}).get("cta_strength")
        win_cta = (winner_for_projection.get("creative") or {}).get("story_analysis", {}).get("cta_strength") if winner_for_projection else None
        if alt_cta is not None and win_cta is not None and alt_cta < win_cta:
            reasons_for_alt.append("Lower CTA strength")
        alternatives_analysis.append({
            "alternative_ad_id": other["ad_id"],
            "scope_id": other["scope_id"],
            "expected_cost_efficiency_change_pct": efficiency_delta,
            "expected_outcome_difference": outcome_delta,
            "expected_outcome_basis": "Historical outcome rate scaled to feasible funded amounts; directional, not a guarantee" if outcome_delta is not None else "Insufficient confirmed outcome data to project",
            "weighted_score_difference": round(other.get("final_campaign_score", 0) - (winner_for_projection or {}).get("final_campaign_score", 0), 1),
            "reasons": reasons_for_alt or ["Alternative is lower ranked by the available evidence"],
        })

    refs = plan.get("evidence_refs", [])
    eligible_count = max(1, len([c for c in candidates if c.get("eligible_scope")]))
    confirmed = sum(
        1 for c in candidates
        if c.get("eligible_scope")
        and c.get("primary_status") == "confirmed"
        and c.get("secondary_status") == "confirmed"
    )
    compliant = sum(1 for c in eligible if c.get("gate_passed"))
    story_values = [c.get("story_score", 0) for c in eligible]
    creative_values = [c.get("creative_quality_score", 0) for c in eligible]
    confidence_components = {
        "overall": plan.get("confidence_score", 0),
        "components": [
            {"name": "Evidence quality", "score": min(100, round(len(refs) / max(1, eligible_count * 2) * 100)), "basis": f"{len(refs)} cited records across {len(candidates)} candidates"},
            {"name": "Constraint compliance", "score": round(compliant / eligible_count * 100), "basis": f"{compliant} of {eligible_count} eligible candidates passed gates"},
            {"name": "Narrative confidence", "score": round(sum(story_values) / max(1, len(story_values)) * 10), "basis": "Mean story score among eligible candidates"},
            {"name": "Creative analysis", "score": round(sum(creative_values) / max(1, len(creative_values)) * 10), "basis": "Mean creative quality score among eligible candidates"},
            {"name": "Data coverage", "score": round(confirmed / eligible_count * 100), "basis": f"{confirmed} of {eligible_count} eligible candidates have confirmed primary and secondary metrics"},
        ],
        "note": "Component scores are diagnostic signals, not additive percentages.",
    }

    selected_creatives = [
        {
            "ad_id": candidate["ad_id"],
            "story_score": (candidate.get("creative") or {}).get("story_analysis", {}).get("story_score", candidate.get("story_score", 0)),
            "creative_score": (candidate.get("creative") or {}).get("image_analysis", {}).get("creative_quality_score", candidate.get("creative_quality_score", 0)),
            "recommendations": creative_improvements(candidate.get("creative") or {}),
            "impact_note": "No causal uplift is claimed without a controlled test; validate one change at a time.",
        }
        for _, candidate in selected
    ]
    recommendation = next(
        (str(item.get("proposed_change")) for item in plan.get("creative_recommendations", []) if item.get("proposed_change")),
        "Preserve the winning structure and test one clear CTA or opening variation.",
    )
    return {
        "executive_brief": {
            "campaign": context["brief"]["brand"],
            "case_id": request["case_id"],
            "decision": ", ".join(sorted(selected_ads)) if selected_ads else "No ad funded",
            "budget_usd": sum(float(a["allocation_usd"]) for a in allocations),
            "requested_budget_usd": request["budget_usd"],
            "confidence_pct": plan.get("confidence_score", 0),
            "why_selected": reasons,
            "expected_outcome": expected,
            "expected_outcome_label": context["brief"].get("qualifying_outcome_desc", request.get("success_event", "confirmed outcomes")),
            "expected_outcome_basis": "Historical confirmed outcomes scaled to the allocated budget; directional, not a guarantee" if expected is not None else "No confirmed outcome run-rate available for this allocation.",
            "key_strategic_insight": (
                f"Selected narrative structure: {win_comparisons[0]['narrative_archetype']}."
                if win_comparisons else "No eligible creative cleared the decision constraints."
            ),
            "next_recommended_action": recommendation,
            "rationale": plan.get("strategist_summary") or plan.get("rationale", ""),
        },
        "why_creative_won": win_comparisons,
        "counterfactuals": alternatives_analysis,
        "confidence_decomposition": confidence_components,
        "creative_improvements": selected_creatives,
    }
