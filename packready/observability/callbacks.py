"""ADK tool callbacks for guardrails, latency tracking, JSON logs, and OTel spans."""

from __future__ import annotations

import time
from typing import Any

from packready.observability.logging_setup import configure_logging, log_event
from packready.observability.tracing import configure_tracing

_LOGGER = configure_logging()
_TRACER = configure_tracing()
_TOOL_START_TIMES: dict[str, float] = {}


def before_tool_observability(*, tool: Any, args: dict[str, Any], tool_context: Any) -> dict[str, Any] | None:
    """ADK before_tool_callback: records start time and emits structured log."""
    tool_name = getattr(tool, "name", str(tool))
    call_key = f"{id(tool_context)}:{tool_name}"
    _TOOL_START_TIMES[call_key] = time.perf_counter()

    log_event(
        _LOGGER,
        "tool_call_started",
        tool_name=tool_name,
        arg_keys=sorted(args.keys()),
        user_id=tool_context.state.get("user_id", "unknown"),
    )
    return None


def after_tool_observability(
    *,
    tool: Any,
    args: dict[str, Any],
    tool_context: Any,
    tool_response: Any,
) -> dict[str, Any] | None:
    """ADK after_tool_callback: records latency, emits OTel span and JSON log."""
    tool_name = getattr(tool, "name", str(tool))
    call_key = f"{id(tool_context)}:{tool_name}"
    start = _TOOL_START_TIMES.pop(call_key, None)
    latency_ms = round((time.perf_counter() - start) * 1000, 2) if start is not None else 0.0
    status = tool_response.get("status", "ok") if isinstance(tool_response, dict) else "ok"

    with _TRACER.start_as_current_span(f"tool.{tool_name}") as span:
        span.set_attribute("tool.name", tool_name)
        span.set_attribute("tool.status", str(status))
        span.set_attribute("tool.latency_ms", latency_ms)
        span.set_attribute("traveler.user_id", str(tool_context.state.get("user_id", "unknown")))

    log_event(
        _LOGGER,
        "tool_call_completed",
        tool_name=tool_name,
        status=status,
        latency_ms=latency_ms,
        user_id=tool_context.state.get("user_id", "unknown"),
    )
    return None
