"""Module 1: Campaign Understanding Engine."""

from __future__ import annotations

import re
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from .config import CAMPAIGN_BRIEFS_DIR
from .models import (
    CampaignBrief,
    CampaignContext,
    MarketingRequest,
    ParsedDirectives,
)


@lru_cache(maxsize=1)
def load_all_briefs() -> dict[str, CampaignBrief]:
    """Load and index all markdown campaign briefs by campaign_id."""
    briefs: dict[str, CampaignBrief] = {}
    if not CAMPAIGN_BRIEFS_DIR.exists():
        return briefs

    for md_path in sorted(CAMPAIGN_BRIEFS_DIR.glob("*.md")):
        raw = md_path.read_text(encoding="utf-8")
        cid_match = re.search(r"\*\*Campaign ID\*\*\s*`([^`]+)`", raw)
        if not cid_match:
            continue
        cid = cid_match.group(1).strip()

        title_match = re.search(r"^#\s+(.+)$", raw, re.MULTILINE)
        title = title_match.group(1).strip() if title_match else md_path.stem
        brand = title.split("·")[0].strip() if "·" in title else title

        summary = ""
        sec_about = re.search(r"## What the campaign is about\s+(.*?)(?=\n## |\Z)", raw, re.DOTALL)
        if sec_about:
            summary = " ".join(sec_about.group(1).strip().split())

        pm_match = re.search(r"\*\*Primary metric\*\*\s*(.+)", raw)
        qo_match = re.search(r"\*\*Qualifying outcome\*\*\s*(.+)", raw)
        tb_match = re.search(r"\*\*Total budget\*\*\s*USD\s*([\d,.]+)", raw)
        ta_match = re.search(r"\*\*Testing allowance\*\*\s*Up to USD\s*([\d,.]+)", raw)
        dd_match = re.search(r"\*\*Decision deadline\*\*\s*(.+)", raw)

        briefs[cid] = CampaignBrief(
            campaign_id=cid,
            title=title,
            brand=brand,
            brief_file=str(md_path.relative_to(CAMPAIGN_BRIEFS_DIR.parent.parent)).replace("\\", "/"),
            summary=summary,
            primary_metric_desc=pm_match.group(1).strip() if pm_match else "",
            qualifying_outcome_desc=qo_match.group(1).strip() if qo_match else "",
            total_budget_usd=float(tb_match.group(1).replace(",", "")) if tb_match else None,
            testing_allowance_usd=float(ta_match.group(1).replace(",", "")) if ta_match else None,
            decision_deadline_desc=dd_match.group(1).strip() if dd_match else "",
            raw_markdown=raw,
        )
    return briefs


def _parse_date(date_str: str) -> datetime | None:
    try:
        return datetime.strptime(date_str.strip(), "%Y-%m-%d")
    except Exception:
        return None


