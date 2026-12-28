"""Async ADK memory tools using non-blocking background persistence and strict Pydantic validation."""

from __future__ import annotations

from typing import Any

from google.adk.tools.tool_context import ToolContext
from pydantic import ValidationError

from packready.config import get_settings
from packready.memory.store import AsyncMemoryStore
from packready.models import (
    CompletedTripInput,
    DestinationType,
    LuggageType,
    TravelerPreferenceInput,
)

_ACTIVE_STORE: AsyncMemoryStore | None = None


def get_memory_store() -> AsyncMemoryStore:
    """Return an AsyncMemoryStore bound to the current configured DB path."""
    global _ACTIVE_STORE
    db_path = get_settings().memory_db_path
    if _ACTIVE_STORE is None or _ACTIVE_STORE.db_path != db_path:
        _ACTIVE_STORE = AsyncMemoryStore(db_path)
    return _ACTIVE_STORE


async def get_traveler_profile(
    user_id: str,
    tool_context: ToolContext | None = None,
) -> dict[str, Any]:
    """Asynchronously load a traveler's persistent preferences and recent trip history.

    Args:
        user_id: Identifier for the traveler (e.g., 'alice').
        tool_context: ADK ToolContext injected automatically at runtime.

    Returns:
        Dictionary with saved preferences and up to 5 recent trips.
    """
    if not user_id.strip():
        return {"status": "error", "error": "user_id must not be empty."}

    store = get_memory_store()
    prefs = await store.get_preferences(user_id)
    past_trips = await store.get_past_trips(user_id, limit=5)

    if tool_context is not None:
        tool_context.state["user_id"] = user_id
        tool_context.state["traveler_preferences"] = prefs

    return {
        "status": "ok",
        "user_id": user_id,
        "preferences": prefs,
        "past_trips": past_trips,
    }


async def save_traveler_preference(
    user_id: str,
    preference_key: str,
    preference_value: str,
    tool_context: ToolContext | None = None,
) -> dict[str, Any]:
    """Schedule non-blocking background persistence for a standing traveler preference.

    Args:
        user_id: Identifier for the traveler.
        preference_key: Preference name (e.g., 'default_luggage', 'medical', 'avoid_material').
        preference_value: Preference value (e.g., 'carry_on', 'contact_lenses', 'wool').
        tool_context: ADK ToolContext injected automatically at runtime.

    Returns:
        Confirmation dictionary indicating the background write was scheduled.
    """
    try:
        req = TravelerPreferenceInput(
            user_id=user_id,
            preference_key=preference_key,
            preference_value=preference_value,
        )
    except ValidationError as exc:
        return {"status": "error", "error": f"Invalid preference input: {exc.errors()}"}

    store = get_memory_store()
    store.schedule_set_preference(req.user_id, req.preference_key, req.preference_value)

    if tool_context is not None:
        prefs = dict(tool_context.state.get("traveler_preferences", {}))
        prefs[req.preference_key.strip().lower()] = req.preference_value.strip()
        tool_context.state["traveler_preferences"] = prefs

    return {
        "status": "scheduled",
        "saved": {
            "user_id": req.user_id,
            "key": req.preference_key.strip().lower(),
            "value": req.preference_value.strip(),
        },
        "execution_mode": "async_background_task",
    }


async def record_completed_trip(
    user_id: str,
    destination_type: DestinationType,
    location: str,
    days: int,
    luggage_type: LuggageType,
    key_items: list[str],
    notes: str = "",
) -> dict[str, Any]:
    """Schedule non-blocking background persistence of a finalized trip summary.

    Args:
        user_id: Identifier for the traveler.
        destination_type: One of 'forest', 'sea', or 'city'.
        location: Synthetic destination name.
        days: Number of days for the trip (1-30).
        luggage_type: One of 'backpack', 'carry_on', or 'checked'.
        key_items: Top 1-25 standout items packed for this trip.
        notes: Optional short note about lessons or constraints.

    Returns:
        Confirmation dictionary indicating background persistence was queued.
    """
    try:
        req = CompletedTripInput(
            user_id=user_id,
            destination_type=str(destination_type).strip().lower(),  # type: ignore[arg-type]
            location=location,
            days=days,
            luggage_type=str(luggage_type).strip().lower(),  # type: ignore[arg-type]
            key_items=key_items,
            notes=notes,
        )
    except ValidationError as exc:
        return {"status": "error", "error": f"Invalid completed trip input: {exc.errors()}"}

    store = get_memory_store()
    store.schedule_record_trip(
        user_id=req.user_id,
        destination_type=req.destination_type,
        location=req.location,
        days=req.days,
        luggage_type=req.luggage_type,
        key_items=req.key_items,
        notes=req.notes,
    )
    return {
        "status": "scheduled",
        "destination_type": req.destination_type,
        "location": req.location,
        "execution_mode": "async_background_task",
    }
