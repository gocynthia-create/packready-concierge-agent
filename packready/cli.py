"""Command-line interface for PackReady Concierge Agent with HITL confirmation support."""

from __future__ import annotations

import argparse
import asyncio
import json
import uuid

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from packready.agent import root_agent
from packready.config import get_settings
from packready.memory.session_guard import SessionContextGuard
from packready.memory.store import AsyncMemoryStore
from packready.observability import configure_logging, configure_tracing, log_event
from packready.tools.memory_tools import get_memory_store


async def run_agent_prompt(
    prompt: str,
    user_id: str,
    session_id: str | None = None,
    hitl_approved: bool = False,
) -> str:
    """Execute one turn of the PackReady ADK pipeline and flush async background writes."""
    settings = get_settings()
    logger = configure_logging(settings.log_level)
    tracer = configure_tracing()
    sid = session_id or f"session-{uuid.uuid4().hex[:8]}"

    session_service = InMemorySessionService()
    runner = Runner(agent=root_agent, app_name=settings.app_name, session_service=session_service)
    await session_service.create_session(
        app_name=settings.app_name,
        user_id=user_id,
        session_id=sid,
        state={
            "user_id": user_id,
            "hitl_approved": hitl_approved,
            "require_hitl_confirmation": settings.require_hitl_confirmation,
        },
    )

    user_message = types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
    final_chunks: list[str] = []

    with tracer.start_as_current_span("agent.run_trip_plan") as span:
        span.set_attribute("traveler.user_id", user_id)
        span.set_attribute("session.id", sid)
        span.set_attribute("hitl.approved", hitl_approved)
        log_event(
            logger,
            "agent_run_started",
            user_id=user_id,
            session_id=sid,
            hitl_approved=hitl_approved,
        )

        async for event in runner.run_async(
            user_id=user_id,
            session_id=sid,
            new_message=user_message,
        ):
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        final_chunks.append(part.text)

        await get_memory_store().flush_background_tasks()

        log_event(
            logger,
            "agent_run_completed",
            user_id=user_id,
            session_id=sid,
            response_chunks=len(final_chunks),
        )

    return final_chunks[-1] if final_chunks else "No response generated."


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="packready",
        description="PackReady Concierge Agent — verified packing checklists for forest, sea, or city trips.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    plan_cmd = sub.add_parser("plan", help="Generate a verified packing checklist for a booked trip.")
    plan_cmd.add_argument("--user", default="default_traveler", help="Traveler ID for memory lookup.")
    plan_cmd.add_argument("--type", required=True, choices=["forest", "sea", "city"], help="Destination type.")
    plan_cmd.add_argument("--location", default="Synthetic Destination", help="Trip location name.")
    plan_cmd.add_argument("--days", type=int, required=True, help="Trip duration in days (1-30).")
    plan_cmd.add_argument("--season", default="summer", choices=["spring", "summer", "autumn", "winter"])
    plan_cmd.add_argument("--luggage", default="carry_on", choices=["backpack", "carry_on", "checked"])
    plan_cmd.add_argument("--activities", nargs="*", default=[], help="Planned activities (e.g., hiking snorkeling).")
    plan_cmd.add_argument("--note", default="", help="Optional preference or constraint note.")
    plan_cmd.add_argument(
        "--auto-approve",
        action="store_true",
        help="Pre-approve HITL confirmation gates for file export and memory persistence.",
    )

    pref_cmd = sub.add_parser("prefs", help="View or set persistent traveler preferences.")
    pref_cmd.add_argument("--user", default="default_traveler")
    pref_cmd.add_argument("--set", nargs=2, metavar=("KEY", "VALUE"), help="Save a preference key/value pair.")

    hist_cmd = sub.add_parser("history", help="Show past trips stored in SQLite memory.")
    hist_cmd.add_argument("--user", default="default_traveler")
    hist_cmd.add_argument("--limit", type=int, default=5)

    chat_cmd = sub.add_parser("chat", help="Interactive multi-turn concierge session with HITL confirmation.")
    chat_cmd.add_argument("--user", default="default_traveler")

    return parser


async def _run_cli_async(args: argparse.Namespace) -> int:
    settings = get_settings()
    store = AsyncMemoryStore(settings.memory_db_path)

    if args.command == "prefs":
        if args.set:
            saved = await store.set_preference(args.user, args.set[0], args.set[1])
            print(json.dumps(saved, indent=2))
        else:
            print(json.dumps(await store.get_preferences(args.user), indent=2))
        return 0

    if args.command == "history":
        print(json.dumps(await store.get_past_trips(args.user, limit=args.limit), indent=2))
        return 0

    if args.command == "plan":
        activities_str = ", ".join(args.activities) if args.activities else "general sightseeing"
        prompt = (
            f"Plan a verified packing checklist for user '{args.user}'. "
            f"Booked trip: {args.days} days in a {args.type} destination ('{args.location}') "
            f"during {args.season}, using {args.luggage} luggage. "
            f"Planned activities: {activities_str}."
        )
        if args.note:
            prompt += f" Traveler note: {args.note}"
        output = await run_agent_prompt(prompt, user_id=args.user, hitl_approved=args.auto_approve)
        print(output)
        return 0

    if args.command == "chat":
        guard = SessionContextGuard(max_turns=settings.max_session_turns)
        session_id = f"chat-{uuid.uuid4().hex[:8]}"
        print("PackReady Concierge (type 'exit' to quit).")
        while True:
            try:
                user_input = input("\nYou: ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not user_input or user_input.lower() in {"exit", "quit"}:
                break
            guard.add_turn("user", user_input)
            contextual_prompt = f"{guard.render_context_block()}\n\nLatest request: {user_input}"
            approved = user_input.lower() in {"yes", "y", "approve", "confirm"}
            reply = await run_agent_prompt(
                contextual_prompt,
                user_id=args.user,
                session_id=session_id,
                hitl_approved=approved,
            )
            guard.add_turn("assistant", reply[:400])
            print(f"\nPackReady:\n{reply}")
        return 0

    return 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return asyncio.run(_run_cli_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
