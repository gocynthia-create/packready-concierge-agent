"""Markdown checklist exporter tool with strict Pydantic input validation and PII scrubbing."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from packready.config import get_settings
from packready.models import DestinationType, ExportChecklistInput
from packready.observability.redaction import redact_text


def _sanitize_filename(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", raw.strip().lower()).strip("_")
    return cleaned or "trip_checklist"


def export_checklist_markdown(
    trip_title: str,
    destination_type: DestinationType,
    markdown_content: str,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Export the verified, PII-scrubbed packing checklist to a local Markdown file.

    Args:
        trip_title: Short title for the booked trip (e.g., 'autumn_forest_weekend').
        destination_type: One of 'forest', 'sea', or 'city'.
        markdown_content: The formatted Markdown checklist body.
        output_dir: Optional directory override; defaults to settings.output_dir.

    Returns:
        Dictionary with the saved file path and byte count.
    """
    try:
        req = ExportChecklistInput(
            trip_title=trip_title,
            destination_type=str(destination_type).strip().lower(),  # type: ignore[arg-type]
            markdown_content=markdown_content,
            output_dir=output_dir,
        )
    except ValidationError as exc:
        return {"status": "error", "error": f"Invalid export request: {exc.errors()}"}

    target_dir = Path(req.output_dir) if req.output_dir else get_settings().output_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{_sanitize_filename(req.destination_type)}_{_sanitize_filename(req.trip_title)}.md"
    file_path = target_dir / filename
    scrubbed_body = redact_text(req.markdown_content.strip()) + "\n"
    file_path.write_text(scrubbed_body, encoding="utf-8")

    return {
        "status": "ok",
        "file_path": str(file_path),
        "bytes_written": file_path.stat().st_size,
    }
