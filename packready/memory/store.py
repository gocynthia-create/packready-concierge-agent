"""Async SQLite-backed long-term memory with PII scrubbing and non-blocking background writes."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import aiosqlite

from packready.observability.redaction import redact_data, redact_text


class AsyncMemoryStore:
    """Non-blocking SQLite store for traveler preferences and completed trips.

    Uses `aiosqlite` for async I/O and supports scheduling writes as background
    `asyncio.Task`s so UI/agent rendering is never blocked by disk operations.
    All persisted strings are scrubbed through `redact_text` / `redact_data`
    prior to storage.
    """

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._schema_ready = False
        self._background_tasks: set[asyncio.Task[Any]] = set()

    async def init_schema(self) -> None:
        """Create SQLite tables asynchronously if not already initialized."""
        if self._schema_ready:
            return
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS user_preferences (
                    user_id TEXT NOT NULL,
                    pref_key TEXT NOT NULL,
                    pref_value TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (user_id, pref_key)
                );

                CREATE TABLE IF NOT EXISTS past_trips (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    destination_type TEXT NOT NULL,
                    location TEXT NOT NULL,
                    days INTEGER NOT NULL,
                    luggage_type TEXT NOT NULL,
                    summary_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            await conn.commit()
        self._schema_ready = True

    def _track_task(self, coro: Any) -> asyncio.Task[Any]:
        """Schedule an async coroutine as a tracked background task."""
        task = asyncio.create_task(coro)
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)
        return task

    async def flush_background_tasks(self) -> None:
        """Await all pending background persistence tasks (useful on shutdown or tests)."""
        if self._background_tasks:
            await asyncio.gather(*list(self._background_tasks), return_exceptions=False)

    async def set_preference(self, user_id: str, key: str, value: str) -> dict[str, str]:
        """Asynchronously upsert a PII-scrubbed traveler preference."""
        await self.init_schema()
        clean_user = redact_text(user_id.strip())
        clean_key = redact_text(key.strip().lower())
        clean_value = redact_text(value.strip())
        now = datetime.now(UTC).isoformat()

        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                """
                INSERT INTO user_preferences (user_id, pref_key, pref_value, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id, pref_key) DO UPDATE SET
                    pref_value = excluded.pref_value,
                    updated_at = excluded.updated_at
                """,
                (clean_user, clean_key, clean_value, now),
            )
            await conn.commit()
        return {"user_id": clean_user, "key": clean_key, "value": clean_value}

    def schedule_set_preference(self, user_id: str, key: str, value: str) -> asyncio.Task[dict[str, str]]:
        """Schedule preference persistence in a non-blocking background task."""
        return self._track_task(self.set_preference(user_id, key, value))

    async def get_preferences(self, user_id: str) -> dict[str, str]:
        """Asynchronously fetch all standing preferences for a traveler."""
        await self.init_schema()
        clean_user = redact_text(user_id.strip())
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute(
                "SELECT pref_key, pref_value FROM user_preferences WHERE user_id = ? ORDER BY pref_key",
                (clean_user,),
            ) as cursor:
                rows = await cursor.fetchall()
        return {str(row["pref_key"]): str(row["pref_value"]) for row in rows}

    async def record_trip(
        self,
        user_id: str,
        destination_type: str,
        location: str,
        days: int,
        luggage_type: str,
        key_items: list[str],
        notes: str = "",
    ) -> int:
        """Asynchronously persist a PII-scrubbed trip summary."""
        await self.init_schema()
        clean_user = redact_text(user_id.strip())
        clean_location = redact_text(location.strip())
        clean_items = redact_data(key_items)
        clean_notes = redact_text(notes.strip())
        now = datetime.now(UTC).isoformat()
        payload = json.dumps({"key_items": clean_items, "notes": clean_notes})

        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute(
                """
                INSERT INTO past_trips (
                    user_id, destination_type, location, days, luggage_type, summary_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (clean_user, destination_type, clean_location, days, luggage_type, payload, now),
            )
            await conn.commit()
            return int(cursor.lastrowid or 0)

    def schedule_record_trip(
        self,
        user_id: str,
        destination_type: str,
        location: str,
        days: int,
        luggage_type: str,
        key_items: list[str],
        notes: str = "",
    ) -> asyncio.Task[int]:
        """Schedule trip summary persistence in a non-blocking background task."""
        return self._track_task(
            self.record_trip(
                user_id=user_id,
                destination_type=destination_type,
                location=location,
                days=days,
                luggage_type=luggage_type,
                key_items=key_items,
                notes=notes,
            )
        )

    async def get_past_trips(self, user_id: str, limit: int = 5) -> list[dict[str, Any]]:
        """Asynchronously retrieve recent past trips for a traveler."""
        await self.init_schema()
        clean_user = redact_text(user_id.strip())
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute(
                """
                SELECT id, destination_type, location, days, luggage_type, summary_json, created_at
                FROM past_trips
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (clean_user, limit),
            ) as cursor:
                rows = await cursor.fetchall()

        results: list[dict[str, Any]] = []
        for row in rows:
            summary = json.loads(row["summary_json"])
            results.append(
                {
                    "trip_id": row["id"],
                    "destination_type": row["destination_type"],
                    "location": row["location"],
                    "days": row["days"],
                    "luggage_type": row["luggage_type"],
                    "key_items": summary.get("key_items", []),
                    "notes": summary.get("notes", ""),
                    "created_at": row["created_at"],
                }
            )
        return results


# Backwards-compatible alias
MemoryStore = AsyncMemoryStore