def parse_directives(req: MarketingRequest) -> ParsedDirectives:
    """Extract structured rules, caps, test specs, and compliance cues from question."""
    q = req.question
    q_lower = q.lower()
    d = ParsedDirectives()

    # Minimum confirmed outcomes threshold
    min_match = re.search(r"require at least\s+(\d+)\s+confirmed outcomes", q_lower)
    if min_match:
        d.min_confirmed_outcomes = int(min_match.group(1))

    # Block selection vs full-budget reservations
    if "no partial blocks" in q_lower or "book at most one complete block" in q_lower:
        d.is_block_selection = True
    if "full-budget alternatives" in q_lower or "leave the budget unallocated if neither offers positive net value" in q_lower:
        d.is_reservation_selection = True

    # Shared cap parsing with effective dates
    shared_ads_m = re.search(r"shared cap covers\s+(ad_\d+)\s+and\s+(ad_\d+)\s+together", q_lower)
    if shared_ads_m:
        d.shared_cap_ads = [shared_ads_m.group(1), shared_ads_m.group(2)]
        cap_entries = re.findall(
            r"effective on\s+(\d{4}-\d{2}-\d{2})\s+(?:was|is)\s+\$(\d+(?:\.\d+)?)",
            q_lower,
        )
        valid_caps = [
            (dt_s, float(val))
            for dt_s, val in cap_entries
            if dt_s <= req.as_of
        ]
        if valid_caps:
            valid_caps.sort(key=lambda x: x[0])
            d.shared_cap_usd = valid_caps[-1][1]

    # Signed per-ad contributions (e.g. "$22 per qualifying unit for ad_09 and $25 for ad_11")
    for m in re.finditer(r"\$(\d+(?:\.\d+)?)\s*(?:per qualifying (?:unit|order)\s+)?for\s+(ad_\d+)", q_lower):
        d.ad_signed_contributions[m.group(2)] = float(m.group(1))

    # Reference delivery extracts
    d.reference_delivery_ids = re.findall(r"\bdelivery_\d+\b", q)

    # Question intents
    if any(w in q_lower for w in ["a/b", "comparison", "completed arm", "completed trial", "assigned-arm", "past campaign report", "credits a single creative edit"]):
        d.asks_ab_comparison = True
    if any(w in q_lower for w in ["propose", "test", "experiment", "recommend a", "sketch the two-arm", "draft a controlled", "how would you test", "comparison if it addresses"]):
        d.asks_proposed_test = True
    if any(w in q_lower for w in ["creative edit", "creative recommendation", "keep visible", "suggest one idea", "timestamp", "image detail", "line of copy", "visual element", "carry over"]):
        d.asks_creative_recommendation = True
    if any(w in q_lower for w in ["placement review", "placement approval", "signed placement", "signed storefront", "inventory note", "inventory reservation", "actual", "trafficking", "handoff", "cleared", "eligible for that slot"]):
        d.asks_placement_compliance = True

    # Test budget parameters
    arm_media_m = re.search(r"\$(\d+(?:\.\d+)?)\s+(?:of media\s+)?(?:per|for each)\s+arm", q_lower)
    if arm_media_m:
        d.test_arm_media_usd = float(arm_media_m.group(1))
    setup_m = re.search(r"\$(\d+(?:\.\d+)?)\s+setup fee", q_lower)
    if setup_m:
        d.test_setup_fee_usd = float(setup_m.group(1))

    # Draft creative question
    draft_q_m = re.search(r"draft creative question is\s+[‘'\"]([^’'\"]+)[’'\"]", q, re.IGNORECASE)
    if draft_q_m:
        d.draft_creative_question = draft_q_m.group(1).strip()

    return d


def understand_campaign(req: MarketingRequest) -> CampaignContext:
    """Module 1 entry point: build unified CampaignContext from brief + request."""
    briefs = load_all_briefs()
    brief = briefs.get(req.campaign_id) or CampaignBrief(
        campaign_id=req.campaign_id,
        title=req.campaign_id,
        brand=req.campaign_id,
        brief_file="",
        summary="",
        primary_metric_desc=req.objective,
        qualifying_outcome_desc=req.success_event,
    )
    directives = parse_directives(req)

    obj_labels = {
        "cost_per_outcome": f"Minimize cost per {req.success_event} (USD)",
        "max_confirmed_outcomes": f"Maximize confirmed {req.success_event} count",
        "net_value": f"Maximize net contribution value from {req.success_event} (USD)",
    }
    business_kpi = obj_labels.get(req.objective, req.objective)

    constraints: list[str] = [
        f"Budget ceiling: ${req.budget_usd:g}",
        f"Secondary guard: {req.secondary_metric} {req.secondary_operator} {req.secondary_limit_pct:g}%",
        f"Evidence cutoff (as_of): {req.as_of}",
        f"Decision deadline: {req.decision_deadline}",
    ]
    if directives.min_confirmed_outcomes is not None:
        constraints.append(f"Minimum confirmed outcomes: {directives.min_confirmed_outcomes}")
    if directives.shared_cap_usd is not None:
        constraints.append(
            f"Shared cap on {', '.join(directives.shared_cap_ads)}: ${directives.shared_cap_usd:g}"
        )
    if directives.is_block_selection:
        constraints.append("Indivisible block booking: at most 1 complete block, no partial blocks")
    if directives.is_reservation_selection:
        constraints.append("Full-budget reservation: at most 1 reservation, must yield positive net value")

    return CampaignContext(
        request=req,
        brief=brief,
        directives=directives,
        business_kpi=business_kpi,
        constraints_summary=constraints,
    )
