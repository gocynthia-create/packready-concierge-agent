"""Unit tests for PII-scrubbed structured JSON logging and OpenTelemetry span export."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor

from packready.observability.logging_setup import JsonFormatter
from packready.observability.redaction import redact_data, redact_text
from packready.observability.tracing import JsonFileSpanExporter


def test_pii_redaction_scrubs_emails_phones_ids_and_keys() -> None:
    raw = (
        "Email alice@example.com, phone 415-555-0199, SSN 123-45-6789, "
        "passport #AB1234567, key AIzaSyD1234567890abcdefghijklmno"
    )
    cleaned = redact_text(raw)
    assert "alice@example.com" not in cleaned
    assert "415-555-0199" not in cleaned
    assert "123-45-6789" not in cleaned
    assert "AB1234567" not in cleaned
    assert "AIzaSyD" not in cleaned
    assert "[REDACTED_EMAIL]" in cleaned
    assert "[REDACTED_PHONE]" in cleaned
    assert "[REDACTED_SSN]" in cleaned
    assert "[REDACTED_PASSPORT]" in cleaned
    assert "[REDACTED_API_KEY]" in cleaned

    nested = redact_data({"api_key": "secret-val", "note": "Reach bob@test.org"})
    assert nested["api_key"] == "[REDACTED_SENSITIVE_FIELD]"
    assert nested["note"] == "Reach [REDACTED_EMAIL]"


def test_json_formatter_scrubs_pii_and_outputs_valid_json() -> None:
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="packready",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="tool_call_completed for alice@example.com",
        args=(),
        exc_info=None,
    )
    record.event_data = {"tool_name": "check_luggage_weight", "phone": "555-867-5309"}
    formatted = formatter.format(record)
    parsed = json.loads(formatted)
    assert "alice@example.com" not in parsed["message"]
    assert "555-867-5309" not in parsed["phone"]
    assert "[REDACTED_EMAIL]" in parsed["message"]
    assert "[REDACTED_PHONE]" in parsed["phone"]


def test_json_file_span_exporter_scrubs_pii_attributes(tmp_path: Path) -> None:
    trace_file = tmp_path / "traces.jsonl"
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(JsonFileSpanExporter(trace_file)))
    tracer = provider.get_tracer("packready.test")

    with tracer.start_as_current_span("tool.get_weather_summary") as span:
        span.set_attribute("destination_type", "forest")
        span.set_attribute("traveler.email", "traveler@example.com")

    lines = trace_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    exported = json.loads(lines[0])
    assert exported["name"] == "tool.get_weather_summary"
    assert exported["attributes"]["destination_type"] == "forest"
    assert exported["attributes"]["traveler.email"] == "[REDACTED_EMAIL]"
