"""Module 10: Output Generator (Strict CSV & JSON Contract Writer)."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Iterable, Any

from .models import DecisionPlan, MarketingRequest

OUTPUT_COLUMNS = [
    "case_id",
    "allocations_json",
    "unallocated_budget_usd",
    "decision_metrics_json",
    "creative_recommendations_json",
    "comparisons_json",
    "evidence_refs_json",
    "rationale",
]


def discover_output_schema(repo_root: Path) -> list[str]:
    """Read the authoritative submission columns from the provided specification."""
    dataset_dir = repo_root / "dataset"
    sample_path = dataset_dir / "sample_output.csv"
    problem_path = repo_root / "problem_statement.md"
    json_guide_path = dataset_dir / "output_json.md"

    if not sample_path.exists():
        raise ValueError(f"Missing authoritative sample: {sample_path}")

    with sample_path.open("r", encoding="utf-8", newline="") as f:
        sample_columns = list(csv.DictReader(f).fieldnames or [])

    if not sample_columns:
        raise ValueError("sample_output.csv has no header")

    problem_columns: list[str] = []
    if problem_path.exists():
        problem_text = problem_path.read_text(encoding="utf-8")
        output_section = re.split(r"^###\s+`output\.csv`", problem_text, maxsplit=1, flags=re.MULTILINE)
        if len(output_section) == 2:
            section = output_section[1].split("\n## ", 1)[0]
            for line in section.splitlines():
                match = re.match(r"\|\s*`([^`]+)`\s*\|", line)
                if match:
                    problem_columns.append(match.group(1))

    guide_fields: list[str] = []
    if json_guide_path.exists():
        guide_text = json_guide_path.read_text(encoding="utf-8")
        guide_fields = re.findall(r"^##\s+([A-Za-z0-9_]+_json)\s*$", guide_text, flags=re.MULTILINE)

    if problem_columns and problem_columns != sample_columns:
        raise ValueError(
            f"Output schema mismatch: sample_output.csv={sample_columns}, problem_statement.md={problem_columns}"
        )

    json_columns = [column for column in sample_columns if column.endswith("_json")]
    if guide_fields and set(json_columns) != set(guide_fields):
        raise ValueError(
            f"JSON output guide mismatch: sample={json_columns}, output_json.md={guide_fields}"
        )

    return sample_columns


def validate_output_csv(output_path: Path, repo_root: Path, request_count: int) -> dict[str, Any]:
    """Validate headers, row count, JSON arrays, and missing values."""
    schema = discover_output_schema(repo_root)
    issues: list[str] = []
    with output_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        actual_columns = list(reader.fieldnames or [])
        rows = list(reader)

    if actual_columns != schema:
        issues.append(f"Schema mismatch: expected {schema}, got {actual_columns}")
    if len(rows) != request_count:
        issues.append(f"Row count mismatch: expected {request_count}, got {len(rows)}")

    for index, row in enumerate(rows, start=1):
        for column in schema:
            value = row.get(column)
            if value is None or value.strip() == "":
                issues.append(f"Missing value at row {index}, column {column}")
        for column in schema:
            if column.endswith("_json"):
                try:
                    parsed = json.loads(row.get(column, "") or "null")
                    if not isinstance(parsed, list):
                        issues.append(f"Invalid JSON array at row {index}, column {column}")
                except json.JSONDecodeError as exc:
                    issues.append(f"Invalid JSON at row {index}, column {column}: {exc}")

    return {
        "valid": not issues,
        "schema": schema,
        "actual_schema": actual_columns,
        "row_count": len(rows),
        "expected_row_count": request_count,
        "issues": issues,
    }


def _compact_json(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def load_requests_csv(csv_path: Path) -> list[MarketingRequest]:
    """Load marketing_requests.csv or sample_marketing_requests.csv into Pydantic models."""
    requests: list[MarketingRequest] = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            requests.append(
                MarketingRequest(
                    case_id=row["case_id"].strip(),
                    campaign_id=row["campaign_id"].strip(),
                    question=row["question"].strip(),
                    as_of=row["as_of"].strip(),
                    decision_deadline=row["decision_deadline"].strip(),
                    budget_usd=float(row["budget_usd"]),
                    objective=row["objective"].strip(),  # type: ignore[arg-type]
                    success_event=row["success_event"].strip(),
                    outcome_value_usd=float(row["outcome_value_usd"]) if row.get("outcome_value_usd") else None,
                    incentive_cost_usd=float(row["incentive_cost_usd"]) if row.get("incentive_cost_usd") else None,
                    secondary_metric=row["secondary_metric"].strip(),
                    secondary_operator=row["secondary_operator"].strip(),  # type: ignore[arg-type]
                    secondary_limit_pct=float(row["secondary_limit_pct"]),
                )
            )
    return requests


def write_output_csv(
    plans: Iterable[DecisionPlan],
    output_path: Path,
    repo_root: Path | None = None,
) -> Path:
    """Write strict UTF-8 LF output.csv conforming to output_json.md and problem_statement.md."""
    root = repo_root or Path(__file__).resolve().parent.parent.parent
    columns = discover_output_schema(root)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(columns)
        for plan in plans:
            alloc_list = [a.model_dump() for a in plan.allocations]
            values = {
                "case_id": plan.case_id,
                "allocations_json": _compact_json(alloc_list),
                "unallocated_budget_usd": plan.unallocated_budget_usd,
                "decision_metrics_json": _compact_json(plan.decision_metrics),
                "creative_recommendations_json": _compact_json(plan.creative_recommendations),
                "comparisons_json": _compact_json(plan.comparisons),
                "evidence_refs_json": _compact_json(plan.evidence_refs),
                "rationale": plan.rationale,
            }
            unknown = [column for column in columns if column not in values]
            if unknown:
                raise ValueError(f"No value producer for authoritative output columns: {unknown}")
            writer.writerow([values[column] for column in columns])
    return output_path
