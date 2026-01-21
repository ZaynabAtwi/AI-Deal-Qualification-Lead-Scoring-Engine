"""Deal scoring agent that combines rules and heuristics."""

from __future__ import annotations

from typing import Dict, List

from rules.real_estate_heuristics import assess_budget_alignment
from rules.scoring_rules import (
    BASE_SCORE,
    BUDGET_MISMATCH_PENALTY,
    LOW_INTENT_PENALTY,
    MISSING_DETAILS_PENALTY,
    clamp_score,
    recommend_action,
    score_completeness,
    score_intent,
    score_to_probability,
    score_urgency,
)


def score_lead(lead: Dict[str, object], analysis: Dict[str, object]) -> Dict[str, object]:
    score = BASE_SCORE
    risk_flags: List[str] = []

    has_location = bool(analysis.get("normalized_location"))
    has_property_type = bool(analysis.get("normalized_property_type"))
    has_budget = bool(analysis.get("budget_min") or analysis.get("budget_max"))
    has_message = bool(lead.get("message"))
    has_timeline = bool(lead.get("timeline"))

    score += score_completeness(
        has_location=has_location,
        has_property_type=has_property_type,
        has_budget=has_budget,
        has_message=has_message,
        has_timeline=has_timeline,
    )

    buyer_type = analysis.get("buyer_type")
    urgency = analysis.get("urgency")

    score += score_intent(buyer_type)
    score += score_urgency(urgency)

    if buyer_type == "Low-intent / time-waster":
        score += LOW_INTENT_PENALTY
        risk_flags.append("low intent signals")

    if not has_location or not has_property_type:
        score += MISSING_DETAILS_PENALTY
        risk_flags.append("incomplete requirements")

    mismatch_flag = assess_budget_alignment(
        analysis.get("budget_min"),
        analysis.get("budget_max"),
        analysis.get("normalized_location"),
        analysis.get("normalized_property_type"),
    )

    if mismatch_flag:
        score += BUDGET_MISMATCH_PENALTY
        risk_flags.append(mismatch_flag)

    score = clamp_score(score)
    decision = {
        "lead_score": score,
        "buyer_type": buyer_type,
        "estimated_budget_range": analysis.get("estimated_budget_range"),
        "urgency": urgency,
        "deal_probability": score_to_probability(score),
        "recommended_action": recommend_action(score, urgency, risk_flags),
        "risk_flags": risk_flags,
    }

    if lead.get("lead_id") is not None:
        decision["lead_id"] = lead.get("lead_id")

    return decision
