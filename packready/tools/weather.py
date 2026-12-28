"""Synthetic weather forecast tool for forest, sea, and city destinations."""

from __future__ import annotations

from typing import Any

from packready.models import WeatherSummary

_SYNTHETIC_CLIMATE: dict[tuple[str, str], dict[str, Any]] = {
    ("forest", "spring"): {
        "temp_min_c": 6,
        "temp_max_c": 16,
        "rain_probability_pct": 65,
        "uv_index": 4,
        "wind_level": "breezy",
        "advisory": "Muddy trails and frequent spring showers; pack waterproof shell and layers.",
    },
    ("forest", "summer"): {
        "temp_min_c": 12,
        "temp_max_c": 26,
        "rain_probability_pct": 35,
        "uv_index": 7,
        "wind_level": "calm",
        "advisory": "Cool nights under canopy and active insects; pack repellent and a light fleece.",
    },
    ("forest", "autumn"): {
        "temp_min_c": 3,
        "temp_max_c": 14,
        "rain_probability_pct": 60,
        "uv_index": 3,
        "wind_level": "breezy",
        "advisory": "Early sunset and chilly wet conditions; pack headlamp, rain shell, and thermal base layer.",
    },
    ("forest", "winter"): {
        "temp_min_c": -6,
        "temp_max_c": 4,
        "rain_probability_pct": 55,
        "uv_index": 2,
        "wind_level": "windy",
        "advisory": "Freezing temperatures and possible snow; pack insulated jacket, gloves, beanie, and wool socks.",
    },
    ("sea", "spring"): {
        "temp_min_c": 16,
        "temp_max_c": 23,
        "rain_probability_pct": 25,
        "uv_index": 7,
        "wind_level": "breezy",
        "advisory": "Breezy coast with strong midday UV; pack windbreaker and reef-safe sunscreen.",
    },
    ("sea", "summer"): {
        "temp_min_c": 22,
        "temp_max_c": 31,
        "rain_probability_pct": 15,
        "uv_index": 10,
        "wind_level": "breezy",
        "advisory": "High UV and warm ocean water; pack reef-safe SPF 50+, sun hat, dry bag, and hydration bottle.",
    },
    ("sea", "autumn"): {
        "temp_min_c": 17,
        "temp_max_c": 25,
        "rain_probability_pct": 35,
        "uv_index": 6,
        "wind_level": "windy",
        "advisory": "Occasional coastal squalls; pack light rain layer alongside swimwear.",
    },
    ("sea", "winter"): {
        "temp_min_c": 12,
        "temp_max_c": 19,
        "rain_probability_pct": 45,
        "uv_index": 4,
        "wind_level": "windy",
        "advisory": "Cool ocean breeze; pack windproof jacket and warm layers for coastal walks.",
    },
    ("city", "spring"): {
        "temp_min_c": 10,
        "temp_max_c": 19,
        "rain_probability_pct": 45,
        "uv_index": 5,
        "wind_level": "breezy",
        "advisory": "Unpredictable light showers; pack compact travel umbrella and comfortable walking shoes.",
    },
    ("city", "summer"): {
        "temp_min_c": 19,
        "temp_max_c": 30,
        "rain_probability_pct": 20,
        "uv_index": 8,
        "wind_level": "calm",
        "advisory": "Warm urban heat; pack breathable clothing, sunglasses, and refillable water bottle.",
    },
    ("city", "autumn"): {
        "temp_min_c": 8,
        "temp_max_c": 17,
        "rain_probability_pct": 50,
        "uv_index": 4,
        "wind_level": "breezy",
        "advisory": "Crisp evenings and possible drizzle; pack light trench/shell and layered outfits.",
    },
    ("city", "winter"): {
        "temp_min_c": -2,
        "temp_max_c": 7,
        "rain_probability_pct": 50,
        "uv_index": 2,
        "wind_level": "windy",
        "advisory": "Cold urban wind corridors; pack warm coat, scarf, gloves, and water-resistant walking boots.",
    },
}


def get_weather_summary(
    destination_type: str,
    location: str = "Synthetic Destination",
    season: str = "summer",
) -> dict[str, Any]:
    """Return a structured synthetic weather forecast for a booked trip.

    Args:
        destination_type: One of 'forest', 'sea', or 'city'.
        location: Human-readable trip destination name (synthetic or general region).
        season: One of 'spring', 'summer', 'autumn', or 'winter'.

    Returns:
        A dictionary containing temperature range, rain probability, UV index, wind level,
        and a packing advisory, or an error object if inputs are invalid.
    """
    dest = destination_type.strip().lower()
    seas = season.strip().lower()
    if dest not in {"forest", "sea", "city"}:
        return {
            "status": "error",
            "error": f"Unsupported destination_type '{destination_type}'. Must be one of: forest, sea, city.",
        }
    if seas not in {"spring", "summer", "autumn", "winter"}:
        return {
            "status": "error",
            "error": f"Unsupported season '{season}'. Must be one of: spring, summer, autumn, winter.",
        }

    climate = _SYNTHETIC_CLIMATE[(dest, seas)]
    summary = WeatherSummary(
        destination_type=dest,  # type: ignore[arg-type]
        location=location.strip() or "Synthetic Destination",
        season=seas,  # type: ignore[arg-type]
        **climate,
    )
    return {"status": "ok", "forecast": summary.model_dump()}
