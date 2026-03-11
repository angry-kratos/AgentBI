# AgentBI v2 — Intelligent Agent Observability & BI Platform

> **The Master Plan**: A self-hosted, LLM-powered observability platform for multi-agent AI systems.  
> Anyone installs it, points it at their codebase, and the system auto-discovers their framework,  
> generates a non-intrusive connector, and starts capturing rich telemetry — all without manual  
> instrumentation and without eating their compute.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        USER'S MACHINE                               │
│                                                                     │
│  ┌──────────────┐     ┌──────────────────────┐                     │
│  │  User's       │     │  AgentBI Platform     │                    │
│  │  Multi-Agent  │────▶│                       │                    │
│  │  System       │     │  ┌─────────────────┐  │                   │
│  │  (CrewAI,     │     │  │ Onboard Engine  │  │  ◀── Ollama       │
│  │   AutoGPT,   │     │  │ (LLM Analyzer)  │  │      (qwen3.5)   │
│  │   LangGraph,  │     │  └────────┬────────┘  │                   │
│  │   custom)     │     │           │            │                   │
│  └──────────────┘     │  ┌────────▼────────┐  │                   │
│         ▲              │  │ Connector Gen   │  │                   │
│         │              │  │ (auto connector)│  │                   │
│         │              │  └────────┬────────┘  │                   │
│  ┌──────┴──────┐      │           │            │                   │
│  │ connector.py │◀─────┤  ┌────────▼────────┐  │                   │
│  │ (generated)  │      │  │ Telemetry Engine│  │                   │
│  └──────┬──────┘      │  │ (event listener)│  │                   │
│         │              │  └────────┬────────┘  │                   │
│         │              │           │            │                   │
│         └──────────────┤  ┌────────▼────────┐  │                   │
│                        │  │  SQLite DB +    │  │                   │
│                        │  │  Background     │  │                   │
│                        │  │  Workers        │  │                   │
│                        │  └────────┬────────┘  │                   │
│                        │           │            │                   │
│                        │  ┌────────▼────────┐  │                   │
│                        │  │  Dashboard      │  │  ◀── localhost    │
│                        │  │  (AgentOps-     │  │      :8000        │
│                        │  │   inspired)     │  │                   │
│                        │  └─────────────────┘  │                   │
│                        └───────────────────────┘                   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Phase 0: Foundation & Project Scaffold

> Establish the project structure, dependencies, and development environment.

### [x] Step 0.1 — Project Structure Reorganization
- Restructure `agent_bi_platform/` into clean layered architecture:
  ```
  agent_bi_platform/
  ├── agent_bi/
  │   ├── core/                  # Core models, enums, config
  │   │   ├── models.py          # Pydantic models (spans, sessions, events)
  │   │   ├── enums.py           # SpanType, EventType, FrameworkType enums
  │   │   └── config.py          # Global config (Ollama URL, DB path, etc.)
  │   ├── onboard/               # LLM-powered project onboarding
  │   │   ├── scanner.py         # Filesystem code scanner
  │   │   ├── analyzer.py        # LLM-based framework detection
  │   │   ├── connector_gen.py   # Auto connector.py generator
  │   │   └── templates/         # Connector templates per framework
  │   ├── telemetry/             # Non-intrusive event capture
  │   │   ├── interceptor.py     # Monkey-patch / event hook layer
  │   │   ├── collector.py       # Event aggregator + buffer
  │   │   ├── exporters.py       # Export to local DB
  │   │   └── providers/         # Per-provider patchers (openai, anthropic, ollama)
  │   ├── api/                   # FastAPI backend
  │   │   ├── main.py            # App factory + routes
  │   │   ├── routes/            # Route modules (onboard, sessions, spans, stats, diagnosis)
  │   │   ├── database.py        # Engine + session factory
  │   │   └── models/            # SQLModel DB records
  │   ├── intelligence/          # Async analysis workers
  │   │   ├── graph_builder.py   # DAG reconstruction
  │   │   ├── detectors/         # Anomaly detectors
  │   │   └── reporters.py       # Report generation
  │   └── dashboard/             # Frontend (served by FastAPI)
  │       ├── index.html
  │       ├── css/
  │       └── js/
  ├── tests/                     # Test suite
  ├── examples/                  # Example multi-agent systems for testing
  │   ├── crewai_example/
  │   ├── simple_agent/
  │   └── autogpt_connector/
  └── seed_data.py
  ```

### [x] Step 0.2 — Dependency Management
- Create `pyproject.toml` with proper dependency groups
- Core deps: `fastapi`, `uvicorn`, `sqlmodel`, `pydantic`, `requests`
- LLM deps: `openai` (for Ollama-compatible API)
- Dev deps: `pytest`, `httpx`

