"""Google ADK multi-agent orchestration with strategic model routing and HITL gates.

Architecture:
    root_agent (SequentialAgent: PackReadyPipeline)
      1. ContextResearchAgent (LlmAgent, tier='fast')
         - Loads traveler preferences & past trips asynchronously from SQLite memory
         - Schedules background persistence for newly stated traveler preferences
         - Fetches synthetic weather forecast & destination gear rules (forest | sea | city)
      2. PackingVerificationLoop (LoopAgent, max_iterations=2)
         a. PackingDrafterAgent (LlmAgent, tier='reasoning')
            - Builds or revises a categorized packing checklist with weights
         b. PackingCriticAgent (LlmAgent, tier='reasoning')
            - Runs check_luggage_weight() with strict PackingItem schemas
            - Audits weather/safety/preference compliance
            - Calls approve_checklist() to exit the loop once compliant
      3. FinalizerAgent (LlmAgent, tier='fast')
         - Checks Human-in-the-Loop (HITL) confirmation before exporting files or saving trip history
         - Exports the verified, PII-scrubbed Markdown checklist
         - Schedules non-blocking background trip persistence in SQLite
"""

from __future__ import annotations

from google.adk.agents import LlmAgent, LoopAgent, SequentialAgent

from packready.config import get_settings
from packready.observability.callbacks import (
    after_tool_observability,
    before_tool_observability,
)
from packready.routing import ModelRouter
from packready.tools import (
    approve_checklist,
    check_luggage_weight,
    confirm_human_action,
    export_checklist_markdown,
    get_destination_essentials,
    get_traveler_profile,
    get_weather_summary,
    record_completed_trip,
    save_traveler_preference,
)


