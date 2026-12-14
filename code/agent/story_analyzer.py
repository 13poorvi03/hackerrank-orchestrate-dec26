"""Module 5: Story Impact Analyzer (Narrative Understanding Engine)."""

from __future__ import annotations

import re
from typing import Any

from .models import ImageCreativeScore, StoryImpactScore, VideoCreativeScore

EMOTIONAL_TRIGGER_LEXICON: dict[str, list[str]] = {
    "trust": ["verify", "verified", "eligible", "check", "guarantee", "safe", "safer", "pass", "passes", "governed", "receipt", "official", "confirmed", "terms"],
    "convenience": ["fast", "faster", "minutes", "pickup", "schedule", "ahead", "tight break", "easy", "without code", "one prompt", "auto-repeat", "delivered", "instant"],
    "excitement": ["new", "limited", "holiday", "secret", "adventure", "win", "battle", "launch", "discover", "exclusive", "remastered"],
    "savings": ["save", "free", "less", "$", "deal", "trade-in", "rewards", "affordable", "low prices", "5%", "bonus"],
    "comfort": ["cozy", "home", "family", "comfort", "calm", "smooth", "creamy", "indulgent", "gentle"],
    "aspiration": ["pro", "future", "upgrade", "build", "ship", "faster", "predictable", "power", "studio", "hero"],
}

STRONG_CTAS = {"download", "install now", "shop now", "book now", "request a demo", "check trade-in value", "open the starter exercise", "sign up"}


def analyze_story_impact(
    ad: dict[str, Any],
    brief_summary: str = "",
    img_score: ImageCreativeScore | None = None,
    vid_score: VideoCreativeScore | None = None,
) -> StoryImpactScore:
    """
    Module 5: Evaluate narrative persuasion across 6 marketing story dimensions (0-10):
      1. Problem Presence
      2. Solution Presence
      3. Product Integration
      4. Transformation (Before -> After)
      5. Emotional Trigger
      6. CTA Strength
    """
    ad_id = ad["ad_id"]
    copy = (ad.get("ad_copy") or "").strip()
    cta = (ad.get("cta") or "").strip()
    brand = (ad.get("brand") or "").strip()
    media = (ad.get("media_path") or "").strip()
    combined = f"{copy} {vid_score.video_summary if vid_score else ''} {img_score.visual_summary if img_score else ''}".lower()

    # 1. Problem Presence (questions, friction words, risk/pain points)
    problem_cues = [
        "?", "tight break", "sprawl", "debt", "still ", "curious", "afraid", "worry",
        "risk", "noise", "repetitive", "without conversions", "bullspend", "need to know",
        "planning", "thinking about", "need a", "looking for", "challenge", "problem",
    ]
    prob_hits = sum(1 for cue in problem_cues if cue in combined)
    problem_presence = round(min(9.7, 5.2 + prob_hits * 1.35 + (0.8 if "?" in copy else 0.0)), 2)

    # 2. Solution Presence (how-to, clear action, tool/feature solving pain)
    sol_cues = [
        "choose", "check", "order", "save", "keep", "see how", "deliver", "track",
        "trace", "schedule", "verify", "compare", "govern", "automate", "build", "review",
        "switch", "unlock", "qualify", "pick up", "start",
    ]
    sol_hits = sum(1 for cue in sol_cues if cue in combined)
    solution_presence = round(min(9.8, 5.6 + sol_hits * 0.95), 2)

    # 3. Product Integration (is brand/product tied directly to the solution?)
    prod_vis_bonus = ((img_score.product_visibility if img_score else 7.0) - 5.0) * 0.35
    brand_mentioned = 1.4 if brand.lower().replace("’", "'") in combined.replace("’", "'") else 0.4
    demo_bonus = 0.8 if (vid_score and vid_score.product_demonstration >= 8.5) else 0.2
    product_integration = round(min(9.8, max(4.5, 6.2 + brand_mentioned + prod_vis_bonus + demo_bonus)), 2)

    # 4. Transformation (Before -> After journey)
    trans_cues = [
        "from ", "to ", "before", "instead", "now ", "once ", "keep ", "without ",
        "then ", "easier", "faster", "clearer", "safer", "remastered", "upgrade", "switch",
    ]
    trans_hits = sum(1 for cue in trans_cues if cue in combined)
    transformation = round(min(9.7, 4.8 + trans_hits * 1.15 + (0.7 if media.endswith(".mp4") else 0.0)), 2)

    # 5. Emotional Triggers
    detected_triggers: list[str] = []
    for trig, words in EMOTIONAL_TRIGGER_LEXICON.items():
        if any(w in combined for w in words):
            detected_triggers.append(trig)
    if not detected_triggers:
        detected_triggers = ["convenience"]
    emotional_score = round(min(9.6, 6.0 + len(detected_triggers) * 0.95), 2)

    # 6. CTA Strength
    cta_l = cta.lower()
    if not cta or cta_l == "none":
        cta_strength = 4.2
    elif cta_l in STRONG_CTAS:
        cta_strength = 9.1
    else:
        cta_strength = 7.6
    # Boost if copy reinforces the exact action
    if cta_l and cta_l != "none" and any(tok in copy.lower() for tok in cta_l.split()[:2]):
        cta_strength = min(9.8, cta_strength + 0.5)

    story_score = round(
        0.18 * problem_presence
        + 0.20 * solution_presence
        + 0.20 * product_integration
        + 0.16 * transformation
        + 0.14 * emotional_score
        + 0.12 * cta_strength,
        2,
    )

    # Archetype classification
    if problem_presence >= 7.8 and transformation >= 7.5:
        archetype = "Problem -> Product Solution -> Transformation"
    elif product_integration >= 8.4 and solution_presence >= 7.8:
        archetype = "Hero Product Demonstration & Action Prompt"
    elif "savings" in detected_triggers or "excitement" in detected_triggers:
        archetype = "Value & Urgency Offer Narrative"
    else:
        archetype = "Direct Benefit & Qualification Hook"

    # Strategist reasoning
    first_sentence = re.split(r"(?<=[.!?])\s+", copy)[0] if copy else "Visual-led creative"
    trig_text = ", ".join(detected_triggers[:3])
    persuasion = (
        f"Narrative archetype: {archetype}. Opening hook ('{first_sentence[:85]}') establishes "
        f"{'an explicit customer friction point' if problem_presence >= 7.0 else 'immediate category context'} "
        f"and resolves it through {brand or 'the product'}'s concrete value proposition, triggering {trig_text}. "
        f"{'The CTA (' + cta + ') aligns tightly with the qualifying outcome.' if cta and cta.lower() != 'none' else 'Lacks an explicit button CTA, relying on visual/copy framing.'}"
    )

    return StoryImpactScore(
        ad_id=ad_id,
        problem_presence=problem_presence,
        solution_presence=solution_presence,
        product_integration=product_integration,
        transformation_before_after=transformation,
        emotional_triggers=detected_triggers,
        emotional_trigger_score=emotional_score,
        cta_strength=round(cta_strength, 2),
        story_score=story_score,
        narrative_archetype=archetype,
        persuasion_explanation=persuasion,
    )