### [x] Step 0.3 — Configuration System
- Create `config.py` with environment-based config:
  - `OLLAMA_BASE_URL` (default: `http://localhost:11434/v1`)
  - `OLLAMA_MODEL` (default: `qwen3.5:4b`)
  - `DATABASE_URL` (default: `sqlite:///./agentbi.db`)
  - `DASHBOARD_PORT` (default: `8000`)
  - `MAX_FILE_SCAN_SIZE` (skip files > 500KB)
  - `TELEMETRY_BUFFER_SIZE`, `FLUSH_INTERVAL`

### [x] Step 0.4 — Database Schema v2
- Extend database with new tables:
  - `projects` — onboarded project metadata (path, framework, agents discovered, connector path)
  - `project_files` — scanned file index (path, role detected, hash for change detection)
  - `sessions` — execution sessions (linked to project)
  - `spans` — telemetry spans (keep current schema, add `project_id` FK)
  - `events` — raw events before span aggregation (LLM calls, tool invocations, messages)
  - `diagnosis_reports` — analysis results
  - `dag_snapshots` — precomputed graph snapshots

---

## Phase 1: Intelligent Project Onboarding

> The core differentiator: point at a codebase, and the system uses a local LLM to understand it.

### [x] Step 1.1 — Code Scanner (`scanner.py`)
- Build a filesystem walker that:
  - Accepts a project root path
  - Recursively finds all `.py` files (respecting `.gitignore`)
  - Skips `venv/`, `node_modules/`, `__pycache__/`, `.git/`
  - Reads files up to `MAX_FILE_SCAN_SIZE` (500KB default)
  - Extracts: imports, class definitions, function signatures, decorator usage
  - Returns a structured `ScanResult` with file metadata

### [x] Step 1.2 — Framework Detector (`analyzer.py`)
- Send scanned code summaries to the local LLM (Ollama qwen3.5) in batches
- Detection targets:
  - **Framework**: CrewAI, LangChain/LangGraph, AutoGen/AG2, OpenAI Agents SDK, Agno, custom
  - **LLM Provider**: OpenAI, Anthropic, Ollama, Azure, local models
  - **Agents**: Name, role, tools available, relationships
  - **Tools**: Functions decorated/registered as tools
  - **Communication Pattern**: Sequential, hierarchical, parallel, blackboard
- LLM prompt strategy:
  - First pass: Send import statements + class names → detect framework
  - Second pass: Send key agent/tool definitions → map agent topology
  - Third pass: Send entry point / orchestration code → understand flow
- Output: `ProjectAnalysis` object with all discovered metadata
- **Non-intervening**: All analysis happens on the LLM, not on the user's compute. The scanner is a one-time file read, no code is executed.

### [x] Step 1.3 — Connector Generator (`connector_gen.py`)
- Based on `ProjectAnalysis`, generate a framework-specific `connector.py` file:
  - **For CrewAI**: Patch `crew.kickoff()` and CrewAI's internal agent step methods
  - **For LangChain/LangGraph**: Use callback handlers (like AgentOps does)
  - **For OpenAI Agents SDK**: Use tracing/lifecycle hooks
  - **For custom/plain OpenAI**: Monkey-patch `openai.ChatCompletion.create`
  - **For AutoGPT**: Patch the block execution pipeline
- The generated connector must:
  - Import and initialize the AgentBI telemetry client
  - Hook into the right lifecycle points for the detected framework
  - Capture: LLM calls (model, tokens, latency), tool invocations, agent steps, errors
  - Be non-blocking (use buffered async dispatch)
  - Include clear comments explaining what each hook does
- Use **Jinja2 templates** per framework stored in `onboard/templates/`
- The connector is a standalone `.py` file placed in the user's project root

### [x] Step 1.4 — Onboard API Endpoint
- `POST /v1/onboard` — accepts `{"project_path": "/path/to/project"}`
- Orchestrates: scan → analyze → generate connector → save project to DB
- Returns: `ProjectAnalysis` + path to generated connector
- `GET /v1/projects` — list onboarded projects
- `GET /v1/projects/{id}` — project details (framework, agents, connector status)

### [x] Step 1.5 — Onboard Dashboard Page
- "New Project" wizard in the dashboard:
  - Step 1: User enters/browses to their project path
  - Step 2: System shows scanning progress (animated)
  - Step 3: LLM analysis results displayed — framework detected, agents discovered, architecture diagram
  - Step 4: Generated connector preview (syntax-highlighted code)
  - Step 5: "Activate" button — copies connector and shows integration instructions

