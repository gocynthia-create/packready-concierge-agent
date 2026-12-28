# PackReady Concierge Agent

**Track:** Concierge Agents  
**Framework:** Google Agent Development Kit (`google-adk`) + Strategic Gemini Model Routing + Async SQLite (`aiosqlite`) + OpenTelemetry + Terraform IaC

PackReady is a synthetic AI Concierge Agent that helps travelers prepare for an **already-booked trip** in one of three environments—**`forest`**, **`sea`**, or **`city`**—by generating a **verified, weather-aware, weight-checked packing and pre-departure checklist**.

---

## Problem & Solution

- **Problem:** Even after flights and lodging are booked, travelers routinely forget environment-specific essentials (e.g., headlamp and tick repellent for the forest, reef-safe sunscreen and a dry bag for the sea, or a universal adapter for a city trip), exceed carry-on weight limits, or re-explain the same personal preferences on every trip.
- **Solution:** PackReady combines non-blocking async traveler memory, strict Pydantic-validated tools, strategic multi-model routing, a self-correcting **Draft → Audit → Revise** loop, and explicit **Human-in-the-Loop (HITL)** confirmation hooks before exporting files or saving trip history.

---

## Architecture

```mermaid
flowchart TD
    U[Traveler CLI / ADK Web UI] --> P[PackReadyPipeline - SequentialAgent]
    P --> R["1. ContextResearchAgent (Fast Model: gemini-2.5-flash)"]
    R -->|Async aiosqlite + Background Tasks| M[(AsyncMemoryStore: Preferences & Past Trips)]
    R --> W[get_weather_summary]
    R --> G[get_destination_essentials]
    R --> L[2. PackingVerificationLoop - LoopAgent max=2]
    L --> D["PackingDrafterAgent (Reasoning Model: gemini-2.5-pro)"]
    D --> C["PackingCriticAgent (Reasoning Model: gemini-2.5-pro)"]
    C --> LW[check_luggage_weight]
    C -->|Issues found| D
    C -->|Compliant: escalate=True| F["3. FinalizerAgent (Fast Model: gemini-2.5-flash)"]
    F --> H{HITL Confirmation Gate}
    H -->|Awaiting approval| U
    H -->|confirm_human_action approved=True| E[export_checklist_markdown]
    H -->|Background Task| M
    R -.->|Callbacks + PII Redaction| O[Observability: Scrubbed JSON Logs + OTel JSONL Traces]
    C -.->|Callbacks + PII Redaction| O
    F -.->|Callbacks + PII Redaction| O
```

---

## Evaluation Criteria Mapping

| Criterion | Implementation in This Repo |
| :--- | :--- |
| **1. Tool & Interface Design** | 9 ADK tools in `packready/tools/` validated with **strict Pydantic input & output schemas** (`extra="forbid"`, `PackingItem`, `WeatherQueryInput`, `DestinationEssentialsInput`, `LuggageWeightInput`, `ExportChecklistInput`, `TravelerPreferenceInput`, `CompletedTripInput` in `packready/models.py`), guided error responses, and both `packready/cli.py` + native `adk web` / `adk run` support. |
| **2. Context & Memory** | **Short-term:** ADK `InMemorySessionService` + `tool_context.state` + `SessionContextGuard` (`packready/memory/session_guard.py`) with rolling summarization. **Long-term:** Non-blocking **`AsyncMemoryStore` (`aiosqlite`)** (`packready/memory/store.py`) scheduling writes as background `asyncio.Task`s (`schedule_set_preference`, `schedule_record_trip`) so UI/agent rendering is never blocked by disk I/O. |
| **3. Orchestration & Logic** | Multi-agent ADK workflow in `packready/agent.py` with **strategic multi-model routing** (`ModelRouter` in `packready/routing.py` assigning `gemini-2.5-flash` to routine research/finalizer agents and `gemini-2.5-pro` to the drafter/critic reasoning loop), bounded `LoopAgent` self-correction (`max_iterations=2`), and **explicit Human-in-the-Loop (HITL) confirmation gates** (`before_tool_observability` + `confirm_human_action`) before file export or memory persistence. |
| **4. Observability & Tracing** | **PII & secret redaction pipeline** (`packready/observability/redaction.py`) scrubbing emails, phone numbers, SSNs, passport numbers, payment cards, and API keys across structured JSON logs (`logging_setup.py`), OpenTelemetry JSONL spans (`tracing.py`), ADK `before_tool_callback` / `after_tool_callback` hooks (`callbacks.py`), Markdown exports, and SQLite memory writes, plus synthetic evals (`evals/run_evals.py`). |
| **5. Infrastructure & CI/CD** | Non-root `Dockerfile`, **Terraform IaC** (`infra/terraform/main.tf`, `variables.tf`, `outputs.tf`, `terraform.tfvars.example`) provisioning Cloud Run v2, Artifact Registry, Secret Manager, and least-privilege IAM, offline `pytest` suite (`tests/`), and GitHub Actions CI (`.github/workflows/ci.yml`) running Ruff lint, `pytest`, synthetic evals, `terraform fmt -check` + `terraform validate`, and Docker build checks. |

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
# Save a standing traveler preference (async SQLite)
python -m packready.cli prefs --user alice --set default_luggage carry_on
python -m packready.cli prefs --user alice --set medical "contact lenses + solution"

# Generate a verified packing checklist (pauses at HITL gate unless --auto-approve is passed)
python -m packready.cli plan \
  --user alice \
  --type forest \
  --location "Pine Ridge Synthetic Park" \
  --days 3 \
  --season autumn \
  --luggage carry_on \
  --activities hiking \
  --auto-approve

# Inspect trip history stored in SQLite
python -m packready.cli history --user alice

# Or start an interactive multi-turn chat with HITL confirmation
python -m packready.cli chat --user alice
```

### 3. Run via Google ADK Web UI
```bash
adk web .
```
Select **`packready`** in the ADK Web UI dropdown to inspect live agent events, model routing, HITL gates, and tool calls.

### 4. Run Tests, Evals, Terraform Validation, and Docker
```bash
ruff check .
pytest -v
python -m evals.run_evals

# Validate Terraform IaC locally (no cloud credentials needed)
cd infra/terraform && terraform init -backend=false && terraform validate && cd ../..

# Build and run container
docker build -t packready-concierge-agent .
docker run --rm --env-file .env packready-concierge-agent plan --type sea --days 5 --season summer --luggage checked --activities snorkeling --auto-approve
```

---

## Security & Privacy Notice
This repository is a strictly synthetic educational project containing no real customer data, internal URLs, or credentials. All secrets are supplied via `.env` (gitignored) locally or Google Secret Manager in Terraform, and all logs, traces, exports, and persisted memory records pass through automated PII redaction.
