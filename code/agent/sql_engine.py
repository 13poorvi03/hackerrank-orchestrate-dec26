"""Module 2: SQL Intelligence Engine across all 8 SQLite databases."""

from __future__ import annotations

import sqlite3
from functools import lru_cache
from typing import Any

from .config import DB_PATHS
from .models import (
    CampaignContext,
    CandidateEvaluation,
    MarketingRequest,
)


class SQLIntelligenceStore:
    """In-memory indexed store loaded from all 8 SQLite databases for fast, exact querying."""

    def __init__(self) -> None:
        self.ads_by_id: dict[str, dict[str, Any]] = {}
        self.ads_by_campaign: dict[str, list[dict[str, Any]]] = {}
        self.scopes_by_case: dict[str, list[dict[str, Any]]] = {}
        self.scopes_by_id: dict[str, dict[str, Any]] = {}
        self.limits_by_scope_ad: dict[tuple[str, str], list[dict[str, Any]]] = {}
        self.limits_by_scope: dict[str, list[dict[str, Any]]] = {}
        self.deliveries_by_id: dict[str, dict[str, Any]] = {}
        self.deliveries_by_scope: dict[str, list[dict[str, Any]]] = {}
        self.outcomes_by_delivery: dict[str, list[dict[str, Any]]] = {}
        self.secondary_by_delivery: dict[str, list[dict[str, Any]]] = {}
        self.ab_tests_by_id: dict[str, list[dict[str, Any]]] = {}
        self.ab_tests_by_delivery: dict[str, list[dict[str, Any]]] = {}
        self.video_segments_by_delivery: dict[str, list[dict[str, Any]]] = {}
        self._load_all()

    @staticmethod
    def _fetch_all(db_key: str, table: str) -> list[dict[str, Any]]:
        conn = sqlite3.connect(f"file:{DB_PATHS[db_key]}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(f'SELECT * FROM "{table}"').fetchall()]
        conn.close()
        return rows

    def _load_all(self) -> None:
        for row in self._fetch_all("ads", "ads"):
            self.ads_by_id[row["ad_id"]] = row
            self.ads_by_campaign.setdefault(row["campaign_id"], []).append(row)

        for row in self._fetch_all("case_scopes", "case_scopes"):
            self.scopes_by_id[row["scope_id"]] = row
            if row["case_id"]:
                self.scopes_by_case.setdefault(row["case_id"], []).append(row)

        for row in self._fetch_all("ad_limits", "ad_limits"):
            self.limits_by_scope_ad.setdefault((row["scope_id"], row["ad_id"]), []).append(row)
            self.limits_by_scope.setdefault(row["scope_id"], []).append(row)

        for row in self._fetch_all("delivery_report", "delivery_report"):
            self.deliveries_by_id[row["delivery_id"]] = row
            self.deliveries_by_scope.setdefault(row["scope_id"], []).append(row)

        for row in self._fetch_all("outcome_reports", "outcome_reports"):
            self.outcomes_by_delivery.setdefault(row["delivery_id"], []).append(row)

        for row in self._fetch_all("secondary_reports", "secondary_reports"):
            self.secondary_by_delivery.setdefault(row["delivery_id"], []).append(row)

        for row in self._fetch_all("ab_tests", "ab_tests"):
            self.ab_tests_by_id.setdefault(row["comparison_id"], []).append(row)
            self.ab_tests_by_delivery.setdefault(row["delivery_id"], []).append(row)

        for row in self._fetch_all("video_segment_metrics", "video_segment_metrics"):
            self.video_segments_by_delivery.setdefault(row["delivery_id"], []).append(row)

    def get_active_ad_limit(self, scope_id: str, ad_id: str, as_of: str) -> dict[str, Any] | None:
        """Return latest ad_limits row visible and effective at as_of."""
        rows = self.limits_by_scope_ad.get((scope_id, ad_id), [])
        active = [
            r for r in rows
            if r["reported_on"] <= as_of and r["effective_on"] <= as_of
        ]
        if not active:
            return None
        active.sort(key=lambda r: (r["effective_on"], r["reported_on"], r["limit_id"]), reverse=True)
        return active[0]

    def get_scope_active_limits(self, scope_id: str, as_of: str) -> list[dict[str, Any]]:
        """Return all active limits for a scope at as_of."""
        rows = self.limits_by_scope.get(scope_id, [])
        latest_by_ad: dict[str, dict[str, Any]] = {}
        for r in rows:
            if r["reported_on"] <= as_of and r["effective_on"] <= as_of:
                prev = latest_by_ad.get(r["ad_id"])
                if not prev or (r["effective_on"], r["reported_on"], r["limit_id"]) > (
                    prev["effective_on"], prev["reported_on"], prev["limit_id"]
                ):
                    latest_by_ad[r["ad_id"]] = r
        return list(latest_by_ad.values())

    def get_ab_tests_for_case(self, case_id: str, as_of: str) -> list[dict[str, Any]]:
        """Find all completed A/B comparisons touching deliveries in this case visible by as_of."""
        scopes = self.scopes_by_case.get(case_id, [])
        case_deliveries = set()
        for s in scopes:
            for d in self.deliveries_by_scope.get(s["scope_id"], []):
                if d["delivery_date"] <= as_of:
                    case_deliveries.add(d["delivery_id"])

        matched_cids: set[str] = set()
        for did in case_deliveries:
            for ab in self.ab_tests_by_delivery.get(did, []):
                if ab["reported_on"] <= as_of:
                    matched_cids.add(ab["comparison_id"])

        results: list[dict[str, Any]] = []
        for comp_id in sorted(matched_cids):
            arms = [a for a in self.ab_tests_by_id[comp_id] if a["reported_on"] <= as_of]
            arms.sort(key=lambda x: (x["arm_id"], x["delivery_id"]))
            results.append({"comparison_id": comp_id, "arms": arms})
        return results

    def get_video_segments(self, delivery_id: str, as_of: str) -> list[dict[str, Any]]:
        segs = [
            s for s in self.video_segments_by_delivery.get(delivery_id, [])
            if s["reported_on"] <= as_of
        ]
        segs.sort(key=lambda x: x["segment_start_ms"])
        return segs


@lru_cache(maxsize=1)
def get_sql_store() -> SQLIntelligenceStore:
    return SQLIntelligenceStore()


def _check_secondary_limit(value: float, operator: str, limit_pct: float) -> bool:
    if operator == "<=":
        return value <= limit_pct
    if operator == ">=":
        return value >= limit_pct
    return value <= limit_pct


def evaluate_delivery_metrics(
    store: SQLIntelligenceStore,
    req: MarketingRequest,
    context: CampaignContext,
) -> tuple[list[CandidateEvaluation], list[CandidateEvaluation]]:
    """
    Query all SQLite tables for case_id up to as_of.
    Returns (client_candidates, peer_candidates).
    """
    scopes = store.scopes_by_case.get(req.case_id, [])
    client_candidates: list[CandidateEvaluation] = []
    peer_candidates: list[CandidateEvaluation] = []

    for scope in scopes:
        sid = scope["scope_id"]
        deliveries = [
            d for d in store.deliveries_by_scope.get(sid, [])
            if d["delivery_date"] <= req.as_of
        ]
        # Group deliveries by ad_id within scope
        by_ad: dict[str, list[dict[str, Any]]] = {}
        for d in deliveries:
            by_ad.setdefault(d["ad_id"], []).append(d)

        for ad_id, ad_dels in sorted(by_ad.items()):
            ad_meta = store.ads_by_id.get(ad_id, {})
            ad_source = ad_meta.get("ad_source", "campaign")
            brand = ad_meta.get("brand", context.brief.brand)

            impressions = sum(d["impressions"] for d in ad_dels)
            clicks = sum(d["clicks"] for d in ad_dels)
            interactions = sum(d["interactions"] or 0 for d in ad_dels)
            video_starts = sum(d["video_starts"] or 0 for d in ad_dels)
            spend_usd = round(sum(float(d["spend_usd"]) for d in ad_dels), 2)
            ctr_pct = round((clicks / impressions) * 100.0, 2) if impressions > 0 else 0.0

            # Outcomes at as_of
            outcome_counts: list[int] = []
            outcome_report_ids: list[str] = []
            outcome_pending = False
            funnel_counts: list[int] = []

            for d in ad_dels:
                outs = [
                    o for o in store.outcomes_by_delivery.get(d["delivery_id"], [])
                    if o["reported_on"] <= req.as_of
                ]
                # Latest report per event
                latest_by_event: dict[str, dict[str, Any]] = {}
                for o in outs:
                    prev = latest_by_event.get(o["event"])
                    if not prev or (o["reported_on"], o["report_id"]) > (prev["reported_on"], prev["report_id"]):
                        latest_by_event[o["event"]] = o

                target_out = latest_by_event.get(req.success_event)
                if target_out:
                    outcome_report_ids.append(target_out["report_id"])
                    if target_out["count"] is None or (target_out["settles_on"] and target_out["settles_on"] > req.as_of):
                        outcome_pending = True
                    else:
                        outcome_counts.append(int(target_out["count"]))
                else:
                    outcome_pending = True

                for ev_name, o_row in latest_by_event.items():
                    if o_row["stage"] == "funnel" and o_row["count"] is not None:
                        funnel_counts.append(int(o_row["count"]))

            if outcome_pending or not outcome_counts:
                qualifying_outcomes = None
                outcome_status = "pending" if outcome_report_ids else "unavailable"
            else:
                qualifying_outcomes = sum(outcome_counts)
                outcome_status = "confirmed"

            # Secondary metric at as_of
            sec_num_sum = 0
            sec_den_sum = 0
            sec_pending = False
            sec_missing = False
            sec_report_ids: list[str] = []
            sec_expected: str | None = None
            sec_window: int | None = None

            for d in ad_dels:
                secs = [
                    s for s in store.secondary_by_delivery.get(d["delivery_id"], [])
                    if s["reported_on"] <= req.as_of and s["metric"] == req.secondary_metric
                ]
                if not secs:
                    sec_missing = True
                    continue
                secs.sort(key=lambda r: (r["reported_on"], r["report_id"]), reverse=True)
                s_row = secs[0]
                sec_report_ids.append(s_row["report_id"])
                sec_window = s_row["window_days"]
                if s_row["numerator"] is None or (s_row["settles_on"] and s_row["settles_on"] > req.as_of):
                    sec_pending = True
                    sec_expected = s_row["settles_on"]
                else:
                    sec_num_sum += int(s_row["numerator"])
                    sec_den_sum += int(s_row["denominator"])

            if sec_pending:
                secondary_value = None
                secondary_status = "pending"
                meets_limit = None
            elif sec_missing or sec_den_sum == 0:
                secondary_value = None
                secondary_status = "unavailable"
                meets_limit = None
            else:
                secondary_value = round((sec_num_sum / sec_den_sum) * 100.0, 2)
                secondary_status = "confirmed"
                meets_limit = _check_secondary_limit(
                    secondary_value, req.secondary_operator, req.secondary_limit_pct
                )

            # Ad limit at as_of
            active_limit = store.get_active_ad_limit(sid, ad_id, req.as_of)
            scope_cap = float(scope["max_spend_usd"]) if scope["max_spend_usd"] is not None else 0.0
            ad_cap = float(active_limit["max_spend_usd"]) if (active_limit and active_limit["max_spend_usd"] is not None) else None
            effective_cap = scope_cap
            if ad_cap is not None:
                effective_cap = min(effective_cap, ad_cap)
            if not scope["eligible"]:
                effective_cap = 0.0

            # Primary metric calculation
            cpa_usd: float | None = None
            net_val: float | None = None
            net_val_per_spend: float | None = None
            roas_proxy: float | None = None

            # Per-ad contribution override (from question or ad_limits reason)
            contrib_per_order = context.directives.ad_signed_contributions.get(ad_id)
            if contrib_per_order is None and active_limit:
                import re
                m_c = re.search(r"contribution is \$(\d+(?:\.\d+)?)\s+per qualifying", active_limit["reason"].lower())
                if m_c:
                    contrib_per_order = float(m_c.group(1))
            if contrib_per_order is None:
                contrib_per_order = req.outcome_value_usd

            incentive_cost = req.incentive_cost_usd or 0.0

            if qualifying_outcomes is not None and qualifying_outcomes > 0 and spend_usd > 0:
                cpa_usd = round(spend_usd / qualifying_outcomes, 2)

            if qualifying_outcomes is not None and contrib_per_order is not None:
                net_val = round(qualifying_outcomes * (contrib_per_order - incentive_cost) - spend_usd, 2)
                if spend_usd > 0:
                    net_val_per_spend = round(net_val / spend_usd, 4)
                    roas_proxy = round((qualifying_outcomes * contrib_per_order) / spend_usd, 2)

            # Determine primary metric fields matching objective
            if req.objective == "cost_per_outcome":
                primary_name = "cost_per_outcome"
                primary_unit = "USD"
                primary_value = cpa_usd
                primary_status = "confirmed" if cpa_usd is not None else ("unavailable" if qualifying_outcomes == 0 else outcome_status)
            elif req.objective == "max_confirmed_outcomes":
                primary_name = "max_confirmed_outcomes"
                primary_unit = "count"
                primary_value = float(qualifying_outcomes) if qualifying_outcomes is not None else None
                primary_status = outcome_status
            else:  # net_value
                primary_name = "net_value"
                primary_unit = "USD"
                primary_value = net_val
                primary_status = outcome_status if net_val is not None else "unavailable"

            # Check block / reservation metadata
            block_quote = None
            proj_outcomes = None
            proj_net = None
            if active_limit and "indivisible booking" in active_limit["reason"].lower() and ad_cap is not None:
                block_quote = ad_cap
                if qualifying_outcomes is not None and spend_usd > 0:
                    import math
                    proj_outcomes = math.floor((block_quote / spend_usd) * qualifying_outcomes)
            if active_limit and "signed account finance terms for this full" in active_limit["reason"].lower() and ad_cap is not None:
                block_quote = ad_cap
                if qualifying_outcomes is not None and spend_usd > 0 and contrib_per_order is not None:
                    import math
                    proj_outcomes = math.floor(block_quote * (qualifying_outcomes / spend_usd))
                    proj_net = round(proj_outcomes * (contrib_per_order - incentive_cost) - block_quote, 2)

            cand = CandidateEvaluation(
                ad_id=ad_id,
                scope_id=sid,
                region=scope["region"] or "",
                country=scope["country"] or "",
                channel=scope["channel"] or "",
                audience=scope["audience"] or "",
                ad_source=ad_source,
                brand=brand,
                eligible_scope=bool(scope["eligible"]),
                scope_cap_usd=scope_cap,
                ad_limit_cap_usd=ad_cap,
                ad_limit_reason=active_limit["reason"] if active_limit else None,
                ad_limit_id=active_limit["limit_id"] if active_limit else None,
                effective_cap_usd=effective_cap,
                remaining_capacity=active_limit["remaining_capacity"] if active_limit else None,
                delivery_ids=[d["delivery_id"] for d in ad_dels],
                delivery_dates=[d["delivery_date"] for d in ad_dels],
                impressions=impressions,
                clicks=clicks,
                interactions=interactions,
                video_starts=video_starts,
                ctr_pct=ctr_pct,
                spend_usd=spend_usd,
                funnel_count=sum(funnel_counts) if funnel_counts else None,
                qualifying_outcomes=qualifying_outcomes,
                outcome_status=outcome_status,
                outcome_report_ids=outcome_report_ids,
                primary_name=primary_name,
                primary_value=primary_value,
                primary_unit=primary_unit,
                primary_status=primary_status,
                secondary_name=req.secondary_metric,
                secondary_numerator=sec_num_sum if secondary_status == "confirmed" else None,
                secondary_denominator=sec_den_sum if secondary_status == "confirmed" else None,
                secondary_window_days=sec_window,
                secondary_value=secondary_value,
                secondary_status=secondary_status,
                secondary_expected_date=sec_expected,
                secondary_report_ids=sec_report_ids,
                meets_limit=meets_limit,
                net_value_usd=net_val,
                net_value_per_spend=net_val_per_spend,
                roas_proxy=roas_proxy,
                cpa_usd=cpa_usd,
                block_quote_usd=block_quote,
                reservation_contrib_per_order=contrib_per_order,
                projected_outcomes=proj_outcomes,
                projected_net_value_usd=proj_net,
            )

            if ad_source == "peer" or not scope["eligible"]:
                if ad_source == "peer":
                    peer_candidates.append(cand)
                else:
                    # Keep ineligible scope candidate in client list only for diagnostics/metrics if needed, marked eligible_scope=False
                    client_candidates.append(cand)
            else:
                client_candidates.append(cand)

    return client_candidates, peer_candidates