### [x] Step 1.6 — CLI Fallback for Manual Onboarding
- If the LLM-generated connector fails (import errors, runtime crash), provide a CLI fallback:
  - `agentbi onboard --path /path/to/project --framework crewai`
  - `agentbi onboard --path /path/to/project --framework langchain`
  - `agentbi onboard --path /path/to/project --framework openai_agents`
  - `agentbi onboard --path /path/to/project --framework autogpt`
  - `agentbi onboard --path /path/to/project --framework custom`
- The CLI manually specifies the framework, bypasses LLM detection, and uses the template-based connector generator directly
- Also provide `agentbi onboard --interactive` to prompt the user through a step-by-step wizard:
  1. Enter project path
  2. Select framework from a list
  3. Select LLM provider (OpenAI / Anthropic / Ollama / custom)
  4. Optionally pick which agent files to instrument
  5. Generate and preview connector
- The dashboard onboard wizard should also show a "Manual Override" option if auto-detection seems wrong
- `agentbi validate-connector --path /path/to/connector.py` — dry-run import + sanity check

---

## Phase 2: Non-Intrusive Telemetry Engine

> Capture everything without touching their compute or slowing their agents.

### [x] Step 2.1 — Event Schema
- Define the canonical event types (extending AgentOps semantic conventions):
  ```
  LLM_REQUEST      — Before an LLM call (prompt, model, params)
  LLM_RESPONSE     — After an LLM call (response, tokens, latency, cost)
  TOOL_INVOCATION   — Tool/function called (name, args)
  TOOL_RESULT       — Tool returned (result, duration)
  AGENT_START       — Agent begins a step
  AGENT_END         — Agent finishes a step
  MESSAGE_SENT      — Inter-agent message
  MESSAGE_RECEIVED  — Inter-agent message received
  MEMORY_READ       — Agent reads from memory/context
  MEMORY_WRITE      — Agent writes to memory/context
  ERROR             — Exception or failure
  SESSION_START     — Session begins
  SESSION_END       — Session ends
  ```

### [x] Step 2.2 — Provider Interceptors (`telemetry/providers/`)
- **OpenAI Interceptor** (`openai_provider.py`):
  - Monkey-patch `openai.resources.chat.completions.Completions.create` and `acreate`
  - Capture: model, messages, temperature, tool definitions, response, tokens, latency
  - Calculate cost based on model pricing table
  - Non-blocking: capture happens in the call path but dispatch is async
- **Anthropic Interceptor** (`anthropic_provider.py`):
  - Patch `anthropic.Anthropic.messages.create`
  - Same capture pattern
- **Ollama Interceptor** (`ollama_provider.py`):
  - Patch Ollama-compatible OpenAI client calls
  - Handle the `base_url` detection for Ollama endpoints
- All interceptors must:
  - Wrap the original call transparently
  - Record timing precisely (start_time, end_time)
  - Never throw exceptions that break the user's code
  - Truncate large prompts/responses (configurable limit, e.g., first 2000 chars)
  - Hash full prompts for deduplication without storing the whole thing

### [x] Step 2.3 — Event Collector & Buffer (`collector.py`)
- Thread-safe event queue with configurable buffer size
- Background flush thread (like current `BackgroundDispatcher` but more robust):
  - Batch insert events to SQLite
  - Retry logic with exponential backoff
  - Dead-letter queue for failed batches (write to local JSON file)
  - Circuit breaker: if DB is down for > N seconds, drop events silently
- Configurable flush interval (default: 2 seconds)
- Graceful shutdown: flush all remaining events on `atexit`

### [x] Step 2.4 — Framework-Specific Hooks
- **CrewAI Hook**: Intercept `Crew.kickoff()`, `Agent.execute_task()`, `Task.execute()`
- **LangChain Hook**: Implement `BaseCallbackHandler` subclass
- **OpenAI Agents Hook**: Register lifecycle listeners
- **Generic Hook**: For custom code, provide `@agent_bi.trace` decorator

### [x] Step 2.5 — Token Counting & Cost Estimation
- Build a token counter module:
  - Use tiktoken for OpenAI models
  - Estimate for other providers by character count / 4 ratio
- Cost estimation table:
  - GPT-4: $30/$60 per 1M tokens
  - GPT-4o: $2.50/$10 per 1M tokens
  - Claude 3.5 Sonnet: $3/$15 per 1M tokens
  - Ollama/local: $0 (track tokens but no cost)
- Store per-span: `prompt_tokens`, `completion_tokens`, `total_tokens`, `estimated_cost_usd`

---

## Phase 3: Data Layer & Storage

> Efficient storage that handles high-volume spans without bloating.

