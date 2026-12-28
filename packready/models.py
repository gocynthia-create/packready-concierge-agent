"""Strict Pydantic data models for PackReady trips, tools, and checklists."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

DestinationType = Literal["forest", "sea", "city"]
SeasonType = Literal["spring", "summer", "autumn", "winter"]
LuggageType = Literal["backpack", "carry_on", "checked"]
CategoryType = Literal["clothing", "gear", "toiletries", "tech", "documents", "safety"]


class TripRequest(BaseModel):
    """Structured representation of an already-booked trip."""

    user_id: str = Field(default="default_traveler", min_length=1)
    destination_type: DestinationType
    location: str = Field(default="Synthetic Destination", min_length=1)
    days: int = Field(ge=1, le=30)
    season: SeasonType = "summer"
    luggage_type: LuggageType = "carry_on"
    activities: list[str] = Field(default_factory=list)


class PackingItem(BaseModel):
    """Single item in a packing checklist."""

    name: str = Field(min_length=1)
    category: CategoryType
    quantity: int = Field(default=1, ge=1, le=50)
    unit_weight_grams: int = Field(ge=1, le=15000)
    essential: bool = True
    reason: str = ""

    @property
    def total_weight_grams(self) -> int:
        return self.quantity * self.unit_weight_grams


class WeatherSummary(BaseModel):
    """Synthetic weather forecast returned by the weather tool."""

    destination_type: DestinationType
    location: str
    season: SeasonType
    temp_min_c: int
    temp_max_c: int
    rain_probability_pct: int = Field(ge=0, le=100)
    uv_index: int = Field(ge=1, le=11)
    wind_level: Literal["calm", "breezy", "windy"]
    advisory: str


class LuggageWeightReport(BaseModel):
    """Result of evaluating packing list weight against luggage allowance."""

    luggage_type: LuggageType
    total_weight_kg: float
    limit_kg: float
    is_over_limit: bool
    overweight_by_kg: float
    heaviest_items: list[dict[str, object]]
    recommendation: str
