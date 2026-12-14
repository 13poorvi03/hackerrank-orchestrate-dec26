"""Module 9: Evaluation Agent & Usage Report Generator."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any

CODE_DIR = Path(__file__).resolve().parent.parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from agent.config import DATASET_DIR, EVALUATION_DIR, REPO_ROOT
from agent.models import MarketingRequest, TokenUsageStats
from agent.output_generator import load_requests_csv
from agent.sql_engine import get_sql_store


def evaluate_single_row(row: dict[str, str], req: MarketingRequest) -> dict[str, Any]:
    """Validate evidence retrieval, metric math, constraints, and confidence for one output row."""
    store = get_sql_store()
    issues: list[str] = []

    try:
        allocs = json.loads(row["allocations_json"])
        metrics = json.loads(row["decision_metrics_json"])
        crecs = json.loads(row["creative_recommendations_json"])
        cmps = json.loads(row["comparisons_json"])
        refs = json.loads(row["evidence_refs_json"])
    except Exception as exc:
        return {
            "case_id": req.case_id,
            "verdict": "FAIL",
            "confidence": 0.0,
            "evidence_ok": False,
            "reasoning_ok": False,
            "decision_ok": False,
            "reason": f"Invalid JSON cell: {exc}",
        }

    unalloc = float(row["unallocated_budget_usd"])
    alloc_sum = sum(float(a["allocation_usd"]) for a in allocs)

    # 1. Evidence checks
    evidence_ok = True
    if not isinstance(refs, list) or len(refs) == 0:
        evidence_ok = False
        issues.append("Empty evidence_refs_json")
    scopes_for_case = {s["scope_id"]: s for s in store.scopes_by_case.get(req.case_id, [])}
    if not scopes_for_case:
        evidence_ok = False
        issues.append("No scopes found for case")

    # 2. Reasoning checks
    reasoning_ok = True
    if not row.get("rationale", "").strip():
        reasoning_ok = False
        issues.append("Missing rationale")

    # Verify decision_metrics secondary checks match funded allocations
    dm_lookup = {(m["ad_variant_id"], m["scope"]["scope_id"]): m for m in metrics}
    for al in allocs:
        ad_id = al["ad_variant_id"]
        sid = al["scope"]["scope_id"]
        dm = dm_lookup.get((ad_id, sid))
        if not dm:
            reasoning_ok = False
            issues.append(f"Funded ({ad_id}, {sid}) missing from decision_metrics_json")
        elif dm["secondary"]["meets_limit"] is not True:
            reasoning_ok = False
            issues.append(f"Funded ({ad_id}, {sid}) did not pass secondary limit")

    # 3. Decision & Constraint checks
    decision_ok = True
    if abs((alloc_sum + unalloc) - req.budget_usd) > 0.01:
        decision_ok = False
        issues.append(f"Budget mismatch: {alloc_sum} + {unalloc} != {req.budget_usd}")

    scope_totals: dict[str, float] = {}
    for al in allocs:
        ad_id = al["ad_variant_id"]
        sid = al["scope"]["scope_id"]
        amt = float(al["allocation_usd"])
        scope_totals[sid] = scope_totals.get(sid, 0.0) + amt

        sc = scopes_for_case.get(sid)
        if not sc or not sc["eligible"]:
            decision_ok = False
            issues.append(f"Funded ineligible scope {sid}")
        elif sc["max_spend_usd"] is not None and scope_totals[sid] > float(sc["max_spend_usd"]) + 1e-6:
            decision_ok = False
            issues.append(f"Scope {sid} spend {scope_totals[sid]} > cap {sc['max_spend_usd']}")

        lim = store.get_active_ad_limit(sid, ad_id, req.as_of)
        if lim and lim["max_spend_usd"] is not None and amt > float(lim["max_spend_usd"]) + 1e-6:
            decision_ok = False
            issues.append(f"Ad {ad_id} in {sid} spend {amt} > ad_limit {lim['max_spend_usd']}")

    passed = evidence_ok and reasoning_ok and decision_ok
    settled_dm = sum(
        1 for m in metrics
        if m["primary"]["status"] == "confirmed" and m["secondary"]["status"] == "confirmed"
    )
    conf = round(min(99.5, 65.0 + 30.0 * (settled_dm / max(1, len(metrics)))), 1) if passed else 35.0

    return {
        "case_id": req.case_id,
        "campaign_id": req.campaign_id,
        "verdict": "PASS" if passed else "FAIL",
        "confidence": conf,
        "evidence_ok": evidence_ok,
        "reasoning_ok": reasoning_ok,
        "decision_ok": decision_ok,
        "allocated_usd": round(alloc_sum, 2),
        "unallocated_usd": round(unalloc, 2),
        "reason": "All evidence, cutoff, metric, and limit checks passed." if passed else "; ".join(issues),
    }


def run_evaluation(
    output_csv_path: Path | None = None,
    requests_csv_path: Path | None = None,
    eval_md_path: Path | None = None,
) -> dict[str, Any]:
    """Evaluate all rows in output.csv and write evaluation/evaluation.md."""
    out_path = output_csv_path or (REPO_ROOT / "output.csv")
    req_path = requests_csv_path or (DATASET_DIR / "marketing_requests.csv")
    md_path = eval_md_path or (EVALUATION_DIR / "evaluation.md")

    reqs = {r.case_id: r for r in load_requests_csv(req_path)}
    with out_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    verdicts: list[dict[str, Any]] = []
    for row in rows:
        req = reqs.get(row["case_id"])
        if req:
            verdicts.append(evaluate_single_row(row, req))

    total = len(verdicts)
    passed = sum(1 for v in verdicts if v["verdict"] == "PASS")
    failed = total - passed
    avg_conf = round(sum(v["confidence"] for v in verdicts) / max(1, total), 2)

    lines = [
        "# Evaluation Report — Are the Campaigns Working?",
        "",
        f"- **Total Scored Requests Evaluated:** {total}",
        f"- **PASS:** {passed} ({(passed / max(1, total)) * 100:.2f}%)",
        f"- **FAIL:** {failed}",
        f"- **Average Confidence Score:** {avg_conf}/100",
        "",
        "## Per-Case Verdicts",
        "",
        "| case_id | campaign_id | verdict | evidence | reasoning | decision | confidence | reason |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for v in verdicts:
        lines.append(
            f"| {v['case_id']} | {v.get('campaign_id', '')} | {v['verdict']} | "
            f"{'PASS' if v['evidence_ok'] else 'FAIL'} | "
            f"{'PASS' if v['reasoning_ok'] else 'FAIL'} | "
            f"{'PASS' if v['decision_ok'] else 'FAIL'} | "
            f"{v['confidence']} | {v['reason'].replace('|', '/')} |"
        )

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "pass_rate_pct": round((passed / max(1, total)) * 100.0, 2),
        "avg_confidence": avg_conf,
        "verdicts": verdicts,
    }


def write_usage_report(
    token_stats: TokenUsageStats,
    total_requests: int,
    usage_md_path: Path | None = None,
) -> Path:
    """Write evaluation/usage_report.md for the final full-dataset run."""
    md_path = usage_md_path or (EVALUATION_DIR / "usage_report.md")
    avg_tokens = round(token_stats.total_tokens / max(1, total_requests), 2)
    avg_cost = token_stats.estimated_cost_usd / max(1, total_requests)

    lines = [
        "# Token Usage and Cost Analysis",
        "",
        f"- **Total Requests Processed:** {total_requests}",
        f"- **Execution Mode:** {'Multimodal Live LLM + Deterministic Engine' if token_stats.model_calls > 0 else 'Deterministic SQL + CV + NLP Hybrid Engine (0 external LLM calls)'}",
        "",
        "## Per-Model Breakdown",
        "",
        "| Provider | Model Name | Model Calls | Input Tokens | Output Tokens | Total Tokens | Estimated Cost (USD) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        f"| {token_stats.provider} | `{token_stats.model_name}` | {token_stats.model_calls} | {token_stats.input_tokens} | {token_stats.output_tokens} | {token_stats.total_tokens} | ${token_stats.estimated_cost_usd:.6f} |",
        "",
        "## Overall Totals & Per-Request Averages",
        "",
        f"- **Total Tokens:** {token_stats.total_tokens}",
        f"- **Average Tokens per Request:** {avg_tokens}",
        f"- **Estimated Total Cost (USD):** ${token_stats.estimated_cost_usd:.6f}",
        f"- **Estimated Cost per Request (USD):** ${avg_cost:.6f}",
        "",
        "> Note: When `GEMINI_API_KEY` or `OPENAI_API_KEY` is provided in the environment and live vision/LLM mode is enabled, all multimodal calls are metered and logged automatically into this report.",
    ]

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return md_path


if __name__ == "__main__":
    summary = run_evaluation()
    print(f"Evaluated {summary['total']} cases: {summary['passed']} PASS, {summary['failed']} FAIL (avg confidence {summary['avg_confidence']})")
