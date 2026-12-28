"""Luggage weight verification tool for carry-on, checked, and backpack limits."""

from __future__ import annotations

from typing import Any

from packready.models import LuggageWeightReport

LUGGAGE_LIMITS_KG: dict[str, float] = {
    "backpack": 7.0,
    "carry_on": 10.0,
    "checked": 23.0,
}


def check_luggage_weight(
    items: list[dict[str, Any]],
    luggage_type: str = "carry_on",
) -> dict[str, Any]:
    """Calculate total estimated packing weight and check against luggage limits.

    Args:
        items: List of item dicts, each containing 'name', 'quantity' (default 1),
            and 'unit_weight_grams' (default 200).
        luggage_type: One of 'backpack' (7 kg), 'carry_on' (10 kg), or 'checked' (23 kg).

    Returns:
        A LuggageWeightReport dictionary detailing total weight, limit compliance,
        heaviest items, and trimming guidance if over the limit.
    """
    bag = luggage_type.strip().lower()
    if bag not in LUGGAGE_LIMITS_KG:
        return {
            "status": "error",
            "error": f"Unsupported luggage_type '{luggage_type}'. Must be one of: backpack, carry_on, checked.",
        }
    if not items:
        return {"status": "error", "error": "items list must not be empty."}

    scored: list[dict[str, Any]] = []
    total_grams = 0
    for item in items:
        name = str(item.get("name", "Unnamed item"))
        qty = max(1, int(item.get("quantity", 1)))
        unit_g = max(1, int(item.get("unit_weight_grams", 200)))
        item_total_g = qty * unit_g
        total_grams += item_total_g
        scored.append(
            {
                "name": name,
                "quantity": qty,
                "total_weight_grams": item_total_g,
                "essential": bool(item.get("essential", True)),
            }
        )

    total_kg = round(total_grams / 1000.0, 2)
    limit_kg = LUGGAGE_LIMITS_KG[bag]
    is_over = total_kg > limit_kg
    overweight_by = round(max(0.0, total_kg - limit_kg), 2)

    heaviest = sorted(scored, key=lambda x: x["total_weight_grams"], reverse=True)[:5]
    if is_over:
        recommendation = (
            f"Over {bag} limit ({limit_kg} kg) by {overweight_by} kg. "
            "Trim non-essential items, wear bulkiest footwear in transit, or reduce duplicate clothing."
        )
    else:
        headroom = round(limit_kg - total_kg, 2)
        recommendation = (
            f"Within {bag} limit ({total_kg} kg / {limit_kg} kg) with {headroom} kg remaining."
        )

    report = LuggageWeightReport(
        luggage_type=bag,  # type: ignore[arg-type]
        total_weight_kg=total_kg,
        limit_kg=limit_kg,
        is_over_limit=is_over,
        overweight_by_kg=overweight_by,
        heaviest_items=heaviest,
        recommendation=recommendation,
    )
    return {"status": "ok", "report": report.model_dump()}
