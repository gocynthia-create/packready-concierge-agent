"""OpenTelemetry tracing setup with PII-scrubbed JSONL span export."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import (
    SimpleSpanProcessor,
    SpanExporter,
    SpanExportResult,
)

from packready.config import get_settings
from packready.observability.redaction import redact_data, redact_text


class JsonFileSpanExporter(SpanExporter):
    """Writes PII-scrubbed OpenTelemetry spans as newline-delimited JSON."""

    def __init__(self, trace_file: Path) -> None:
        self.trace_file = trace_file
        self.trace_file.parent.mkdir(parents=True, exist_ok=True)

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        try:
            with self.trace_file.open("a", encoding="utf-8") as fh:
                for span in spans:
                    ctx = span.get_span_context()
                    record: dict[str, Any] = {
                        "name": redact_text(span.name),
                        "trace_id": format(ctx.trace_id, "032x") if ctx else "",
                        "span_id": format(ctx.span_id, "016x") if ctx else "",
                        "start_time_ns": span.start_time,
                        "end_time_ns": span.end_time,
                        "duration_ms": round(
                            ((span.end_time or 0) - (span.start_time or 0)) / 1_000_000, 3
                        ),
                        "attributes": redact_data(dict(span.attributes or {})),
                        "status": span.status.status_code.name,
                    }
                    fh.write(json.dumps(record, default=str) + "\n")
            return SpanExportResult.SUCCESS
        except OSError:
            return SpanExportResult.FAILURE

    def shutdown(self) -> None:
        return None


_TRACING_INITIALIZED = False


def configure_tracing(trace_file: Path | None = None) -> trace.Tracer:
    """Initialize OpenTelemetry tracing with a PII-scrubbed JSONL file exporter."""
    global _TRACING_INITIALIZED
    settings = get_settings()
    target_file = trace_file or (settings.trace_dir / "packready_traces.jsonl")

    if not _TRACING_INITIALIZED:
        resource = Resource.create({"service.name": settings.app_name})
        provider = TracerProvider(resource=resource)
        provider.add_span_processor(SimpleSpanProcessor(JsonFileSpanExporter(target_file)))
        trace.set_tracer_provider(provider)
        _TRACING_INITIALIZED = True

    return trace.get_tracer(settings.app_name)
