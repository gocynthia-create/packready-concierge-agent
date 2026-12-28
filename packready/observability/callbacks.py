"""ADK tool callbacks for HITL confirmation gates, PII scrubbing, JSON logs, and OTel spans."""

from __future__ import annotations

import time
from typing import Any

from packready.config import get_settings
from packready.observability.logging_setup import configure_logging, log_event
from packready.observability.redaction import redact_data
from packready.observability.tracing import configure_tracing

_LOGGER = configure_logging()
_TRACER = configure_tracing()
_TOOL_START_TIMES: dict[str, float] = {}

# Side-effecting tools gated by Human-in-the-Loop (HITL) confirmation
HITL_PROTECTED_TOOLS: frozenset[str] = frozenset(
    {
        "export_checklist_markdown",
        "record_completed_trip",
    }
)


def before_tool_observability(
    *,
    tool: Any,
    args: dict[str, Any],
    tool_context: Any,
) -> dict[str, Any] | None:
    """ADK before_tool_callback: enforces HITL approval gate and emits PII-scrubbed intent logs."""
    tool_name = getattr(tool, "name", str(tool))
    call_key = f"{id(tool_context)}:{tool_name}"
    _TOOL_START_TIMES[call_key] = time.perf_counter()

    scrubbed_args = redact_data(args)
    user_id = str(tool_context.state.get("user_id", "unknown"))

    log_event(
        _LOGGER,
        "tool_call_started",
        tool_name=tool_name,
        arg_keys=sorted(scrubbed_args.keys()) if isinstance(scrubbed_args, dict) else [],
        user_id=user_id,
    )

    # Explicit Human-in-the-Loop confirmation gate for side-effecting tools
    require_hitl = tool_context.state.get(
        "require_hitl_confirmation",
        get_settings().require_hitl_confirmation,
    )
    if tool_name in HITL_PROTECTED_TOOLS and require_hitl:
        if not tool_context.state.get("hitl_approved", False):
            log_event(
                _LOGGER,
                "hitl_confirmation_required",
                tool_name=tool_name,
                user_id=user_id,
            )
            return {
                "status": "awaiting_human_confirmation",
                "tool_name": tool_name,
                "proposed_args": scrubbed_args,
                "message": (
                    f"Action '{tool_name}' modifies persistent state/files and requires explicit "
                    "human confirmation. Present the proposed checklist summary to the traveler and "
                    "call confirm_human_action(approved=True) once they confirm."
                ),
            }

    return None


def after_tool_observability(
    *,
    tool: Any,
    args: dict[str, Any],
    tool_context: Any,
    tool_response: Any,
) -> dict[str, Any] | None:
    """ADK after_tool_callback: records latency, emits PII-scrubbed OTel span and JSON log."""
    tool_name = getattr(tool, "name", str(tool))
    call_key = f"{id(tool_context)}:{tool_name}"
    start = _TOOL_START_TIMES.pop(call_key, None)
    latency_ms = round((time.perf_counter() - start) * 1000, 2) if start is not None else 0.0
    status = tool_response.get("status", "ok") if isinstance(tool_response, dict) else "ok"
    user_id = str(tool_context.state.get("user_id", "unknown"))

    with _TRACER.start_as_current_span(f"tool.{tool_name}") as span:
        span.set_attribute("tool.name", tool_name)
        span.set_attribute("tool.status", str(status))
        span.set_attribute("tool.latency_ms", latency_ms)
        span.set_attribute("traveler.user_id", user_id)

    log_event(
        _LOGGER,
        "tool_call_completed",
        tool_name=tool_name,
        status=status,
        latency_ms=latency_ms,
        user_id=user_id,
    )
    return None
