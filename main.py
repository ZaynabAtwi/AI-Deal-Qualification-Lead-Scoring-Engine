"""Entry point for running the lead intelligence agent locally."""

from __future__ import annotations

import argparse
import json
import os
from typing import List, Dict

from agents.lead_analysis_agent import analyze_lead
from agents.deal_scoring_agent import score_lead


def load_leads(path: str) -> List[Dict[str, object]]:
    with open(path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)

    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        if "leads" in payload and isinstance(payload["leads"], list):
            return payload["leads"]
        return [payload]
    raise ValueError("Input JSON must be a list or an object.")


def process_leads(leads: List[Dict[str, object]]) -> List[Dict[str, object]]:
    outputs = []
    for lead in leads:
        analysis = analyze_lead(lead)
        decision = score_lead(lead, analysis)
        outputs.append(decision)
    return outputs


def main() -> None:
    default_input = os.path.join(os.path.dirname(__file__), "examples", "sample_leads.json")
    parser = argparse.ArgumentParser(description="Run lead scoring on JSON input.")
    parser.add_argument(
        "--input",
        default=default_input,
        help="Path to a JSON file containing lead records.",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON output.",
    )
    args = parser.parse_args()

    leads = load_leads(args.input)
    output = process_leads(leads)
    if args.pretty:
        print(json.dumps(output, indent=2))
    else:
        print(json.dumps(output))


if __name__ == "__main__":
    main()
