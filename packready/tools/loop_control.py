"""Loop control tool for ADK LoopAgent verification-and-revision workflow."""

from __future__ import annotations

from typing import Any

from google.adk.tools.tool_context import ToolContext


def approve_checklist(
    summary: str,
    total_weight_kg: float,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Approve the verified packing checklist and exit the refinement loop.

    Call this tool ONLY when the checklist passes both weather/safety coverage
    and luggage weight compliance checks.

    Args:
        summary: Short confirmation explaining why the checklist passed verification.
        total_weight_kg: Verified total weight in kilograms.
        tool_context: ADK ToolContext used to escalate and stop the LoopAgent.

    Returns:
        Approval confirmation dictionary.
    """
    tool_context.state["verification_status"] = "approved"
    tool_context.state["verified_weight_kg"] = total_weight_kg
    tool_context.actions.escalate = True
    return {
        "status": "approved",
        "summary": summary,
        "total_weight_kg": total_weight_kg,
    }
