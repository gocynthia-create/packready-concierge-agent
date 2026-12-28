"""Destination-specific packing rules validated with strict Pydantic schemas."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from packready.models import DestinationEssentialsInput, DestinationType, PackingItem

_BASE_DOCUMENTS_AND_TECH: list[PackingItem] = [
    PackingItem(name="Government ID / Passport", category="documents", quantity=1, unit_weight_grams=50, essential=True, reason="Required for check-in and travel"),
    PackingItem(name="Booking Confirmations (offline copy)", category="documents", quantity=1, unit_weight_grams=10, essential=True, reason="Backup when cell service is unavailable"),
    PackingItem(name="Phone + Charging Cable", category="tech", quantity=1, unit_weight_grams=240, essential=True, reason="Navigation, communication, and emergency access"),
    PackingItem(name="Travel Toiletries Kit (toothbrush, soap, meds)", category="toiletries", quantity=1, unit_weight_grams=350, essential=True, reason="Daily personal care"),
]

_DESTINATION_GEAR: dict[DestinationType, list[PackingItem]] = {
    "forest": [
        PackingItem(name="Waterproof Hiking Boots", category="clothing", quantity=1, unit_weight_grams=1100, essential=True, reason="Ankle support and grip on forest trails"),
        PackingItem(name="Headlamp with Spare Batteries", category="safety", quantity=1, unit_weight_grams=140, essential=True, reason="Hands-free lighting after dark"),
        PackingItem(name="Insect & Tick Repellent", category="safety", quantity=1, unit_weight_grams=150, essential=True, reason="Protection against forest insects and ticks"),
        PackingItem(name="Compact First-Aid Kit", category="safety", quantity=1, unit_weight_grams=260, essential=True, reason="Blister care and minor trail injuries"),
        PackingItem(name="Reusable Water Bottle (1L)", category="gear", quantity=1, unit_weight_grams=220, essential=True, reason="Trail hydration"),
        PackingItem(name="Daypack (20L)", category="gear", quantity=1, unit_weight_grams=650, essential=True, reason="Carry layers, water, and safety gear"),
        PackingItem(name="Offline Trail Map Downloaded", category="documents", quantity=1, unit_weight_grams=1, essential=True, reason="Forest areas often lack cellular reception"),
    ],
    "sea": [
        PackingItem(name="Swimwear", category="clothing", quantity=2, unit_weight_grams=180, essential=True, reason="Rotate while one dries"),
        PackingItem(name="Reef-Safe Sunscreen (SPF 50+)", category="toiletries", quantity=1, unit_weight_grams=200, essential=True, reason="High coastal UV protection without harming reefs"),
        PackingItem(name="Waterproof Dry Bag (10L)", category="gear", quantity=1, unit_weight_grams=280, essential=True, reason="Protects phone, wallet, and clothes from spray"),
        PackingItem(name="Quick-Dry Microfiber Towel", category="gear", quantity=1, unit_weight_grams=320, essential=True, reason="Compact beach and boat towel"),
        PackingItem(name="Polarized Sunglasses & Sun Hat", category="clothing", quantity=1, unit_weight_grams=180, essential=True, reason="Glare and sunstroke protection"),
        PackingItem(name="Water Sandals / Flip-Flops", category="clothing", quantity=1, unit_weight_grams=380, essential=True, reason="Beach, deck, and rocky shore footwear"),
    ],
    "city": [
        PackingItem(name="Comfortable Walking Shoes", category="clothing", quantity=1, unit_weight_grams=750, essential=True, reason="High daily step counts on pavement"),
        PackingItem(name="Portable Power Bank (10,000mAh)", category="tech", quantity=1, unit_weight_grams=220, essential=True, reason="All-day maps, transit apps, and photos"),
        PackingItem(name="Universal Power Adapter", category="tech", quantity=1, unit_weight_grams=160, essential=True, reason="Compatibility with hotel and cafe outlets"),
        PackingItem(name="Anti-Theft Crossbody / Daypack", category="gear", quantity=1, unit_weight_grams=450, essential=True, reason="Secure carry on public transit"),
        PackingItem(name="Smart-Casual Outfit", category="clothing", quantity=1, unit_weight_grams=520, essential=False, reason="Restaurants, museums, or evening plans"),
    ],
}

_ACTIVITY_EXTRAS: dict[str, PackingItem] = {
    "hiking": PackingItem(name="Trekking Poles (collapsible)", category="gear", quantity=1, unit_weight_grams=520, essential=False, reason="Knee support on steep trails"),
    "camping": PackingItem(name="Sleeping Bag Liner & Camp Mug", category="gear", quantity=1, unit_weight_grams=480, essential=True, reason="Overnight warmth and camp meals"),
    "snorkeling": PackingItem(name="Snorkel Mask & Rash Guard", category="gear", quantity=1, unit_weight_grams=620, essential=True, reason="Clear underwater vision and UV protection"),
    "kayaking": PackingItem(name="Waterproof Phone Pouch", category="gear", quantity=1, unit_weight_grams=60, essential=True, reason="Keep phone dry on the water"),
    "business": PackingItem(name="Laptop + Charger", category="tech", quantity=1, unit_weight_grams=1650, essential=True, reason="Work sessions and presentations"),
    "running": PackingItem(name="Running Shoes & Moisture-Wicking Kit", category="clothing", quantity=1, unit_weight_grams=680, essential=False, reason="Dedicated workout gear"),
}


def get_destination_essentials(
    destination_type: DestinationType,
    days: int,
    activities: list[str] | None = None,
    rain_probability_pct: int = 20,
    temp_min_c: int = 15,
) -> dict[str, Any]:
    """Return baseline destination essentials, weather-driven gear, and scaled clothing counts.

    Args:
        destination_type: One of 'forest', 'sea', or 'city'.
        days: Length of the booked trip in days (1 to 30).
        activities: Optional list of planned activities (e.g., ['hiking', 'snorkeling', 'business']).
        rain_probability_pct: Forecasted rain probability percentage (0 to 100).
        temp_min_c: Forecasted minimum temperature in Celsius.

    Returns:
        Dictionary with validated PackingItem recommendations and pre-departure reminders.
    """
    try:
        req = DestinationEssentialsInput(
            destination_type=str(destination_type).strip().lower(),  # type: ignore[arg-type]
            days=days,
            activities=activities or [],
            rain_probability_pct=rain_probability_pct,
            temp_min_c=temp_min_c,
        )
    except ValidationError as exc:
        return {"status": "error", "error": f"Invalid destination essentials input: {exc.errors()}"}

    clothing_days = min(req.days, 7)
    scaled_clothing = [
        PackingItem(name="Breathable Tops / Shirts", category="clothing", quantity=clothing_days + 1, unit_weight_grams=180, essential=True, reason=f"Scaled for {req.days}-day trip"),
        PackingItem(name="Underwear & Socks (pairs)", category="clothing", quantity=clothing_days + 1, unit_weight_grams=70, essential=True, reason=f"Scaled for {req.days}-day trip"),
        PackingItem(name="Bottoms (pants/shorts)", category="clothing", quantity=max(2, (clothing_days + 1) // 2), unit_weight_grams=420, essential=True, reason="Versatile rotation"),
    ]

    items: list[PackingItem] = [
        *_BASE_DOCUMENTS_AND_TECH,
        *scaled_clothing,
        *_DESTINATION_GEAR[req.destination_type],
    ]

    if req.rain_probability_pct >= 40:
        rain_item = (
            PackingItem(name="Compact Travel Umbrella", category="gear", quantity=1, unit_weight_grams=280, essential=True, reason=f"Rain probability is {req.rain_probability_pct}%")
            if req.destination_type == "city"
            else PackingItem(name="Waterproof Rain Jacket", category="clothing", quantity=1, unit_weight_grams=380, essential=True, reason=f"Rain probability is {req.rain_probability_pct}%")
        )
        items.append(rain_item)

    if req.temp_min_c <= 10:
        items.append(
            PackingItem(name="Insulated Layer / Fleece Jacket", category="clothing", quantity=1, unit_weight_grams=460, essential=True, reason=f"Lows near {req.temp_min_c}C")
        )
    if req.temp_min_c <= 2:
        items.append(
            PackingItem(name="Warm Hat & Gloves", category="clothing", quantity=1, unit_weight_grams=180, essential=True, reason=f"Near-freezing lows ({req.temp_min_c}C)")
        )

    matched_activities: list[str] = []
    for raw_act in req.activities:
        act = raw_act.strip().lower()
        if act in _ACTIVITY_EXTRAS:
            items.append(_ACTIVITY_EXTRAS[act])
            matched_activities.append(act)

    reminders = {
        "forest": ["Download offline maps", "Share trail itinerary with a friend", "Charge headlamp"],
        "sea": ["Check tide and marine weather", "Test dry bag seal", "Confirm reef-safe sunscreen"],
        "city": ["Download local transit app", "Notify bank of travel", "Check hotel check-in window"],
    }[req.destination_type]

    return {
        "status": "ok",
        "destination_type": req.destination_type,
        "days": req.days,
        "matched_activities": matched_activities,
        "recommended_items": [item.model_dump() for item in items],
        "pre_departure_reminders": reminders,
    }
