"""Human-in-the-Loop (HITL) confirmation tool for side-effecting agent actions."""

from __future__ import annotations

from typing import Any

from google.adk.tools.tool_context import ToolContext


def confirm_human_action(
    approved: bool,
    reviewer_note: str = "",
    tool_context: ToolContext | None = None,
) -> dict[str, Any]:
    """Record explicit human approval or rejection for side-effecting actions.

    Protected actions (exporting files to disk and persisting trip history) require
    `hitl_approved=True` in session state before `before_tool_observability` permits
    execution.

    Args:
        approved: True if the human traveler confirmed the proposed action, False to cancel.
        reviewer_note: Optional short note from the traveler (e.g., 'Looks good, save it').
        tool_context: ADK ToolContext used to update session approval state.

    Returns:
        Dictionary reflecting the recorded human decision.
    """
    if tool_context is not None:
        tool_context.state["hitl_approved"] = bool(approved)
        tool_context.state["hitl_reviewer_note"] = reviewer_note.strip()

    return {
        "status": "approved" if approved else "rejected",
        "hitl_approved": bool(approved),
        "reviewer_note": reviewer_note.strip(),
    }
