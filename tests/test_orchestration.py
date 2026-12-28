"""Unit tests for ADK multi-agent orchestration, loop escalation, and callbacks."""

from __future__ import annotations

from types import SimpleNamespace

from google.adk.agents import LoopAgent, SequentialAgent

from packready.agent import build_packready_agent
from packready.observability.callbacks import after_tool_observability, before_tool_observability
from packready.tools.loop_control import approve_checklist


def test_adk_pipeline_structure() -> None:
    pipeline = build_packready_agent(model_name="gemini-2.5-flash", max_loops=2)
    assert isinstance(pipeline, SequentialAgent)
    assert [a.name for a in pipeline.sub_agents] == [
        "ContextResearchAgent",
        "PackingVerificationLoop",
        "FinalizerAgent",
    ]

    loop_agent = pipeline.sub_agents[1]
    assert isinstance(loop_agent, LoopAgent)
    assert loop_agent.max_iterations == 2
    assert [a.name for a in loop_agent.sub_agents] == [
        "PackingDrafterAgent",
        "PackingCriticAgent",
    ]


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


def test_tool_observability_callbacks_return_none() -> None:
    fake_tool = SimpleNamespace(name="get_weather_summary")
    fake_context = SimpleNamespace(state={"user_id": "test_user"})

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
