"""CLI entry point for the AI Marketing Decision Agent."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from agent.config import DATASET_DIR, GEMINI_API_KEY, OPENAI_API_KEY, REPO_ROOT
from agent.models import TokenUsageStats
from agent.orchestrator import run_case
from agent.output_generator import load_requests_csv, write_output_csv
from evaluation.main import run_evaluation, write_usage_report


def run_pipeline(
    requests_csv: Path,
    output_csv: Path,
    use_live_vision: bool = False,
    run_eval: bool = True,
) -> None:
    requests = load_requests_csv(requests_csv)
    tracker = TokenUsageStats()
    plans = [
        run_case(req, token_tracker=tracker, use_live_vision=use_live_vision)
        for req in requests
    ]
    write_output_csv(plans, output_csv)
    print(f"Wrote {len(plans)} campaign plans to {output_csv}")

    if run_eval:
        write_usage_report(tracker, len(requests))
        summary = run_evaluation(output_csv_path=output_csv, requests_csv_path=requests_csv)
        print(
            f"Evaluation complete: {summary['passed']}/{summary['total']} PASS "
            f"({summary['pass_rate_pct']}%), avg confidence {summary['avg_confidence']}"
        )


def compare_against_samples() -> None:
    """Run agent on dataset/sample_marketing_requests.csv and compare allocations with sample_output.csv."""
    sample_reqs = load_requests_csv(DATASET_DIR / "sample_marketing_requests.csv")
    with (DATASET_DIR / "sample_output.csv").open("r", encoding="utf-8") as f:
        expected = {r["case_id"]: r for r in csv.DictReader(f)}

    tracker = TokenUsageStats()
    exact_alloc = 0
    mismatches = []
    for req in sample_reqs:
        plan = run_case(req, token_tracker=tracker)
        got = [(a.ad_variant_id, a.scope["scope_id"], float(a.allocation_usd)) for a in plan.allocations]
        exp_allocs = json.loads(expected[req.case_id]["allocations_json"])
        exp = [(a["ad_variant_id"], a["scope"]["scope_id"], float(a["allocation_usd"])) for a in exp_allocs]
        if sorted(got) == sorted(exp):
            exact_alloc += 1
        else:
            mismatches.append((req.case_id, got, exp))

    print(f"Sample allocation exact match: {exact_alloc}/{len(sample_reqs)}")
    for cid, got, exp in mismatches:
        print(f"  DIFF {cid}: got={got} vs exp={exp}")


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Marketing Decision Agent CLI")
    parser.add_argument("--input", type=Path, default=DATASET_DIR / "marketing_requests.csv")
    parser.add_argument("--output", type=Path, default=REPO_ROOT / "output.csv")
    parser.add_argument("--live-vision", action="store_true", default=bool(GEMINI_API_KEY or OPENAI_API_KEY))
    parser.add_argument("--check-samples", action="store_true", help="Benchmark against 37 sample_output.csv cases")
    args = parser.parse_args()

    if args.check_samples:
        compare_against_samples()
    else:
        run_pipeline(args.input, args.output, use_live_vision=args.live_vision, run_eval=True)


if __name__ == "__main__":
    main()