### [x] Step 3.1 — Database Schema (SQLite → Postgres-ready)
- Tables:
  ```sql
  projects:       id, name, path, framework, llm_provider, agents_json, 
                  connector_path, created_at, last_scanned_at
  sessions:       id, project_id, start_time, end_time, status, tags, 
                  health_score, dag_snapshot, total_tokens, total_cost
  spans:          id, session_id, project_id, parent_span_id, span_type, 
                  start_time, end_time, duration_ms, attributes, 
                  prompt_tokens, completion_tokens, total_tokens, cost_usd
  events:         id, span_id, session_id, event_type, timestamp, data
  diagnosis_reports: id, session_id, created_at, findings, health_score
  ```

### [x] Step 3.2 — Indexing Strategy
- Indexes: `session_id`, `project_id`, `span_type`, `start_time`
- Composite: `(session_id, start_time)` for waterfall queries
- Composite: `(project_id, start_time)` for project-level timelines

### [x] Step 3.3 — Data Retention & Cleanup
- Configurable retention period (default: 30 days)
- Background job to purge old spans and compact SQLite
- Summary tables for long-term KPIs (daily aggregates)

---

## Phase 4: Session Management & DAG Builder

> Turn raw events into structured sessions and visual graphs.

### [x] Step 4.1 — Session Lifecycle
- Auto-detect session boundaries:
  - Explicit: `SESSION_START` / `SESSION_END` events
  - Implicit: Group spans by time proximity (> 60s gap = new session)
  - Framework-based: CrewAI `kickoff()` = session, LangChain `invoke()` = session
- Session aggregation:
  - Total duration, total tokens, total cost
  - Span count by type
  - Error count
  - Agent participation list

### [x] Step 4.2 — DAG Builder v2
- Keep the improved `GraphBuilder` but add:
  - **Layer assignment**: Compute proper hierarchical layers for clean rendering
  - **Cross-edge detection**: Identify data flow edges (output of tool → input of next LLM call)
  - **Clustering**: Group sequential spans by agent for cleaner visualization
  - **Summary nodes**: For sessions with 100+ spans, auto-collapse repetitive subtrees

### [x] Step 4.3 — Precomputed Snapshots
- After session ends, auto-trigger DAG build as a background task
- Store snapshot as JSON in `sessions.dag_snapshot` column
- Include layout positions so dashboard renders instantly

---

## Phase 5: Anomaly Detection & Diagnostics

> Deterministic detectors that find real problems with confidence scores.

### [x] Step 5.1 — Enhanced Detectors
- **Tool Thrash Loop** (already exists, harden):
  - Same tool > N times with identical args AND no state change between calls
  - Confidence: 0.95 if args match exactly, 0.7 if args are similar
- **Context Bloat**:
  - Prompt tokens growing > 1500 tokens per step
  - Detect approaching context window limits (warn at 80% of model max)
- **Evidence Mismatch**:
  - LLM claims an action ("I saved the file") but no corresponding tool/artifact span
- **Silent Failure**:
  - Agent step ends without producing output or calling any tool
  - LLM returns empty or minimal response repeatedly
- **Cost Spike**:
  - Single session cost > configurable threshold
  - Per-step cost anomaly (one step costs 10x the average)
- **Latency Anomaly**:
  - LLM response time > 3x the running average for that model

### [x] Step 5.2 — Diagnosis API
- `POST /v1/sessions/{id}/diagnose` — trigger async analysis
- `GET /v1/sessions/{id}/diagnosis` — retrieve results
- Report format: ranked findings with severity, confidence, affected nodes, suggested fixes

---

## Phase 6: Dashboard — Professional React SPA

> A professional, production-grade React application replicating the 'stitch' design system.
> It uses Tailwind CSS, Material Symbols, and provides a polished, modern observability UI.

### [ ] Step 6.1 — React App Initialization
- Scaffold a new React application using Vite (`npm create vite@latest frontend -- --template react`)
- Configure Tailwind CSS and copy over the custom theme settings (`#13a4ec` primary, `#101c22` dark background).
- Setup React Router for navigation between Overview, Projects, Sessions, and Onboard views.
- Configure FastAPI to mount the `frontend/dist` output for production serving.

### [ ] Step 6.2 — Core Layout & Design System
- Sidebar Navigation: Navigation links with Material Symbols, user profile, dark mode toggle.
- Header: Global search, notifications, export buttons.
- Reusable UI Components: `Card`, `Badge`, `Button`, `DataTable`, `Loader`.

### [ ] Step 6.3 — API Integration Layer
- Build a generic fetching utility or use `axios`/`fetch` to connect to the FastAPI endpoints (`/v1/stats`, `/v1/sessions`, etc.).
- Handle loading states, error boundaries, and global toast notifications.

