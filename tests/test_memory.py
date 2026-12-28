"""Unit tests for async SQLite memory, background persistence, PII scrubbing, and session guard."""

from __future__ import annotations

from pathlib import Path

import pytest

from packready.memory.session_guard import SessionContextGuard
from packready.memory.store import AsyncMemoryStore


@pytest.mark.asyncio
async def test_async_memory_store_background_tasks_and_pii_scrubbing(tmp_path: Path) -> None:
    store = AsyncMemoryStore(tmp_path / "test_memory.db")

    # Schedule non-blocking background preference writes
    store.schedule_set_preference("alice", "default_luggage", "carry_on")
    store.schedule_set_preference("alice", "emergency_contact", "Call 555-123-4567 or bob@example.com")
    await store.flush_background_tasks()

    prefs = await store.get_preferences("alice")
    assert prefs["default_luggage"] == "carry_on"
    assert "555-123-4567" not in prefs["emergency_contact"]
    assert "bob@example.com" not in prefs["emergency_contact"]
    assert "[REDACTED_PHONE]" in prefs["emergency_contact"]
    assert "[REDACTED_EMAIL]" in prefs["emergency_contact"]

    # Schedule non-blocking background trip summary write
    store.schedule_record_trip(
        user_id="alice",
        destination_type="forest",
        location="Pine Ridge Synthetic Park",
        days=3,
        luggage_type="backpack",
        key_items=["Headlamp", "Rain Jacket", "First-Aid Kit"],
        notes="Rainy weekend; passport #AB1234567 kept dry",
    )
    await store.flush_background_tasks()

    history = await store.get_past_trips("alice")
    assert len(history) == 1
    assert history[0]["destination_type"] == "forest"
    assert "Headlamp" in history[0]["key_items"]
    assert "AB1234567" not in history[0]["notes"]
    assert "[REDACTED_PASSPORT]" in history[0]["notes"]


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
