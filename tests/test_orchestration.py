"""Unit tests for ADK multi-agent orchestration, strategic model routing, and HITL gates."""

from __future__ import annotations

from types import SimpleNamespace

from google.adk.agents import LoopAgent, SequentialAgent

from packready.agent import build_packready_agent
from packready.observability.callbacks import after_tool_observability, before_tool_observability
from packready.routing import ModelRouter
from packready.tools.hitl import confirm_human_action
from packready.tools.loop_control import approve_checklist


def test_adk_pipeline_structure_and_strategic_model_routing() -> None:
    router = ModelRouter(fast_model="gemini-2.5-flash", reasoning_model="gemini-2.5-pro")
    pipeline = build_packready_agent(router=router, max_loops=2)

    assert isinstance(pipeline, SequentialAgent)
    assert [a.name for a in pipeline.sub_agents] == [
        "ContextResearchAgent",
        "PackingVerificationLoop",
        "FinalizerAgent",
    ]

    context_agent = pipeline.sub_agents[0]
    loop_agent = pipeline.sub_agents[1]
    finalizer_agent = pipeline.sub_agents[2]

    assert isinstance(loop_agent, LoopAgent)
    assert loop_agent.max_iterations == 2
    drafter_agent, critic_agent = loop_agent.sub_agents

    # Verify strategic multi-model routing (fast tier vs reasoning tier)
    assert context_agent.model == "gemini-2.5-flash"
    assert finalizer_agent.model == "gemini-2.5-flash"
    assert drafter_agent.model == "gemini-2.5-pro"
    assert critic_agent.model == "gemini-2.5-pro"


def test_approve_checklist_sets_escalate_flag() -> None:
    fake_context = SimpleNamespace(
        state={},
        actions=SimpleNamespace(escalate=False),
    )
    res = approve_checklist(
        summary="Within 10kg carry-on limit and includes rain gear.",
        total_weight_kg=6.4,
        tool_context=fake_context,  # type: ignore[arg-type]
    )
    assert res["status"] == "approved"
    assert fake_context.actions.escalate is True
    assert fake_context.state["verification_status"] == "approved"
    assert fake_context.state["verified_weight_kg"] == 6.4


def test_hitl_confirmation_gate_blocks_until_approved() -> None:
    protected_tool = SimpleNamespace(name="export_checklist_markdown")
    fake_context = SimpleNamespace(
        state={"user_id": "alice", "require_hitl_confirmation": True, "hitl_approved": False}
    )

    # First attempt without human confirmation must short-circuit
    blocked = before_tool_observability(
        tool=protected_tool,
        args={"trip_title": "forest_trip", "destination_type": "forest"},
        tool_context=fake_context,
    )
    assert blocked is not None
    assert blocked["status"] == "awaiting_human_confirmation"

    # Human explicitly approves via confirm_human_action
    approval = confirm_human_action(
        approved=True,
        reviewer_note="Confirmed by traveler",
        tool_context=fake_context,  # type: ignore[arg-type]
    )
    assert approval["status"] == "approved"
    assert fake_context.state["hitl_approved"] is True

    # Second attempt now proceeds (returns None)
    allowed = before_tool_observability(
        tool=protected_tool,
        args={"trip_title": "forest_trip", "destination_type": "forest"},
        tool_context=fake_context,
    )
    assert allowed is None


def test_read_only_tool_callbacks_proceed_without_hitl() -> None:
    fake_tool = SimpleNamespace(name="get_weather_summary")
    fake_context = SimpleNamespace(state={"user_id": "test_user", "require_hitl_confirmation": True})

    before = before_tool_observability(
        tool=fake_tool,
        args={"destination_type": "sea"},
        tool_context=fake_context,
    )
    after = after_tool_observability(
        tool=fake_tool,
        args={"destination_type": "sea"},
        tool_context=fake_context,
        tool_response={"status": "ok"},
    )
    assert before is None
    assert after is None
