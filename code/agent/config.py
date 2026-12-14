"""Configuration, paths, scoring weights, and LLM provider settings."""

from __future__ import annotations

import os
from pathlib import Path

# Repository paths
CODE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = CODE_DIR.parent
DATASET_DIR = REPO_ROOT / "dataset"
CAMPAIGN_BRIEFS_DIR = DATASET_DIR / "campaign_briefs"
MEDIA_DIR = DATASET_DIR / "media"
EVALUATION_DIR = CODE_DIR / "evaluation"

# SQLite database paths
DB_PATHS = {
    "ads": DATASET_DIR / "ads.sqlite",
    "ad_limits": DATASET_DIR / "ad_limits.sqlite",
    "ab_tests": DATASET_DIR / "ab_tests.sqlite",
    "case_scopes": DATASET_DIR / "case_scopes.sqlite",
    "delivery_report": DATASET_DIR / "delivery_report.sqlite",
    "outcome_reports": DATASET_DIR / "outcome_reports.sqlite",
    "secondary_reports": DATASET_DIR / "secondary_reports.sqlite",
    "video_segment_metrics": DATASET_DIR / "video_segment_metrics.sqlite",
}

# Strategy Decision Engine weights (must sum to 1.0)
DECISION_WEIGHTS = {
    "business_performance": 0.40,
    "creative_quality": 0.20,
    "story_impact": 0.20,
    "media_impact": 0.10,
    "constraint_compliance": 0.10,
}

# Optional multimodal LLM settings (loaded from environment if configured)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

# Token pricing per 1M tokens (USD) for usage_report.md
MODEL_PRICING_PER_1M = {
    "gemini-2.5-flash": {"input": 0.15, "output": 0.60},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "deterministic-cv-nlp-engine": {"input": 0.0, "output": 0.0},
}
