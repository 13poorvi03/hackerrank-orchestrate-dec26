"""Module 7: Budget Allocation Agent."""

from __future__ import annotations

from .models import AllocationItem, CampaignContext, CandidateEvaluation


def _clean_num(val: float) -> int | float:
    r = round(val, 2)
    return int(r) if abs(r - round(r)) < 1e-6 else r


def allocate_budget(
    ranked_candidates: list[CandidateEvaluation],
    context: CampaignContext,
) -> tuple[list[AllocationItem], int | float]:
    """
    Module 7: Allocate remaining budget across gate-passing candidates while strictly
    respecting:
      - request.budget_usd
      - scope.max_spend_usd
      - ad_limits.max_spend_usd
      - shared caps across multiple ads
      - indivisible block quotes (at most 1 full block)
      - full-budget reservation alternatives (at most 1 reservation with positive net value)
    """
    req = context.request
    directives = context.directives
    budget = float(req.budget_usd)

    passing = [c for c in ranked_candidates if c.gate_passed and c.effective_cap_usd > 0]
    if budget <= 0 or not passing:
        return [], _clean_num(budget)

    # Special mode 1: Indivisible block selection (at most 1 complete block)
    if directives.is_block_selection:
        block_cands = [c for c in passing if c.block_quote_usd is not None and c.block_quote_usd <= budget]
        if not block_cands:
            return [], _clean_num(budget)
        # Pick candidate maximizing projected_outcomes (tie-break: lower block price, higher historical outcomes)
        block_cands.sort(
            key=lambda c: (
                -(c.projected_outcomes or 0),
                c.cpa_usd or 1e9,
                c.block_quote_usd or 1e9,
                -c.final_campaign_score,
            )
        )
        winner = block_cands[0]
        amt = float(winner.block_quote_usd or 0.0)
        return (
            [AllocationItem(ad_variant_id=winner.ad_id, scope={"scope_id": winner.scope_id}, allocation_usd=_clean_num(amt))],
            _clean_num(budget - amt),
        )

    # Special mode 2: Full-budget reservation alternatives (at most 1, must yield positive projected net value)
    if directives.is_reservation_selection:
        res_cands = [
            c for c in passing
            if c.block_quote_usd is not None
            and c.block_quote_usd <= budget
            and (c.projected_net_value_usd or 0.0) > 0
        ]
        if not res_cands:
            return [], _clean_num(budget)
        res_cands.sort(key=lambda c: (-(c.projected_net_value_usd or 0.0), -c.final_campaign_score))
        winner = res_cands[0]
        amt = float(winner.block_quote_usd or 0.0)
        return (
            [AllocationItem(ad_variant_id=winner.ad_id, scope={"scope_id": winner.scope_id}, allocation_usd=_clean_num(amt))],
            _clean_num(budget - amt),
        )

    # Standard greedy efficiency allocation respecting scope caps, ad caps, and shared caps
    remaining_budget = budget
    scope_used: dict[str, float] = {}
    shared_used = 0.0
    shared_set = set(directives.shared_cap_ads)
    shared_cap = directives.shared_cap_usd

    allocations: list[AllocationItem] = []
    for cand in passing:
        if remaining_budget <= 1e-6:
            break

        s_cap = cand.scope_cap_usd if cand.scope_cap_usd is not None else budget
        s_rem = max(0.0, s_cap - scope_used.get(cand.scope_id, 0.0))
        ad_rem = cand.ad_limit_cap_usd if cand.ad_limit_cap_usd is not None else s_cap

        cap_here = min(remaining_budget, s_rem, ad_rem)
        if cand.ad_id in shared_set and shared_cap is not None:
            cap_here = min(cap_here, max(0.0, shared_cap - shared_used))

        if cap_here <= 1e-6:
            continue

        alloc_amt = _clean_num(cap_here)
        allocations.append(
            AllocationItem(
                ad_variant_id=cand.ad_id,
                scope={"scope_id": cand.scope_id},
                allocation_usd=alloc_amt,
            )
        )
        remaining_budget -= float(alloc_amt)
        scope_used[cand.scope_id] = scope_used.get(cand.scope_id, 0.0) + float(alloc_amt)
        if cand.ad_id in shared_set:
            shared_used += float(alloc_amt)

    return allocations, _clean_num(max(0.0, remaining_budget))
