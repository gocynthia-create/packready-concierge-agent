"""Unit tests for SQLite persistent memory and short-term session context guard."""

from __future__ import annotations

from pathlib import Path

from packready.memory.session_guard import SessionContextGuard
from packready.memory.store import MemoryStore


def test_memory_store_preferences_and_trips(tmp_path: Path) -> None:
    store = MemoryStore(tmp_path / "test_memory.db")

    store.set_preference("alice", "default_luggage", "carry_on")
    store.set_preference("alice", "medical", "contact_lenses")
    # Update existing preference
    store.set_preference("alice", "default_luggage", "backpack")

    prefs = store.get_preferences("alice")
    assert prefs == {"default_luggage": "backpack", "medical": "contact_lenses"}

    trip_id = store.record_trip(
        user_id="alice",
        destination_type="forest",
        location="Pine Ridge Synthetic Park",
        days=3,
        luggage_type="backpack",
        key_items=["Headlamp", "Rain Jacket", "First-Aid Kit"],
        notes="Rainy weekend",
    )
    assert trip_id > 0

    history = store.get_past_trips("alice")
    assert len(history) == 1
    assert history[0]["destination_type"] == "forest"
    assert "Headlamp" in history[0]["key_items"]


def test_session_context_guard_prunes_old_turns() -> None:
    guard = SessionContextGuard(max_turns=3)
    for i in range(5):
        guard.add_turn("user", f"Turn number {i}")

    assert len(guard.turns) == 3
    assert len(guard.archived_summary) == 2
    rendered = guard.render_context_block()
    assert "Earlier conversation summary:" in rendered
    assert "Turn number 0" in rendered
    assert "Turn number 4" in rendered
