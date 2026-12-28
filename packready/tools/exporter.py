"""Markdown checklist exporter tool."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from packready.config import get_settings


def _sanitize_filename(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", raw.strip().lower()).strip("_")
    return cleaned or "trip_checklist"


def export_checklist_markdown(
    trip_title: str,
    destination_type: str,
    markdown_content: str,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Export the verified packing checklist to a local Markdown file.

    Args:
        trip_title: Short title for the booked trip (e.g., 'autumn_forest_weekend').
        destination_type: One of 'forest', 'sea', or 'city'.
        markdown_content: The formatted Markdown checklist body.
        output_dir: Optional directory override; defaults to settings.output_dir.

    Returns:
        Dictionary with the saved file path and byte count.
    """
    if not markdown_content.strip():
        return {"status": "error", "error": "markdown_content must not be empty."}

    target_dir = Path(output_dir) if output_dir else get_settings().output_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{_sanitize_filename(destination_type)}_{_sanitize_filename(trip_title)}.md"
    file_path = target_dir / filename
    file_path.write_text(markdown_content.strip() + "\n", encoding="utf-8")

    return {
        "status": "ok",
        "file_path": str(file_path),
        "bytes_written": file_path.stat().st_size,
    }
