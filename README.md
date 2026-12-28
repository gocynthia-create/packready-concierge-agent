# PackReady Concierge Agent

**Track:** Concierge Agents  
**Framework:** Google Agent Development Kit (`google-adk`) + Gemini + OpenTelemetry + SQLite

PackReady is a synthetic AI Concierge Agent that helps travelers prepare for an **already-booked trip** in one of three environments—**`forest`**, **`sea`**, or **`city`**—by generating a **verified, weather-aware, weight-checked packing and pre-departure checklist**.

---

## Problem & Solution

- **Problem:** Even after flights and lodging are booked, travelers routinely forget environment-specific essentials (e.g., headlamp and tick repellent for the forest, reef-safe sunscreen and a dry bag for the sea, or a universal adapter for a city trip), exceed carry-on weight limits, or re-explain the same personal preferences on every trip.
- **Solution:** PackReady combines persistent traveler memory, deterministic weather and destination gear tools, and a self-correcting **Draft → Audit → Revise** multi-agent loop so every checklist is verified against luggage limits and safety/weather rules before export.

---

## Architecture

```mermaid
flowchart TD
    U[Traveler CLI / ADK Web UI] --> P[PackReadyPipeline - SequentialAgent]
    P --> R[1. ContextResearchAgent]
    R -->|SQLite| M[(MemoryStore: Preferences & Past Trips)]
    R --> W[get_weather_summary]
    R --> G[get_destination_essentials]
    R --> L[2. PackingVerificationLoop - LoopAgent max=2]
    L --> D[PackingDrafterAgent]
    D --> C[PackingCriticAgent]
    C --> LW[check_luggage_weight]
    C -->|Issues found| D
    C -->|Compliant: escalate=True| F[3. FinalizerAgent]
    F --> E[export_checklist_markdown]
    F --> M
    R -.->|Callbacks| O[Observability: JSON Logs + OpenTelemetry JSONL Traces]
    C -.->|Callbacks| O
    F -.->|Callbacks| O
```

---

## Evaluation Criteria Mapping

| Criterion | Implementation in This Repo |
| :--- | :--- |
| **1. Tool & Interface Design** | 8 typed ADK tools in `packready/tools/` (`get_weather_summary`, `get_destination_essentials`, `check_luggage_weight`, `export_checklist_markdown`, `get_traveler_profile`, `save_traveler_preference`, `record_completed_trip`, `approve_checklist`) with Pydantic schemas (`packready/models.py`), input validation, and both `packready/cli.py` + native `adk web` / `adk run` support. |
| **2. Context & Memory** | **Short-term:** ADK `InMemorySessionService` + `tool_context.state` + `SessionContextGuard` (`packready/memory/session_guard.py`) to keep multi-turn chats bounded. **Long-term:** SQLite `MemoryStore` (`packready/memory/store.py`) persisting traveler preferences and past trip summaries across runs. |
| **3. Orchestration & Logic** | Multi-agent ADK workflow in `packready/agent.py`: `SequentialAgent` (`PackReadyPipeline`) orchestrating `ContextResearchAgent` → `LoopAgent` (`PackingDrafterAgent` ↔ `PackingCriticAgent`, bounded by `max_iterations=2` with `approve_checklist` setting `tool_context.actions.escalate = True`) → `FinalizerAgent`. |
| **4. Observability & Tracing** | Structured JSON logging (`packready/observability/logging_setup.py`), OpenTelemetry tracing with JSONL span export (`packready/observability/tracing.py`), ADK `before_tool_callback` / `after_tool_callback` instrumentation (`packready/observability/callbacks.py`), and synthetic evaluation suite (`evals/run_evals.py`). |
| **5. Infrastructure & CI/CD** | Non-root `Dockerfile`, `pyproject.toml`, `.env.example`, offline `pytest` suite (`tests/`), and GitHub Actions workflow (`.github/workflows/ci.yml`) running Ruff linting, unit tests, synthetic evals, and Docker build verification on every push/PR. |

---

## Quickstart

### 1. Local Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
# Edit .env and set your personal GEMINI_API_KEY
```

### 2. Run via CLI
```bash
# Save a standing traveler preference (stored in SQLite)
python -m packready.cli prefs --user alice --set default_luggage carry_on
python -m packready.cli prefs --user alice --set medical "contact lenses + solution"

# Generate a verified packing checklist for a forest, sea, or city trip
python -m packready.cli plan \
  --user alice \
  --type forest \
  --location "Pine Ridge Synthetic Park" \
  --days 3 \
  --season autumn \
  --luggage carry_on \
  --activities hiking

# Inspect trip history stored in SQLite
python -m packready.cli history --user alice

# Or start an interactive multi-turn chat
python -m packready.cli chat --user alice
```

### 3. Run via Google ADK Web UI
```bash
adk web .
```
Select **`packready`** in the ADK Web UI dropdown to inspect live agent events, state transitions, and tool calls.

### 4. Run Tests, Evals, and Docker
```bash
ruff check .
pytest -v
python -m evals.run_evals
docker build -t packready-concierge-agent .
docker run --rm --env-file .env packready-concierge-agent plan --type sea --days 5 --season summer --luggage checked --activities snorkeling
```

---

## Sample Observability Output

**Structured JSON log (`stderr`):**
```json
{"timestamp": "2026-12-28T21:30:00+00:00", "level": "INFO", "logger": "packready", "message": "tool_call_completed", "tool_name": "check_luggage_weight", "status": "ok", "latency_ms": 1.42, "user_id": "alice"}
```

**OpenTelemetry span (`traces/packready_traces.jsonl`):**
```json
{"name": "tool.check_luggage_weight", "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736", "span_id": "00f067aa0ba902b7", "duration_ms": 1.45, "attributes": {"tool.name": "check_luggage_weight", "tool.status": "ok", "tool.latency_ms": 1.42, "traveler.user_id": "alice"}, "status": "UNSET"}
```

---

## Security & Privacy Notice
This repository is a strictly synthetic educational project containing no real customer data, internal URLs, or credentials. All secrets must be supplied at runtime via local `.env` (gitignored).
