"""ADK tools that bridge session context with the persistent SQLite MemoryStore."""

from __future__ import annotations

from typing import Any

from google.adk.tools.tool_context import ToolContext

from packready.config import get_settings
from packready.memory.store import MemoryStore


def _get_store() -> MemoryStore:
    return MemoryStore(get_settings().memory_db_path)


def get_traveler_profile(user_id: str, tool_context: ToolContext | None = None) -> dict[str, Any]:
    """Load a traveler's persistent preferences and recent trip history from SQLite memory.

    Args:
        user_id: Identifier for the traveler (e.g., 'alice').
        tool_context: ADK ToolContext injected automatically at runtime.

    Returns:
        Dictionary with saved preferences and up to 5 recent trips.
    """
    store = _get_store()
    prefs = store.get_preferences(user_id)
    past_trips = store.get_past_trips(user_id, limit=5)

    if tool_context is not None:
        tool_context.state["user_id"] = user_id
        tool_context.state["traveler_preferences"] = prefs

    return {
        "status": "ok",
        "user_id": user_id,
        "preferences": prefs,
        "past_trips": past_trips,
    }


def save_traveler_preference(
    user_id: str,
    preference_key: str,
    preference_value: str,
    tool_context: ToolContext | None = None,
) -> dict[str, Any]:
    """Persist a standing traveler preference across sessions.

    Args:
        user_id: Identifier for the traveler.
        preference_key: Preference name (e.g., 'default_luggage', 'medical', 'avoid_material').
        preference_value: Preference value (e.g., 'carry_on', 'contact_lenses', 'wool').
        tool_context: ADK ToolContext injected automatically at runtime.

    Returns:
        Confirmation dictionary containing the saved preference.
    """
    if not preference_key.strip() or not preference_value.strip():
        return {"status": "error", "error": "preference_key and preference_value are required."}

    store = _get_store()
    saved = store.set_preference(user_id, preference_key, preference_value)

    if tool_context is not None:
        prefs = dict(tool_context.state.get("traveler_preferences", {}))
        prefs[saved["key"]] = saved["value"]
        tool_context.state["traveler_preferences"] = prefs

    return {"status": "ok", "saved": saved}


def record_completed_trip(
    user_id: str,
    destination_type: str,
    location: str,
    days: int,
    luggage_type: str,
    key_items: list[str],
    notes: str = "",
) -> dict[str, Any]:
    """Save a summary of a finalized packing plan so future trips can reference it.

    Args:
        user_id: Identifier for the traveler.
        destination_type: One of 'forest', 'sea', or 'city'.
        location: Synthetic destination name.
        days: Number of days for the trip.
        luggage_type: One of 'backpack', 'carry_on', or 'checked'.
        key_items: Top 5-10 standout items packed for this trip.
        notes: Optional short note about lessons or constraints.

    Returns:
        Dictionary with the persisted trip_id.
    """
    store = _get_store()
    trip_id = store.record_trip(
        user_id=user_id,
        destination_type=destination_type.strip().lower(),
        location=location.strip(),
        days=days,
        luggage_type=luggage_type.strip().lower(),
        key_items=key_items,
        notes=notes,
    )
    return {"status": "ok", "trip_id": trip_id}
