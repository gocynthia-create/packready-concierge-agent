"""Unit tests for structured JSON logging and OpenTelemetry JSONL span export."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor

from packready.observability.logging_setup import JsonFormatter
from packready.observability.tracing import JsonFileSpanExporter


def test_json_formatter_outputs_valid_json() -> None:
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="packready",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="tool_call_completed",
        args=(),
        exc_info=None,
    )
    record.event_data = {"tool_name": "check_luggage_weight", "latency_ms": 4.2}
    formatted = formatter.format(record)
    parsed = json.loads(formatted)
    assert parsed["message"] == "tool_call_completed"
    assert parsed["tool_name"] == "check_luggage_weight"
    assert parsed["latency_ms"] == 4.2


def test_json_file_span_exporter_writes_spans(tmp_path: Path) -> None:
    trace_file = tmp_path / "traces.jsonl"
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(JsonFileSpanExporter(trace_file)))
    tracer = provider.get_tracer("packready.test")

    with tracer.start_as_current_span("tool.get_weather_summary") as span:
        span.set_attribute("destination_type", "forest")

    lines = trace_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    exported = json.loads(lines[0])
    assert exported["name"] == "tool.get_weather_summary"
    assert exported["attributes"]["destination_type"] == "forest"
