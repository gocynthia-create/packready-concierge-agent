"""Strict Pydantic input and output models for PackReady tools and workflows."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DestinationType = Literal["forest", "sea", "city"]
SeasonType = Literal["spring", "summer", "autumn", "winter"]
LuggageType = Literal["backpack", "carry_on", "checked"]
CategoryType = Literal["clothing", "gear", "toiletries", "tech", "documents", "safety"]


class PackingItem(BaseModel):
    """Single validated item in a packing checklist."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    category: CategoryType = "gear"
    quantity: int = Field(default=1, ge=1, le=50)
    unit_weight_grams: int = Field(default=200, ge=1, le=15000)
    essential: bool = True
    reason: str = Field(default="", max_length=240)

    @property
    def total_weight_grams(self) -> int:
        return self.quantity * self.unit_weight_grams


class WeatherQueryInput(BaseModel):
    """Strict input schema for get_weather_summary."""

    model_config = ConfigDict(extra="forbid")

    destination_type: DestinationType
    location: str = Field(default="Synthetic Destination", min_length=1, max_length=120)
    season: SeasonType = "summer"


class DestinationEssentialsInput(BaseModel):
    """Strict input schema for get_destination_essentials."""

    model_config = ConfigDict(extra="forbid")

    destination_type: DestinationType
    days: int = Field(ge=1, le=30)
    activities: list[str] = Field(default_factory=list)
    rain_probability_pct: int = Field(default=20, ge=0, le=100)
    temp_min_c: int = Field(default=15, ge=-40, le=55)


class LuggageWeightInput(BaseModel):
    """Strict input schema for check_luggage_weight."""

    model_config = ConfigDict(extra="forbid")

    items: list[PackingItem] = Field(min_length=1)
    luggage_type: LuggageType = "carry_on"


class ExportChecklistInput(BaseModel):
    """Strict input schema for export_checklist_markdown."""

    model_config = ConfigDict(extra="forbid")

    trip_title: str = Field(min_length=1, max_length=120)
    destination_type: DestinationType
    markdown_content: str = Field(min_length=1)
    output_dir: str | None = None


class TravelerPreferenceInput(BaseModel):
    """Strict input schema for save_traveler_preference."""

    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(min_length=1, max_length=80)
    preference_key: str = Field(min_length=1, max_length=60)
    preference_value: str = Field(min_length=1, max_length=240)


class CompletedTripInput(BaseModel):
    """Strict input schema for record_completed_trip."""

    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(min_length=1, max_length=80)
    destination_type: DestinationType
    location: str = Field(min_length=1, max_length=120)
    days: int = Field(ge=1, le=30)
    luggage_type: LuggageType = "carry_on"
    key_items: list[str] = Field(min_length=1, max_length=25)
    notes: str = Field(default="", max_length=500)


class TripRequest(BaseModel):
    """Structured representation of an already-booked trip."""

    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(default="default_traveler", min_length=1)
    destination_type: DestinationType
    location: str = Field(default="Synthetic Destination", min_length=1)
    days: int = Field(ge=1, le=30)
    season: SeasonType = "summer"
    luggage_type: LuggageType = "carry_on"
    activities: list[str] = Field(default_factory=list)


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
