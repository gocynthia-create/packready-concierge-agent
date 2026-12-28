"""Unit tests for PackReady tools with strict Pydantic input validation."""

from __future__ import annotations

from pathlib import Path

from packready.models import PackingItem
from packready.tools.exporter import export_checklist_markdown
from packready.tools.gear_rules import get_destination_essentials
from packready.tools.luggage import check_luggage_weight
from packready.tools.weather import get_weather_summary


def test_weather_summary_valid_destinations() -> None:
    for dest in ("forest", "sea", "city"):
        res = get_weather_summary(dest, location=f"Test {dest.title()}", season="autumn")
        assert res["status"] == "ok"
        assert res["forecast"]["destination_type"] == dest
        assert 0 <= res["forecast"]["rain_probability_pct"] <= 100


def test_weather_summary_rejects_invalid_inputs() -> None:
    bad_dest = get_weather_summary("desert", season="summer")  # type: ignore[arg-type]
    assert bad_dest["status"] == "error"

    bad_season = get_weather_summary("forest", season="monsoon")  # type: ignore[arg-type]
    assert bad_season["status"] == "error"


def test_destination_essentials_forest_rain_and_cold() -> None:
    res = get_destination_essentials(
        destination_type="forest",
        days=4,
        activities=["hiking"],
        rain_probability_pct=65,
        temp_min_c=1,
    )
    assert res["status"] == "ok"
    names = {item["name"] for item in res["recommended_items"]}
    assert "Headlamp with Spare Batteries" in names
    assert "Insect & Tick Repellent" in names
    assert "Waterproof Rain Jacket" in names
    assert "Insulated Layer / Fleece Jacket" in names
    assert "Warm Hat & Gloves" in names
    assert "Trekking Poles (collapsible)" in names


def test_destination_essentials_sea_and_city() -> None:
    sea = get_destination_essentials("sea", days=5, activities=["snorkeling"])
    sea_names = {item["name"] for item in sea["recommended_items"]}
    assert "Reef-Safe Sunscreen (SPF 50+)" in sea_names
    assert "Waterproof Dry Bag (10L)" in sea_names
    assert "Snorkel Mask & Rash Guard" in sea_names

    city = get_destination_essentials("city", days=3, activities=["business"], rain_probability_pct=50)
    city_names = {item["name"] for item in city["recommended_items"]}
    assert "Comfortable Walking Shoes" in city_names
    assert "Universal Power Adapter" in city_names
    assert "Compact Travel Umbrella" in city_names
    assert "Laptop + Charger" in city_names


def test_luggage_weight_strict_pydantic_validation() -> None:
    light_items = [
        PackingItem(name="Shirts", category="clothing", quantity=4, unit_weight_grams=180),
        PackingItem(name="Shoes", category="clothing", quantity=1, unit_weight_grams=750),
    ]
    ok_res = check_luggage_weight(light_items, luggage_type="carry_on")
    assert ok_res["status"] == "ok"
    assert ok_res["report"]["is_over_limit"] is False
    assert ok_res["report"]["total_weight_kg"] == 1.47

    heavy_items = [
        PackingItem(name="Heavy Tent", category="gear", quantity=1, unit_weight_grams=6500),
        PackingItem(name="Boots", category="clothing", quantity=1, unit_weight_grams=1200),
    ]
    over_res = check_luggage_weight(heavy_items, luggage_type="backpack")
    assert over_res["status"] == "ok"
    assert over_res["report"]["is_over_limit"] is True
    assert over_res["report"]["overweight_by_kg"] == 0.7

    # Rejects empty or malformed inputs via strict Pydantic schema
    bad_res = check_luggage_weight([], luggage_type="carry_on")
    assert bad_res["status"] == "error"


def test_export_checklist_markdown_scrubs_pii(tmp_path: Path) -> None:
    res = export_checklist_markdown(
        trip_title="Autumn Cabin Trip!",
        destination_type="forest",
        markdown_content="# Forest Checklist\nContact: alice@example.com\n- [ ] Headlamp",
        output_dir=str(tmp_path),
    )
    assert res["status"] == "ok"
    saved_path = Path(res["file_path"])
    assert saved_path.exists()
    assert saved_path.name == "forest_autumn_cabin_trip.md"
    content = saved_path.read_text(encoding="utf-8")
    assert "Headlamp" in content
    assert "alice@example.com" not in content
    assert "[REDACTED_EMAIL]" in content