### [ ] Step 6.4 — Overview & Projects Dashboards
- Overview Page: Build the KPI grids (Total Sessions, Token Usage, Cost, Latency), Chart.js/Recharts integration for Trends, and Live Feed sidebar based on the exact stitch `agent_systems_dashboard` HTML.
- Projects Page: Data table listing all onboarded projects and their deployment status.

### [ ] Step 6.5 — Session Trace Explorer
- Build the detailed view for an individual session.
- Left panel: A visual Waterfall Timeline or DAG renderer for trace spans.
- Right panel: The chronological Event Log styling showing inputs, outputs, anomalies, and JSON payloads.
- Integrate the Diagnosis warning cards based on the `safety_diagnostics_center` stitch designs.

### [ ] Step 6.6 — Onboarding Wizard
- Professional wizard UI for initiating project tracking.
- Form to enter project path and override frameworks.
- Success state showing generated connector and architecture summary.

---

## Phase 7: Real Multi-Agent Test Systems

> We need real agents to test with, not toy scripts.

### [x] Step 7.1 — Simple Research Agent (built-in example)
- A 3-agent system using OpenAI/Ollama:
  - **Planner Agent**: Receives user query, decides what info to gather
  - **Researcher Agent**: Has search/wiki tools, gathers data
  - **Writer Agent**: Synthesizes findings into final response
- Uses tool calling, multi-step reasoning, inter-agent messaging
- This is our primary integration test target

### [x] Step 7.2 — CrewAI Example
- A simple CrewAI crew with 2-3 agents
- Test the auto-onboarding flow end-to-end:
  1. Place crew code in a directory
  2. Hit "Onboard Project" in dashboard
  3. Verify framework detected as CrewAI
  4. Verify connector generated correctly
  5. Run the crew with connector active
  6. Verify telemetry appears in dashboard

### [x] Step 7.3 — AutoGPT Integration Test
- Use the AutoGPT platform already in the workspace
- Map its block execution model to our span model
- Target: capture block executions as spans, LLM calls within blocks as child spans

---

## Phase 8: Polish & Hardening

### [x] Step 8.1 — Error Handling
- Every API endpoint returns consistent error responses
- Connector generation never crashes user's system
- LLM calls (to Ollama) have timeout + retry + fallback to pattern matching

### [x] Step 8.2 — Performance Optimization
- Dashboard: virtualized table rendering for 1000+ sessions
- DAG viewer: LOD (level of detail) — zoom out shows clusters, zoom in shows individual nodes
- API: pagination on all list endpoints
- SQLite WAL mode for concurrent reads during writes

### [x] Step 8.3 — Documentation
- README.md with quickstart guide
- Architecture overview diagram
- API documentation (auto-generated by FastAPI /docs)
- "How to add a new framework" guide

---

## Verification Plan

### Automated Tests
1. **Scanner tests**: Point at known codebases, verify file discovery is correct
2. **Analyzer tests**: Feed known CrewAI/LangChain code to LLM, verify framework detection
3. **Connector tests**: Generate connector for each framework, verify it imports cleanly
4. **Telemetry tests**: Run the built-in example agent with connectors, verify events appear in DB
5. **DAG builder tests**: Feed intentionally broken traces, verify graceful recovery
6. **Detector tests**: Feed crafted anomalous data, verify correct threshold behavior

### Manual / Browser Tests
1. Full onboarding flow: scan → analyze → generate → activate → run → dashboard
2. Session drilldown: waterfall, DAG, event log, diagnosis — all rendering correctly
3. Apply to AutoGPT and verify real-world telemetry capture

---

## Implementation Order (suggested)

| Order | Phase | Why |
|-------|-------|-----|
| 1st   | Phase 0 | Foundation must come first |
| 2nd   | Phase 1 (Steps 1.1–1.3) | Core differentiator — the onboarding engine |
| 3rd   | Phase 2 (Steps 2.1–2.3) | Telemetry capture so we have real data |
| 4th   | Phase 7.1 | Built-in test agent so we can see data flow |
| 5th   | Phase 3 | Storage needs to handle the data |
| 6th   | Phase 4 | Sessions + DAG from real data |
| 7th   | Phase 6 (Steps 6.1–6.5) | Dashboard to see everything |
| 8th   | Phase 5 | Detectors on real data |
| 9th   | Phase 6 (Steps 6.6–6.7) | Advanced dashboard features |
| 10th  | Phase 7.2–7.3 | Framework-specific testing |
| 11th  | Phase 8 | Polish |
