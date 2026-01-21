"""Domain heuristics for real estate lead reasoning."""

from __future__ import annotations

from typing import Optional


LOCATION_BASELINES = {
    "downtown": 450_000,
    "marina": 600_000,
    "suburb": 250_000,
    "manhattan": 900_000,
    "brooklyn": 650_000,
    "austin": 350_000,
    "miami": 550_000,
    "london": 800_000,
    "paris": 750_000,
    "berlin": 500_000,
    "dubai": 500_000,
    "abu dhabi": 450_000,
}

PROPERTY_TYPE_MULTIPLIER = {
    "apartment": 1.0,
    "condo": 1.1,
    "villa": 1.6,
    "townhouse": 1.3,
    "studio": 0.8,
    "office": 1.4,
    "land": 1.2,
    "house": 1.2,
}

DEFAULT_BASELINE = 350_000


def normalize_location(raw: str) -> Optional[str]:
    if not raw:
        return None
    normalized = raw.strip().lower()
    for location in LOCATION_BASELINES:
        if location in normalized:
            return location
    return normalized if normalized else None


def normalize_property_type(raw: str) -> Optional[str]:
    if not raw:
        return None
    normalized = raw.strip().lower()
    for property_type in PROPERTY_TYPE_MULTIPLIER:
        if property_type in normalized:
            return property_type
    return normalized if normalized else None


def estimate_market_price(
    location: Optional[str], property_type: Optional[str]
) -> int:
    base = LOCATION_BASELINES.get(location or "", DEFAULT_BASELINE)
    multiplier = PROPERTY_TYPE_MULTIPLIER.get(property_type or "", 1.0)
    return int(round(base * multiplier))


def budget_range_from_base(base_price: int) -> tuple[int, int]:
    low = int(round(base_price * 0.85))
    high = int(round(base_price * 1.15))
    return low, high


def assess_budget_alignment(
    budget_min: Optional[int],
    budget_max: Optional[int],
    location: Optional[str],
    property_type: Optional[str],
) -> Optional[str]:
    if budget_min is None and budget_max is None:
        return None

    baseline = estimate_market_price(location, property_type)
    market_low, market_high = budget_range_from_base(baseline)

    if budget_max is not None and budget_max < market_low:
        return "budget-location mismatch"

    if budget_min is not None and budget_min > market_high * 1.5:
        return "budget-location mismatch"

    return None
