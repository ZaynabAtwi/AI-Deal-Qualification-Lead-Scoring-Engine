"""Deterministic scoring rules for lead qualification."""

from __future__ import annotations

from typing import Iterable, Optional


BASE_SCORE = 20

INTENT_SCORE = {
    "Serious Buyer": 30,
    "Investor": 25,
    "Research-phase Prospect": 10,
    "Low-intent / time-waster": -10,
}

URGENCY_SCORE = {
    "High": 15,
    "Medium": 7,
    "Low": 0,
}

COMPLETENESS_SCORE = {
    "has_location": 10,
    "has_property_type": 8,
    "has_budget": 12,
    "has_message": 5,
    "has_timeline": 5,
}

LOW_INTENT_PENALTY = -8
BUDGET_MISMATCH_PENALTY = -15
MISSING_DETAILS_PENALTY = -5


def score_intent(intent: Optional[str]) -> int:
    return INTENT_SCORE.get(intent or "", 0)


def score_urgency(urgency: Optional[str]) -> int:
    return URGENCY_SCORE.get(urgency or "", 0)


def score_completeness(
    has_location: bool,
    has_property_type: bool,
    has_budget: bool,
    has_message: bool,
    has_timeline: bool,
) -> int:
    score = 0
    if has_location:
        score += COMPLETENESS_SCORE["has_location"]
    if has_property_type:
        score += COMPLETENESS_SCORE["has_property_type"]
    if has_budget:
        score += COMPLETENESS_SCORE["has_budget"]
    if has_message:
        score += COMPLETENESS_SCORE["has_message"]
    if has_timeline:
        score += COMPLETENESS_SCORE["has_timeline"]
    return score


def clamp_score(score: int) -> int:
    return max(0, min(100, score))


def score_to_probability(score: int) -> float:
    bounded = clamp_score(score)
    probability = bounded / 100.0
    if probability < 0.05:
        probability = 0.05
    if probability > 0.95:
        probability = 0.95
    return round(probability, 2)


def recommend_action(score: int, urgency: Optional[str], risk_flags: Iterable[str]) -> str:
    risk_flags = set(risk_flags)
    if score >= 80 and urgency == "High":
        return "Immediate agent callback"
    if score >= 70:
        return "Schedule viewing"
    if score >= 50 and "budget-location mismatch" not in risk_flags:
        return "Nurture sequence"
    return "Defer or discard"
