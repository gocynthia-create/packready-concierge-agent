"""Luggage weight verification tool using strict Pydantic PackingItem input validation."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from packready.models import (
    LuggageType,
    LuggageWeightInput,
    LuggageWeightReport,
    PackingItem,
)

LUGGAGE_LIMITS_KG: dict[LuggageType, float] = {
    "backpack": 7.0,
    "carry_on": 10.0,
    "checked": 23.0,
}


def check_luggage_weight(
    items: list[PackingItem],
    luggage_type: LuggageType = "carry_on",
) -> dict[str, Any]:
    """Calculate total estimated packing weight and check against luggage limits.

    Args:
        items: Strict list of PackingItem objects (validated by Pydantic).
        luggage_type: One of 'backpack' (7 kg), 'carry_on' (10 kg), or 'checked' (23 kg).

    Returns:
        A LuggageWeightReport dictionary detailing total weight, limit compliance,
        heaviest items, and trimming guidance if over the limit.
    """
    try:
        validated = LuggageWeightInput(
            items=items,
            luggage_type=str(luggage_type).strip().lower(),  # type: ignore[arg-type]
        )
    except ValidationError as exc:
        return {"status": "error", "error": f"Invalid luggage weight input: {exc.errors()}"}

    scored: list[dict[str, object]] = []
    total_grams = 0
    for item in validated.items:
        item_total_g = item.total_weight_grams
        total_grams += item_total_g
        scored.append(
            {
                "name": item.name,
                "quantity": item.quantity,
                "total_weight_grams": item_total_g,
                "essential": item.essential,
            }
        )

    total_kg = round(total_grams / 1000.0, 2)
    limit_kg = LUGGAGE_LIMITS_KG[validated.luggage_type]
    is_over = total_kg > limit_kg
    overweight_by = round(max(0.0, total_kg - limit_kg), 2)

    heaviest = sorted(scored, key=lambda x: int(x["total_weight_grams"]), reverse=True)[:5]  # type: ignore[arg-type]
    if is_over:
        recommendation = (
            f"Over {validated.luggage_type} limit ({limit_kg} kg) by {overweight_by} kg. "
            "Trim non-essential items, wear bulkiest footwear in transit, or reduce duplicate clothing."
        )
    else:
        headroom = round(limit_kg - total_kg, 2)
        recommendation = (
            f"Within {validated.luggage_type} limit ({total_kg} kg / {limit_kg} kg) "
            f"with {headroom} kg remaining."
        )

    report = LuggageWeightReport(
        luggage_type=validated.luggage_type,
        total_weight_kg=total_kg,
        limit_kg=limit_kg,
        is_over_limit=is_over,
        overweight_by_kg=overweight_by,
        heaviest_items=heaviest,
        recommendation=recommendation,
    )
    return {"status": "ok", "report": report.model_dump()}