def build_packready_agent(
    router: ModelRouter | None = None,
    max_loops: int | None = None,
) -> SequentialAgent:
    """Construct the PackReady multi-agent ADK pipeline with strategic model routing."""
    settings = get_settings()
    model_router = router or ModelRouter.from_settings(settings)
    loops = max_loops if max_loops is not None else settings.max_revision_loops

    fast_model = model_router.select_model("fast")
    reasoning_model = model_router.select_model("reasoning")

    context_research_agent = LlmAgent(
        name="ContextResearchAgent",
        model=fast_model,
        description="Loads async traveler memory, saves preferences, and gathers weather and destination rules.",
        instruction=(
            "You are the Context & Research specialist for PackReady, a trip packing concierge for "
            "already-booked trips in one of three environments: forest, sea, or city.\n"
            "Steps:\n"
            "1. Extract user_id (default 'default_traveler'), destination_type ('forest', 'sea', or 'city'), "
            "location, days, season, luggage_type ('backpack', 'carry_on', or 'checked'), and activities.\n"
            "2. Call get_traveler_profile(user_id) to recall standing preferences and past trips.\n"
            "3. If the user states a standing preference (e.g., 'I always travel carry-on' or 'I wear contact lenses'), "
            "call save_traveler_preference().\n"
            "4. Call get_weather_summary(destination_type, location, season).\n"
            "5. Call get_destination_essentials(destination_type, days, activities, rain_probability_pct, temp_min_c).\n"
            "6. Summarize the trip brief, traveler preferences, weather advisory, recommended baseline items, "
            "and pre-departure reminders clearly."
        ),
        tools=[
            get_traveler_profile,
            save_traveler_preference,
            get_weather_summary,
            get_destination_essentials,
        ],
        before_tool_callback=before_tool_observability,
        after_tool_callback=after_tool_observability,
        output_key="trip_research_brief",
    )

    packing_drafter_agent = LlmAgent(
        name="PackingDrafterAgent",
        model=reasoning_model,
        description="Drafts or revises a categorized packing checklist with per-item weight estimates.",
        instruction=(
            "You are the Packing Drafter for PackReady.\n"
            "Using the research brief below:\n{trip_research_brief}\n\n"
            "If prior critic feedback exists in the conversation, fix EVERY issue it raised "
            "(such as trimming non-essential heavy items to meet luggage weight limits or adding missing rain/safety gear).\n"
            "Produce a clear, categorized packing list (clothing, gear, safety, toiletries, tech, documents) "
            "where every item includes: name, category, quantity, unit_weight_grams, essential (true/false), and brief reason."
        ),
        output_key="draft_checklist",
    )

    packing_critic_agent = LlmAgent(
        name="PackingCriticAgent",
        model=reasoning_model,
        description="Audits luggage weight limits and weather/safety coverage; approves or requests revisions.",
        instruction=(
            "You are the Packing Quality & Safety Auditor for PackReady.\n"
            "Review the trip research brief:\n{trip_research_brief}\n\n"
            "Review the current draft checklist:\n{draft_checklist}\n\n"
            "Steps:\n"
            "1. Call check_luggage_weight(items, luggage_type) with all items formatted as PackingItem objects.\n"
            "2. Audit for destination and weather gaps:\n"
            "   - Forest: must include headlamp, insect/tick repellent, first-aid kit, offline map.\n"
            "   - Sea: must include reef-safe sunscreen, swimwear, dry bag.\n"
            "   - City: must include comfortable walking shoes, power bank, universal adapter.\n"
            "   - Rain >= 40%: must include rain jacket (forest/sea) or compact umbrella (city).\n"
            "   - All traveler preferences from memory must be respected.\n"
            "3. If the checklist is WITHIN the luggage weight limit AND has zero safety/weather/preference gaps, "
            "call approve_checklist(summary, total_weight_kg) to finalize and exit the loop.\n"
            "4. Otherwise, DO NOT call approve_checklist; list the exact items to add, remove, or lighten."
        ),
        tools=[check_luggage_weight, approve_checklist],
        before_tool_callback=before_tool_observability,
        after_tool_callback=after_tool_observability,
        output_key="critic_review",
    )

    verification_loop = LoopAgent(
        name="PackingVerificationLoop",
        description="Iteratively drafts and audits the packing list until weight and safety checks pass.",
        sub_agents=[packing_drafter_agent, packing_critic_agent],
        max_iterations=loops,
    )

    finalizer_agent = LlmAgent(
        name="FinalizerAgent",
        model=fast_model,
        description="Respects HITL confirmation gates, exports Markdown checklist, and records trip history.",
        instruction=(
            "You are the PackReady Concierge presenting the verified packing plan to the traveler.\n"
            "Research brief:\n{trip_research_brief}\n\n"
            "Verified checklist:\n{draft_checklist}\n\n"
            "Audit result:\n{critic_review}\n\n"
            "Steps:\n"
            "1. Format a clean Markdown checklist with checkboxes (`- [ ] Item (qty, weight)`), "
            "grouped by category, plus a Weather Advisory, Luggage Weight Summary, and Pre-Departure Reminders.\n"
            "2. Attempt to call export_checklist_markdown(trip_title, destination_type, markdown_content) "
            "and record_completed_trip(user_id, destination_type, location, days, luggage_type, key_items, notes).\n"
            "3. If either tool returns status='awaiting_human_confirmation', DO NOT fabricate success. "
            "Present the full checklist to the traveler and explicitly ask for confirmation before exporting/saving "
            "(once confirmed, confirm_human_action(approved=True) unlocks the write tools).\n"
            "4. Otherwise return the complete Markdown checklist and the exported file path."
        ),
        tools=[confirm_human_action, export_checklist_markdown, record_completed_trip],
        before_tool_callback=before_tool_observability,
        after_tool_callback=after_tool_observability,
        output_key="final_checklist",
    )

    return SequentialAgent(
        name="PackReadyPipeline",
        description="End-to-end trip packing concierge pipeline with strategic model routing, async memory, HITL gates, and OTel tracing.",
        sub_agents=[context_research_agent, verification_loop, finalizer_agent],
    )


root_agent = build_packready_agent()
