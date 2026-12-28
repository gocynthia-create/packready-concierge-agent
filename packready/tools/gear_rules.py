"""Destination-specific packing rules for forest, sea, and city trips."""

from __future__ import annotations

from typing import Any

_BASE_DOCUMENTS_AND_TECH = [
    {"name": "Government ID / Passport", "category": "documents", "quantity": 1, "unit_weight_grams": 50, "essential": True, "reason": "Required for check-in and travel"},
    {"name": "Booking Confirmations (offline copy)", "category": "documents", "quantity": 1, "unit_weight_grams": 10, "essential": True, "reason": "Backup when cell service is unavailable"},
    {"name": "Phone + Charging Cable", "category": "tech", "quantity": 1, "unit_weight_grams": 240, "essential": True, "reason": "Navigation, communication, and emergency access"},
    {"name": "Travel Toiletries Kit (toothbrush, soap, meds)", "category": "toiletries", "quantity": 1, "unit_weight_grams": 350, "essential": True, "reason": "Daily personal care"},
]

_DESTINATION_GEAR: dict[str, list[dict[str, Any]]] = {
    "forest": [
        {"name": "Waterproof Hiking Boots", "category": "clothing", "quantity": 1, "unit_weight_grams": 1100, "essential": True, "reason": "Ankle support and grip on forest trails"},
        {"name": "Headlamp with Spare Batteries", "category": "safety", "quantity": 1, "unit_weight_grams": 140, "essential": True, "reason": "Hands-free lighting after dark"},
        {"name": "Insect & Tick Repellent", "category": "safety", "quantity": 1, "unit_weight_grams": 150, "essential": True, "reason": "Protection against forest insects and ticks"},
        {"name": "Compact First-Aid Kit", "category": "safety", "quantity": 1, "unit_weight_grams": 260, "essential": True, "reason": "Blister care and minor trail injuries"},
        {"name": "Reusable Water Bottle (1L)", "category": "gear", "quantity": 1, "unit_weight_grams": 220, "essential": True, "reason": "Trail hydration"},
        {"name": "Daypack (20L)", "category": "gear", "quantity": 1, "unit_weight_grams": 650, "essential": True, "reason": "Carry layers, water, and safety gear"},
        {"name": "Offline Trail Map Downloaded", "category": "documents", "quantity": 1, "unit_weight_grams": 1, "essential": True, "reason": "Forest areas often lack cellular reception"},
    ],
    "sea": [
        {"name": "Swimwear", "category": "clothing", "quantity": 2, "unit_weight_grams": 180, "essential": True, "reason": "Rotate while one dries"},
        {"name": "Reef-Safe Sunscreen (SPF 50+)", "category": "toiletries", "quantity": 1, "unit_weight_grams": 200, "essential": True, "reason": "High coastal UV protection without harming reefs"},
        {"name": "Waterproof Dry Bag (10L)", "category": "gear", "quantity": 1, "unit_weight_grams": 280, "essential": True, "reason": "Protects phone, wallet, and clothes from spray"},
        {"name": "Quick-Dry Microfiber Towel", "category": "gear", "quantity": 1, "unit_weight_grams": 320, "essential": True, "reason": "Compact beach and boat towel"},
        {"name": "Polarized Sunglasses & Sun Hat", "category": "clothing", "quantity": 1, "unit_weight_grams": 180, "essential": True, "reason": "Glare and sunstroke protection"},
        {"name": "Water Sandals / Flip-Flops", "category": "clothing", "quantity": 1, "unit_weight_grams": 380, "essential": True, "reason": "Beach, deck, and rocky shore footwear"},
    ],
    "city": [
        {"name": "Comfortable Walking Shoes", "category": "clothing", "quantity": 1, "unit_weight_grams": 750, "essential": True, "reason": "High daily step counts on pavement"},
        {"name": "Portable Power Bank (10,000mAh)", "category": "tech", "quantity": 1, "unit_weight_grams": 220, "essential": True, "reason": "All-day maps, transit apps, and photos"},
        {"name": "Universal Power Adapter", "category": "tech", "quantity": 1, "unit_weight_grams": 160, "essential": True, "reason": "Compatibility with hotel and cafe outlets"},
        {"name": "Anti-Theft Crossbody / Daypack", "category": "gear", "quantity": 1, "unit_weight_grams": 450, "essential": True, "reason": "Secure carry on public transit"},
        {"name": "Smart-Casual Outfit", "category": "clothing", "quantity": 1, "unit_weight_grams": 520, "essential": False, "reason": "Restaurants, museums, or evening plans"},
    ],
}

