"""SQLite-backed long-term memory for traveler preferences and past trips."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class MemoryStore:
    """Persists traveler preferences and completed trip summaries across sessions."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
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

    def set_preference(self, user_id: str, key: str, value: str) -> dict[str, str]:
        """Upsert a standing preference for a traveler (e.g., luggage=carry_on)."""
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO user_preferences (user_id, pref_key, pref_value, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id, pref_key) DO UPDATE SET
                    pref_value = excluded.pref_value,
                    updated_at = excluded.updated_at
                """,
                (user_id.strip(), key.strip().lower(), value.strip(), now),
            )
        return {"user_id": user_id, "key": key.strip().lower(), "value": value.strip()}

    def get_preferences(self, user_id: str) -> dict[str, str]:
        """Return all standing preferences for a traveler."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT pref_key, pref_value FROM user_preferences WHERE user_id = ? ORDER BY pref_key",
                (user_id.strip(),),
            ).fetchall()
        return {row["pref_key"]: row["pref_value"] for row in rows}

    def record_trip(
        self,
        user_id: str,
        destination_type: str,
        location: str,
        days: int,
        luggage_type: str,
        key_items: list[str],
        notes: str = "",
    ) -> int:
        """Persist a completed trip packing summary for future recall."""
        now = datetime.now(UTC).isoformat()
        payload = json.dumps({"key_items": key_items, "notes": notes})
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO past_trips (
                    user_id, destination_type, location, days, luggage_type, summary_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id.strip(), destination_type, location, days, luggage_type, payload, now),
            )
            return int(cursor.lastrowid or 0)

    def get_past_trips(self, user_id: str, limit: int = 5) -> list[dict[str, Any]]:
        """Retrieve the most recent past trips for a traveler."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, destination_type, location, days, luggage_type, summary_json, created_at
                FROM past_trips
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (user_id.strip(), limit),
            ).fetchall()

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
