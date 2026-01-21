"""Lead analysis agent for intent, budget, and urgency extraction."""

from __future__ import annotations

import re
from typing import Dict, Optional, Tuple

from rules.real_estate_heuristics import (
    budget_range_from_base,
    estimate_market_price,
    normalize_location,
    normalize_property_type,
)


INTENT_KEYWORDS = {
    "Investor": [
        "investment",
        "investor",
        "roi",
        "rental",
        "yield",
        "cap rate",
        "cashflow",
        "tenant",
    ],
    "Serious Buyer": [
        "ready",
        "cash buyer",
        "preapproved",
        "pre-approved",
        "mortgage",
        "move in",
        "closing",
        "viewing",
        "schedule",
        "buy now",
    ],
    "Research-phase Prospect": [
        "research",
        "browsing",
        "just looking",
        "exploring",
        "information",
        "info",
        "curious",
        "options",
    ],
    "Low-intent / time-waster": [
        "no rush",
        "maybe later",
        "not sure",
        "just asking",
        "maybe",
        "someday",
    ],
}

URGENCY_KEYWORDS = {
    "High": [
        "asap",
        "urgent",
        "immediately",
        "today",
        "tomorrow",
        "this week",
        "right away",
    ],
    "Medium": [
        "soon",
        "next month",
        "this month",
        "this quarter",
        "within weeks",
    ],
    "Low": [
        "next year",
        "no rush",
        "later",
        "sometime",
        "just browsing",
    ],
}

PROPERTY_TYPE_KEYWORDS = {
    "apartment": ["apartment", "apt", "flat"],
    "condo": ["condo", "condominium"],
    "villa": ["villa"],
    "townhouse": ["townhouse", "town home"],
    "studio": ["studio"],
    "office": ["office", "workspace"],
    "land": ["land", "plot"],
    "house": ["house", "home"],
}

BUDGET_PATTERN = re.compile(r"(?P<amount>\d+(?:\.\d+)?)(?P<suffix>[km])?")
RANGE_PATTERN = re.compile(
    r"(?P<min>\d+(?:\.\d+)?)\s*(?P<min_suffix>[km])?\s*(?:-|to)\s*"
    r"(?P<max>\d+(?:\.\d+)?)\s*(?P<max_suffix>[km])?"
)


def normalize_text(text: Optional[str]) -> str:
    if not text:
        return ""
    return " ".join(text.lower().strip().split())


def detect_property_type(text: str) -> Optional[str]:
    normalized = normalize_text(text)
    for property_type, keywords in PROPERTY_TYPE_KEYWORDS.items():
        if any(keyword in normalized for keyword in keywords):
            return property_type
    return None


def classify_intent(text: str) -> str:
    normalized = normalize_text(text)
    scores = {intent: 0 for intent in INTENT_KEYWORDS}
    for intent, keywords in INTENT_KEYWORDS.items():
        for keyword in keywords:
            if keyword in normalized:
                scores[intent] += 1

    if all(score == 0 for score in scores.values()):
        return "Research-phase Prospect"

    return max(scores, key=scores.get)


def detect_urgency(message: str, timeline: Optional[str] = None) -> str:
    combined = normalize_text(message)
    if timeline:
        combined = f"{combined} {normalize_text(timeline)}"

    for level in ("High", "Medium", "Low"):
        keywords = URGENCY_KEYWORDS[level]
        if any(keyword in combined for keyword in keywords):
            return level
    return "Medium"


def parse_amount(amount_text: str, suffix: Optional[str]) -> int:
    value = float(amount_text)
    if suffix == "k":
        value *= 1_000
    elif suffix == "m":
        value *= 1_000_000
    return int(round(value))


def has_budget_context(text: str) -> bool:
    return any(
        token in text
        for token in ("budget", "usd", "$", "aed", "price", "max", "min", "under", "up to")
    )


def parse_budget_range(text: str, require_context: bool = True) -> Tuple[Optional[int], Optional[int]]:
    if not text:
        return None, None
    normalized = normalize_text(text).replace(",", "")
    normalized = normalized.replace("million", "m").replace("mill", "m")
    if require_context and not has_budget_context(normalized):
        return None, None

    range_match = RANGE_PATTERN.search(normalized)
    if range_match:
        min_value = parse_amount(
            range_match.group("min"), range_match.group("min_suffix")
        )
        max_value = parse_amount(
            range_match.group("max"), range_match.group("max_suffix")
        )
        return min_value, max_value

    matches = list(BUDGET_PATTERN.finditer(normalized))
    if not matches:
        return None, None

    amount = parse_amount(matches[0].group("amount"), matches[0].group("suffix"))

    if any(token in normalized for token in ("under", "up to", "max", "below")):
        return None, amount
    if any(token in normalized for token in ("over", "min", "at least", "from")):
        return amount, None

    low = int(amount * 0.9)
    high = int(amount * 1.1)
    return low, high


def format_currency(amount: Optional[int]) -> Optional[str]:
    if amount is None:
        return None
    if amount >= 1_000_000:
        return f"{amount / 1_000_000:.1f}m"
    if amount >= 1_000:
        return f"{int(round(amount / 1_000))}k"
    return str(amount)


def format_budget_range(budget_min: Optional[int], budget_max: Optional[int]) -> str:
    if budget_min and budget_max:
        return f"{format_currency(budget_min)}-{format_currency(budget_max)} USD"
    if budget_max:
        return f"Up to {format_currency(budget_max)} USD"
    if budget_min:
        return f"From {format_currency(budget_min)} USD"
    return "Unknown"


def extract_budget_range(lead: Dict[str, object]) -> Tuple[Optional[int], Optional[int], str]:
    explicit_fields = ("stated_budget", "budget", "price_range")
    for field in explicit_fields:
        value = lead.get(field)
        if value:
            budget_min, budget_max = parse_budget_range(str(value), require_context=False)
            if budget_min or budget_max:
                return budget_min, budget_max, "stated"

    message = str(lead.get("message", ""))
    budget_min, budget_max = parse_budget_range(message, require_context=True)
    if budget_min or budget_max:
        return budget_min, budget_max, "extracted"

    return None, None, "unknown"


def analyze_lead(lead: Dict[str, object]) -> Dict[str, object]:
    message = str(lead.get("message", ""))
    location = lead.get("location") or lead.get("area")
    property_type = lead.get("property_type")

    if not property_type:
        property_type = detect_property_type(message)

    if not location and message:
        location = message

    normalized_location = normalize_location(str(location) if location else "")
    normalized_property_type = normalize_property_type(
        str(property_type) if property_type else ""
    )

    budget_min, budget_max, budget_source = extract_budget_range(lead)

    if budget_min is None and budget_max is None:
        baseline = estimate_market_price(normalized_location, normalized_property_type)
        budget_min, budget_max = budget_range_from_base(baseline)
        budget_source = "estimated"

    urgency = detect_urgency(message, str(lead.get("timeline", "")) or None)
    buyer_type = classify_intent(message)

    return {
        "normalized_location": normalized_location,
        "normalized_property_type": normalized_property_type,
        "budget_min": budget_min,
        "budget_max": budget_max,
        "budget_source": budget_source,
        "estimated_budget_range": format_budget_range(budget_min, budget_max),
        "urgency": urgency,
        "buyer_type": buyer_type,
    }
