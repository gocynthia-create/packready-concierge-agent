"""Synthetic evaluation suite for PackReady across forest, sea, and city scenarios.

Runs deterministically without requiring live LLM API keys so it can execute in CI.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

from packready.models import DestinationType, LuggageType, PackingItem, SeasonType
from packready.tools.gear_rules import get_destination_essentials
from packready.tools.luggage import check_luggage_weight
from packready.tools.weather import get_weather_summary


@dataclass
class EvalScenario:
    name: str
    destination_type: DestinationType
    season: SeasonType
    days: int
    luggage_type: LuggageType
    activities: list[str]
    required_keywords: list[str]


SCENARIOS = [
    EvalScenario(
        name="Forest rainy autumn weekend (carry-on)",
        destination_type="forest",
        season="autumn",
        days=3,
        luggage_type="carry_on",
        activities=["hiking"],
        required_keywords=["Headlamp", "Tick Repellent", "Rain Jacket", "First-Aid"],
    ),
    EvalScenario(
        name="Sea summer 5-day snorkeling trip (checked)",
        destination_type="sea",
        season="summer",
        days=5,
        luggage_type="checked",
        activities=["snorkeling"],
        required_keywords=["Reef-Safe Sunscreen", "Swimwear", "Dry Bag", "Snorkel"],
    ),
    EvalScenario(
        name="City spring 4-day business trip (carry-on)",
        destination_type="city",
        season="spring",
        days=4,
        luggage_type="carry_on",
        activities=["business"],
        required_keywords=["Walking Shoes", "Power Bank", "Universal Power Adapter", "Umbrella", "Laptop"],
    ),
]


def run_evals() -> int:
    passed = 0
    print(f"Running {len(SCENARIOS)} PackReady synthetic evaluation scenarios...\n")
    for scenario in SCENARIOS:
        weather = get_weather_summary(scenario.destination_type, season=scenario.season)
        forecast = weather["forecast"]
        essentials = get_destination_essentials(
            destination_type=scenario.destination_type,
            days=scenario.days,
            activities=scenario.activities,
            rain_probability_pct=forecast["rain_probability_pct"],
            temp_min_c=forecast["temp_min_c"],
        )
        items = [PackingItem.model_validate(raw) for raw in essentials["recommended_items"]]
        weight = check_luggage_weight(items, luggage_type=scenario.luggage_type)["report"]

        item_blob = " | ".join(i.name for i in items)
        missing = [kw for kw in scenario.required_keywords if kw.lower() not in item_blob.lower()]
        ok = (not missing) and (not weight["is_over_limit"])

        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        print(
            f"[{status}] {scenario.name} | "
            f"weight={weight['total_weight_kg']}kg/{weight['limit_kg']}kg | "
            f"missing={missing}"
        )

    print(f"\nEvaluation summary: {passed}/{len(SCENARIOS)} passed.")
    return 0 if passed == len(SCENARIOS) else 1


if __name__ == "__main__":
    sys.exit(run_evals())
