"""Pydantic data models for the 10-module AI Marketing Decision Agent."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class MarketingRequest(BaseModel):
    case_id: str
    campaign_id: str
    question: str
    as_of: str
    decision_deadline: str
    budget_usd: float
    objective: Literal["cost_per_outcome", "net_value", "max_confirmed_outcomes"]
    success_event: str
    outcome_value_usd: Optional[float] = None
    incentive_cost_usd: Optional[float] = None
    secondary_metric: str
    secondary_operator: Literal["<=", ">="]
    secondary_limit_pct: float


class CampaignBrief(BaseModel):
    campaign_id: str
    title: str
    brand: str
    brief_file: str
    summary: str
    primary_metric_desc: str
    qualifying_outcome_desc: str
    total_budget_usd: Optional[float] = None
    testing_allowance_usd: Optional[float] = None
    decision_deadline_desc: str = ""
    raw_markdown: str = ""


class ParsedDirectives(BaseModel):
    """Structured constraints and directives extracted from request question and ad_limits."""
    min_confirmed_outcomes: Optional[int] = None
    is_block_selection: bool = False
    is_reservation_selection: bool = False
    shared_cap_ads: list[str] = Field(default_factory=list)
    shared_cap_usd: Optional[float] = None
    ad_signed_contributions: dict[str, float] = Field(default_factory=dict)
    reference_delivery_ids: list[str] = Field(default_factory=list)
    asks_ab_comparison: bool = False
    asks_proposed_test: bool = False
    asks_creative_recommendation: bool = False
    asks_placement_compliance: bool = False
    test_arm_media_usd: Optional[float] = None
    test_setup_fee_usd: float = 0.0
    test_result_deadline: Optional[str] = None
    draft_creative_question: Optional[str] = None
    target_markets: list[str] = Field(default_factory=list)


class CampaignContext(BaseModel):
    request: MarketingRequest
    brief: CampaignBrief
    directives: ParsedDirectives
    business_kpi: str
    constraints_summary: list[str]


class ImageCreativeScore(BaseModel):
    ad_id: str
    media_path: str
    product_visibility: float = Field(ge=0, le=10)
    brand_visibility: float = Field(ge=0, le=10)
    logo_visibility: float = Field(ge=0, le=10)
    cta_visibility: float = Field(ge=0, le=10)
    text_density: float = Field(ge=0, le=10)
    visual_clarity: float = Field(ge=0, le=10)
    information_overload_risk: float = Field(ge=0, le=10)
    color_contrast: float = Field(ge=0, le=10)
    product_prominence: float = Field(ge=0, le=10)
    visual_hierarchy: float = Field(ge=0, le=10)
    creative_quality_score: float = Field(ge=0, le=10)
    detected_elements: list[str] = Field(default_factory=list)
    visual_summary: str = ""
    analysis_mode: str = "cv+semantic"


class VideoSegmentInsight(BaseModel):
    segment_report_id: str
    delivery_id: str
    start_ms: int
    end_ms: int
    playbacks_at_start: int
    playbacks_at_end: int
    retention_pct: float
    cta_clicks: int
    cta_rate_per_100: float


class VideoCreativeScore(BaseModel):
    ad_id: str
    media_path: str
    opening_hook: float = Field(ge=0, le=10)
    product_appearance: float = Field(ge=0, le=10)
    brand_exposure_duration: float = Field(ge=0, le=10)
    cta_timing: float = Field(ge=0, le=10)
    engagement_moments: float = Field(ge=0, le=10)
    scene_transitions: float = Field(ge=0, le=10)
    product_demonstration: float = Field(ge=0, le=10)
    visual_storytelling: float = Field(ge=0, le=10)
    video_impact_score: float = Field(ge=0, le=10)
    peak_segment_ref: Optional[str] = None
    peak_segment_cta_rate: Optional[float] = None
    opening_cta_rate: Optional[float] = None
    played_window_ms: Optional[tuple[int, int]] = None
    video_summary: str = ""


class StoryImpactScore(BaseModel):
    ad_id: str
    problem_presence: float = Field(ge=0, le=10)
    solution_presence: float = Field(ge=0, le=10)
    product_integration: float = Field(ge=0, le=10)
    transformation_before_after: float = Field(ge=0, le=10)
    emotional_triggers: list[str] = Field(default_factory=list)
    emotional_trigger_score: float = Field(ge=0, le=10)
    cta_strength: float = Field(ge=0, le=10)
    story_score: float = Field(ge=0, le=10)
    narrative_archetype: str = ""
    persuasion_explanation: str = ""


class CandidateEvaluation(BaseModel):
    ad_id: str
    scope_id: str
    region: str
    country: str
    channel: str
    audience: str
    ad_source: str
    brand: str
    eligible_scope: bool
    scope_cap_usd: Optional[float] = None
    ad_limit_cap_usd: Optional[float] = None
    ad_limit_reason: Optional[str] = None
    ad_limit_id: Optional[str] = None
    effective_cap_usd: float = 0.0
    remaining_capacity: Optional[int] = None
    delivery_ids: list[str] = Field(default_factory=list)
    delivery_dates: list[str] = Field(default_factory=list)
    impressions: int = 0
    clicks: int = 0
    interactions: int = 0
    video_starts: int = 0
    ctr_pct: float = 0.0
    spend_usd: float = 0.0
    funnel_count: Optional[int] = None
    qualifying_outcomes: Optional[int] = None
    outcome_status: str = "unavailable"
    outcome_report_ids: list[str] = Field(default_factory=list)
    primary_name: str = ""
    primary_value: Optional[float] = None
    primary_unit: str = "USD"
    primary_status: str = "unavailable"
    secondary_name: str = ""
    secondary_numerator: Optional[int] = None
    secondary_denominator: Optional[int] = None
    secondary_window_days: Optional[int] = None
    secondary_value: Optional[float] = None
    secondary_status: str = "unavailable"
    secondary_expected_date: Optional[str] = None
    secondary_report_ids: list[str] = Field(default_factory=list)
    meets_limit: Optional[bool] = None
    net_value_usd: Optional[float] = None
    net_value_per_spend: Optional[float] = None
    roas_proxy: Optional[float] = None
    cpa_usd: Optional[float] = None
    # Multimodal scores
    business_performance_score: float = 0.0
    creative_quality_score: float = 0.0
    story_score: float = 0.0
    media_impact_score: float = 0.0
    constraint_compliance_score: float = 0.0
    final_campaign_score: float = 0.0
    creative_compliant: bool = True
    compliance_notes: list[str] = Field(default_factory=list)
    gate_passed: bool = False
    gate_failure_reasons: list[str] = Field(default_factory=list)
    # Reservation / block metadata
    block_quote_usd: Optional[float] = None
    reservation_contrib_per_order: Optional[float] = None
    projected_outcomes: Optional[int] = None
    projected_net_value_usd: Optional[float] = None


class AllocationItem(BaseModel):
    ad_variant_id: str
    scope: dict[str, str]
    allocation_usd: int | float


class DecisionPlan(BaseModel):
    case_id: str
    campaign_id: str
    allocations: list[AllocationItem] = Field(default_factory=list)
    unallocated_budget_usd: float | int = 0
    decision_metrics: list[dict[str, Any]] = Field(default_factory=list)
    creative_recommendations: list[dict[str, Any]] = Field(default_factory=list)
    comparisons: list[dict[str, Any]] = Field(default_factory=list)
    evidence_refs: list[dict[str, Any]] = Field(default_factory=list)
    rationale: str = ""
    strategist_summary: str = ""
    ranked_candidates: list[CandidateEvaluation] = Field(default_factory=list)
    ab_test_findings: list[dict[str, Any]] = Field(default_factory=list)
    confidence_score: float = 0.0
    evaluation_verdict: Optional[dict[str, Any]] = None
    agent_trace: list[dict[str, Any]] = Field(default_factory=list)


class TokenUsageStats(BaseModel):
    provider: str = "local-hybrid"
    model_name: str = "deterministic-cv-nlp-engine"
    model_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