_ACTIVITY_EXTRAS: dict[str, dict[str, Any]] = {
    "hiking": {"name": "Trekking Poles (collapsible)", "category": "gear", "quantity": 1, "unit_weight_grams": 520, "essential": False, "reason": "Knee support on steep trails"},
    "camping": {"name": "Sleeping Bag Liner & Camp Mug", "category": "gear", "quantity": 1, "unit_weight_grams": 480, "essential": True, "reason": "Overnight warmth and camp meals"},
    "snorkeling": {"name": "Snorkel Mask & Rash Guard", "category": "gear", "quantity": 1, "unit_weight_grams": 620, "essential": True, "reason": "Clear underwater vision and UV protection"},
    "kayaking": {"name": "Waterproof Phone Pouch", "category": "gear", "quantity": 1, "unit_weight_grams": 60, "essential": True, "reason": "Keep phone dry on the water"},
    "business": {"name": "Laptop + Charger", "category": "tech", "quantity": 1, "unit_weight_grams": 1650, "essential": True, "reason": "Work sessions and presentations"},
    "running": {"name": "Running Shoes & Moisture-Wicking Kit", "category": "clothing", "quantity": 1, "unit_weight_grams": 680, "essential": False, "reason": "Dedicated workout gear"},
}


def get_destination_essentials(
    destination_type: str,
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
        Dictionary with recommended items and pre-departure checklist reminders.
    """
    dest = destination_type.strip().lower()
    if dest not in _DESTINATION_GEAR:
        return {
            "status": "error",
            "error": f"Unsupported destination_type '{destination_type}'. Must be one of: forest, sea, city.",
        }
    if days < 1 or days > 30:
        return {"status": "error", "error": "days must be between 1 and 30."}

    clothing_days = min(days, 7)  # Cap at 7 days assuming laundry for longer trips
    scaled_clothing = [
        {"name": "Breathable Tops / Shirts", "category": "clothing", "quantity": clothing_days + 1, "unit_weight_grams": 180, "essential": True, "reason": f"Scaled for {days}-day trip"},
        {"name": "Underwear & Socks (pairs)", "category": "clothing", "quantity": clothing_days + 1, "unit_weight_grams": 70, "essential": True, "reason": f"Scaled for {days}-day trip"},
        {"name": "Bottoms (pants/shorts)", "category": "clothing", "quantity": max(2, (clothing_days + 1) // 2), "unit_weight_grams": 420, "essential": True, "reason": "Versatile rotation"},
    ]

    items: list[dict[str, Any]] = [
        *_BASE_DOCUMENTS_AND_TECH,
        *scaled_clothing,
        *_DESTINATION_GEAR[dest],
    ]

    if rain_probability_pct >= 40:
        rain_item = (
            {"name": "Compact Travel Umbrella", "category": "gear", "quantity": 1, "unit_weight_grams": 280, "essential": True, "reason": f"Rain probability is {rain_probability_pct}%"}
            if dest == "city"
            else {"name": "Waterproof Rain Jacket", "category": "clothing", "quantity": 1, "unit_weight_grams": 380, "essential": True, "reason": f"Rain probability is {rain_probability_pct}%"}
        )
        items.append(rain_item)

    if temp_min_c <= 10:
        items.append(
            {"name": "Insulated Layer / Fleece Jacket", "category": "clothing", "quantity": 1, "unit_weight_grams": 460, "essential": True, "reason": f"Lows near {temp_min_c}C"}
        )
    if temp_min_c <= 2:
        items.append(
            {"name": "Warm Hat & Gloves", "category": "clothing", "quantity": 1, "unit_weight_grams": 180, "essential": True, "reason": f"Near-freezing lows ({temp_min_c}C)"}
        )

    matched_activities: list[str] = []
    for raw_act in activities or []:
        act = raw_act.strip().lower()
        if act in _ACTIVITY_EXTRAS:
            items.append(_ACTIVITY_EXTRAS[act])
            matched_activities.append(act)

    reminders = {
        "forest": ["Download offline maps", "Share trail itinerary with a friend", "Charge headlamp"],
        "sea": ["Check tide and marine weather", "Test dry bag seal", "Confirm reef-safe sunscreen"],
        "city": ["Download local transit app", "Notify bank of travel", "Check hotel check-in window"],
    }[dest]

    return {
        "status": "ok",
        "destination_type": dest,
        "days": days,
        "matched_activities": matched_activities,
        "recommended_items": items,
        "pre_departure_reminders": reminders,
    }
