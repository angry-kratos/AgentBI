# AgentBI Task Plan

Execution tracker note: this file mixes completed milestones and remaining follow-up work. It is useful for project memory, but public release behavior should be described from the current code and `README.md`.

This file converts the strategy in `AGENTBI_NEXT_EVOLUTION_PLAN.md` into a concrete execution flow.

Rules for execution:
- finish tasks in dependency order
- do not start UI-heavy work before telemetry contracts are stable
- every major task must end with tests or a verification note
- prefer additive migrations over hard rewrites
- preserve local-first behavior at every stage

Status legend:
- `[ ]` not started
- `[-]` in progress
- `[x]` done
- `[!]` blocked

---

## Phase 0: Alignment and Baseline
Goal: freeze the current system shape, define contracts, and avoid chaotic rewrites.

### 0.1 Baseline inventory
- [x] Document the current public entrypoints:
  - `agentbi.init`
  - `agentbi.shutdown`
  - `trace_agent`
  - `trace_tool`
  - API endpoints under `agent_bi/api/main.py`
- [x] Document the duplicate runtime paths:
  - `agentbi/`
  - `agent_bi/sdk/`
  - `agent_bi/telemetry/`
- [x] Document current DB tables and what writes to them.
- [x] Document current frontend pages and which endpoints each page uses.

Acceptance criteria:
- [x] one short architecture note exists in the repo or issue tracker
- all current public APIs are listed before refactor work starts

### 0.2 Define non-negotiable product principles
- [x] Confirm local-first SQLite remains the default mode.
- [x] Confirm OTel is an internal backbone, not a requirement for local users.
- [x] Confirm onboarding + connector generation remains a core differentiator.
- [x] Confirm manual decorators are additive, not the primary setup path.

Acceptance criteria:
- these principles are captured in code comments or docs near the new telemetry core

### 0.3 Freeze migration targets
- [x] Define the target public Python API.
- [ ] Define target telemetry concepts:
  - trace/session
  - span
  - event
  - metric
- [ ] Define the stable semantic naming strategy.
- [ ] Define what will be deprecated and what will be removed later.

Acceptance criteria:
- one migration checklist exists before code changes begin

Note:
- current repo state is ahead of the checklist in Phases 1 to 4
- `agent_bi/api/main.py` has been split into route modules under `agent_bi/api/routes/`
- `agent_bi/sdk/` is now explicitly documented as a compatibility surface, not a growth path

---

## Phase 1: Unify the SDK and Runtime
Goal: remove duplication and create one coherent runtime surface.

### 1.1 Choose the canonical public package path
- [x] Make `agentbi` the single public user-facing entrypoint.
- [x] Decide whether `agent_bi/sdk/*` becomes internal-only or is merged away.
- [x] Add a deprecation path for overlapping functions if needed.

Acceptance criteria:
- one canonical init path
- one canonical decorator path

### 1.2 Consolidate init and shutdown flow
- [x] Refactor initialization so only one runtime state manager exists.
- [x] Ensure project registration, collector startup, and auto-instrumentation are coordinated in one path.
- [x] Remove duplicated session state handling.
- [x] Ensure shutdown flushes spans, events, and metrics consistently.

Acceptance criteria:
- calling `agentbi.init()` initializes exactly one telemetry runtime
- calling shutdown once does not double-flush or double-close

### 1.3 Unify decorator model
- [x] Replace split manual tracing APIs with a single family:
  - `@agentbi.agent`
  - `@agentbi.task`
  - `@agentbi.workflow`
  - `@agentbi.operation`
  - `@agentbi.tool`
  - `@agentbi.trace`
- [x] Ensure decorator-created spans use the same context model as auto instrumentation.
- [x] Ensure parent-child links work across nested decorators.

Acceptance criteria:
- one decorator API surface
- nested manual traces produce correct hierarchies

### 1.4 Normalize runtime config
- [x] Create a single config object for:
  - API URL
  - DB URL
  - local exporter enablement
  - OTLP exporter enablement
  - buffer size
  - flush interval
  - retention
  - prompt truncation
- [x] Remove scattered env lookup patterns where possible.

Acceptance criteria:
- runtime config can be reasoned about from one place

### 1.5 Add tests for runtime unification
- [x] Test init idempotency.
- [x] Test shutdown idempotency.
- [x] Test decorator nesting.
- [x] Test auto-instrument + manual decorator coexistence.

Acceptance criteria:
- no duplicate collector/dispatcher creation during normal use

---

## Phase 2: Build the OTel Backbone
Goal: move AgentBI internals onto OTel primitives while preserving local behavior.

### 2.1 Create telemetry core package
- [x] Add `agent_bi/telemetry/core/otel.py`.
- [x] Add `agent_bi/telemetry/core/tracer.py`.
- [x] Add `agent_bi/telemetry/core/meter.py`.
- [x] Add `agent_bi/telemetry/core/context.py`.
- [x] Add `agent_bi/telemetry/core/semconv.py`.

Acceptance criteria:
- core telemetry objects are created from one internal module family

### 2.2 Create tracer provider bootstrap
- [x] Initialize an OTel `TracerProvider`.
- [x] Define resource attributes:
  - service name
  - project id
  - project name
  - framework
  - provider
  - environment
  - host/runtime metadata
- [x] Expose a helper to get a tracer for internal modules.

Acceptance criteria:
- spans are created through OTel, not custom-only span objects

### 2.3 Create meter provider bootstrap
- [x] Initialize an OTel `MeterProvider`.
- [x] Define counters and histograms for core BI dimensions.
- [x] Expose helpers for metric recording.

Acceptance criteria:
- internal code can record counters/histograms without touching storage logic directly

### 2.4 Implement exporter abstraction
- [x] Define exporter interfaces for:
  - spans
  - events
  - metrics
- [x] Add local SQLite exporter.
- [x] Add optional OTLP exporter.
- [x] Support running local-only or local+OTLP.

Acceptance criteria:
- local mode works without OTLP
- OTLP mode can be enabled without breaking local writes

### 2.5 Connect current runtime to OTel core
- [x] Route existing provider patches through the new tracer.
- [x] Route manual decorators through the new tracer.
- [x] Route collector logic through exporter abstractions.

Acceptance criteria:
- old behavior still works, but internal creation path is OTel-backed

### 2.6 Add tests for OTel core
- [x] Test tracer provider initialization once per process.
- [x] Test meter provider initialization once per process.
- [x] Test local exporter writes records successfully.
- [x] Test OTLP exporter can be toggled on/off cleanly.

Acceptance criteria:
- stable startup, stable shutdown, no duplicated providers

---

## Phase 3: Make Events First-Class
Goal: stop treating raw events as secondary.

### 3.1 Define canonical event taxonomy
- [x] Finalize event names for:
  - session start/end
  - agent start/end
  - task start/end
  - workflow start/end
  - operation start/end
  - LLM request/response
  - first token received
  - stream completed
  - tool invocation/result
  - memory read/write
  - message sent/received
  - error surfaced

Acceptance criteria:
- event names are stable and documented in code

### 3.2 Update event models
- [x] Expand event schema to carry normalized payload fields.
- [x] Add provider/model/agent/session context to events where appropriate.
- [x] Add event correlation helpers to tie events to parent spans.

Acceptance criteria:
- events are queryable and useful without ad hoc JSON guessing

### 3.3 Update collector/export pipeline
- [x] Make the collector queue spans, events, and metrics explicitly.
- [x] Ensure failed batches can be retried or dead-lettered locally.
- [x] Add structured logging for dropped telemetry.

Acceptance criteria:
- events and spans flow through the same controlled pipeline

### 3.4 Update ingest and storage path
- [x] Ensure events are stored during normal runtime, not just defined in schema.
- [x] Add APIs to query events efficiently by session and span.

Acceptance criteria:
- session detail views can rely on event data, not only span attributes

---

## Phase 4: Streaming and TTFT
Goal: make AgentBI excellent at latency analysis.

### 4.1 OpenAI sync streaming wrapper
- [x] Detect `stream=True` in OpenAI-compatible chat completions.
- [x] Wrap sync iterators.
- [x] Record:
  - first token timestamp
  - TTFT
  - generation duration
  - chunk count
  - final content preview
  - usage if present
- [x] Handle tool-call-first streams.
- [x] Handle usage-only final chunks.

Acceptance criteria:
- sync streaming traces include TTFT and chunk count

### 4.2 OpenAI async streaming wrapper
- [x] Wrap async iterators.
- [x] Mirror the sync metrics and events.
- [x] Ensure cleanup on async errors and cancellation.

Acceptance criteria:
- async streaming produces the same telemetry quality as sync streaming

### 4.3 Anthropic streaming wrapper
- [x] Wrap Anthropic stream managers.
- [x] Capture streaming token output growth.
- [x] Capture TTFT when the first text or tool-call delta arrives.
- [x] Capture final usage from the completed response snapshot if available.

Acceptance criteria:
- Anthropic stream sessions expose TTFT and completion timing

### 4.4 Ollama compatibility
- [x] Detect Ollama via OpenAI-compatible base URL.
- [x] Ensure streaming wrappers work for local Ollama responses.
- [x] Validate token and cost behavior for zero-cost local models.

Acceptance criteria:
- Ollama streams are first-class, not second-class OpenAI hacks

### 4.5 Streaming events and semconv
- [x] Emit first-token events.
- [x] Emit stream-complete events.
- [x] Store normalized streaming attributes in semconv.

Acceptance criteria:
- streaming analysis is possible from either spans or events

### 4.6 Streaming tests
- [x] Test first content token timing.
- [x] Test first tool-call token timing.
- [x] Test no-content error stream handling.
- [x] Test usage-only final chunk behavior.
- [x] Test sync and async completion cleanup.

Acceptance criteria:
- TTFT measurement is deterministic and test-covered

---

## Phase 5: Semantic Convention Registry
Goal: define rich, stable telemetry fields.

### 5.1 Create semconv module
- [x] Create semantic attribute constants for:
  - request
  - response
  - usage
  - streaming
  - workflow
  - agent
  - task
  - tool
  - memory
  - message
  - diagnostics

Acceptance criteria:
- no new important attribute names are invented ad hoc in provider code

### 5.2 Add request/response normalization
- [x] Normalize request model names.
- [x] Normalize stop sequences.
- [x] Normalize temperature/top_p/max_tokens.
- [x] Normalize streaming flags.
- [x] Normalize response id, finish reason, stop reason.
- [x] Normalize OpenAI system fingerprint.

Acceptance criteria:
- provider payloads map into one stable schema

### 5.3 Add workflow and agent semantics
- [-] Record workflow name/type.
- [x] Record agent name/role/turn index.
- [-] Record communication pattern.
- [-] Record memory type.
- [-] Record output modality summaries:
  - image count
  - file count
  - audio duration when applicable

Acceptance criteria:
- multi-agent BI filters can group by real workflow and agent semantics

### 5.4 Add tool semantics
- [x] Record tool name.
- [x] Record argument hash.
- [x] Record safe argument preview.
- [x] Record result preview.
- [x] Record tool success/failure status.

Acceptance criteria:
- tool thrash and evidence mismatch detectors can operate on normalized fields

### 5.5 Add tests for semconv stability
- [x] Test request attribute mapping across providers.
- [x] Test streaming attribute mapping.
- [x] Test workflow/tool/agent semantic fields.

Acceptance criteria:
- [x] semantic fields are stable and regression-tested

Note:
- provider instrumentation now routes through `agent_bi.telemetry.core.semconv`
- manual decorators emit normalized agent/tool semantics while preserving legacy fields
- workflow-specific deep semantics exist in semconv helpers but still need broader runtime instrumentation

---

## Phase 6: Metrics-Native BI Layer
Goal: stop computing all BI live from raw spans.

### 6.1 Design metrics schema
- [x] Add tables for:
  - `metric_points`
  - `metric_rollups_minute`
  - `metric_rollups_hour`
  - `session_kpis`
  - `agent_kpis`
  - `model_kpis`
  - `detector_hits`

Acceptance criteria:
- schema exists and is migration-safe

### 6.2 Define core metrics
- [x] Counters:
  - agent runs
  - agent turns
  - workflow runs
  - LLM calls
  - tool calls
  - errors
  - detector hits
- [x] Histograms:
  - TTFT
  - full generation time
  - tool duration
  - session duration
- [x] Usage metrics:
  - prompt tokens
  - completion tokens
  - total tokens
  - cost

Acceptance criteria:
- every dashboard KPI has a clear source metric

### 6.3 Record metrics during runtime
- [x] Increment counters at instrumentation time or export time.
- [x] Aggregate per-session KPIs when sessions close.
- [x] Aggregate per-agent and per-model KPIs continuously or in background jobs.

Acceptance criteria:
- KPI endpoints no longer depend on full raw scans

### 6.4 Build rollup jobs
- [x] Add minute and hour rollups.
- [ ] Add retention-safe compaction logic.
- [ ] Add backfill logic for existing data if needed.

Acceptance criteria:
- historical charts can read compact rollup tables

### 6.5 Update analytics endpoints
- [x] Refactor `/v1/stats`.
- [x] Refactor `/v1/analytics`.
- [ ] Refactor diagnostics health aggregation.
- [ ] Add dedicated KPI endpoints if current routes become overloaded.

Acceptance criteria:
- API responses are faster and simpler

### 6.6 Metrics tests
- [x] Test counter increments.
- [x] Test histogram writes.
- [x] Test session KPI rollup on end.
- [x] Test minute/hour rollup correctness.

Acceptance criteria:
- [x] BI numbers are deterministic and testable

Note:
- local SQLite exporter now persists `metric_points` and updates minute/hour rollups
- `session_kpis`, `agent_kpis`, and `model_kpis` are refreshed from exported spans/metrics
- `/v1/stats` and `/v1/analytics` now prefer aggregate tables where available
- detector-hit storage exists in schema but is not yet wired into diagnostics output

---

## Phase 7: Upgrade Storage and Collector Reliability
Goal: make the local runtime robust enough for serious use.

### 7.1 Collector hardening
- [x] Replace print-based error reporting with structured logging.
- [x] Add retry with bounded exponential backoff.
- [ ] Add dead-letter file output for failed telemetry batches.
- [x] Add circuit-breaker behavior for repeated exporter failures.

Acceptance criteria:
- [x] exporter failures do not crash user code
- [x] repeated failures are visible and bounded

### 7.2 SQLite performance improvements
- [x] Ensure WAL mode is enabled.
- [x] Add indexes for new metrics queries.
- [x] Review session/span/event indexes for expected access paths.
- [x] Add cleanup and compaction jobs.

Acceptance criteria:
- [x] read and write concurrency is stable for local use

### 7.3 Storage migrations
- [x] Introduce explicit migration flow for schema evolution.
- [x] Version schema changes.
- [x] Add migration tests on a populated sample DB.

Acceptance criteria:
- [x] users can upgrade without manual DB surgery

Note:
- dead-letter output already existed and remains active; collector hardening now adds circuit-breaker state on top
- `schema_migrations` now tracks applied versions and index/bootstrap migrations
- cleanup job now covers metrics/KPI tables and supports SQLite compaction

---

## Phase 8: Detector Upgrade Program
Goal: move from basic anomaly rules to BI-grade diagnostics.

### 8.1 Refactor detectors to consume normalized semantics
- [x] Remove detector dependence on inconsistent ad hoc attribute names.
- [x] Read from stable semconv fields only.

Acceptance criteria:
- detectors stay stable as provider implementations evolve

### 8.2 Add latency detectors
- [x] TTFT threshold detector.
- [x] model-baseline latency regression detector.
- [x] streaming anomaly detector for high chunk count with weak output.

Acceptance criteria:
- latency issues are surfaced clearly and ranked

### 8.3 Add cost detectors
- [x] session cost spike detector.
- [x] model outlier cost detector.
- [x] prompt inefficiency detector.

Acceptance criteria:
- users can identify where cost exploded and why

### 8.4 Add workflow and evidence detectors
- [x] evidence mismatch detector.
- [x] silent failure detector improvement.
- [x] tool thrash detector improvement using argument hashes.
- [x] memory churn detector.

Acceptance criteria:
- findings point to exact offending spans and events

### 8.5 Detector result storage
- [x] Write detector hits into `detector_hits`.
- [-] Connect detector metrics to dashboards.

Acceptance criteria:
- detector trends are measurable across projects and time

### 8.6 Detector tests
- [x] Build crafted traces for each detector.
- [x] Test confidence/severity ranking.
- [x] Test detector output schema stability.

Acceptance criteria:
- [x] detector behavior is reproducible and explainable

Note:
- diagnosis flow now persists durable `detector_hits` alongside `diagnosis_reports`
- safety and diagnostics routes prefer detector-hit storage when present
- dashboard-specific detector trend views are still pending

---

## Phase 9: Onboarding and Connector Improvement
Goal: keep AgentBI’s biggest differentiator ahead of everyone else.

### 9.1 Improve project scanner output
- [x] Add better classification of agents, tools, entrypoints, workflows, and memory files.
- [x] Add file hash tracking and incremental rescans.

Acceptance criteria:
- rescans can skip unchanged files

### 9.2 Improve analyzer output
- [x] Improve framework confidence scoring.
- [x] Add richer agent topology inference.
- [x] Infer workflow communication pattern more reliably.

Acceptance criteria:
- onboarding output is useful even before running the project

### 9.3 Improve generated connectors
- [x] Route generated connectors through the new unified runtime.
- [x] Generate clearer comments and activation instructions.
- [x] Support both auto and manual override cases cleanly.

Acceptance criteria:
- generated connectors use the same telemetry core as the SDK

### 9.4 Add connector validation
- [x] Validate generated connector imports.
- [x] Validate framework hooks exist before finalizing connector output.
- [x] Produce actionable diagnostics if connector generation fails.

Acceptance criteria:
- onboarding failures are explainable, not silent

### 9.5 Onboarding tests
- [x] Scan and onboard sample projects.
- [x] Generate connectors for supported frameworks.
- [x] Dry-run import generated connectors.

Acceptance criteria:
- [x] onboarding remains a strong, trustworthy feature during backend refactors

Note:
- onboarding now persists `project_files` with roles and hashes for incremental rescans
- route responses include `scan_summary` and `connector_validation`
- connector validation currently checks syntax, canonical runtime import, and `init_agentbi()` presence

---

## Phase 10: API Refactor for Stable Contracts
Goal: clean API boundaries after telemetry stabilization.

### 10.1 Split oversized API module
- [ ] Break `agent_bi/api/main.py` into route modules:
  - onboard
  - ingest
  - projects
  - sessions
  - analytics
  - diagnostics
  - safety

Acceptance criteria:
- [x] main app file becomes small and composable

### 10.2 Define response contracts
- [x] Normalize all major response payloads.
- [x] Add response models for key endpoints.
- [x] Remove inconsistent ad hoc dictionaries where practical.

Acceptance criteria:
- frontend consumers have stable shapes

### 10.3 Add pagination and filtering
- [x] Add pagination to sessions and events.
- [x] Add filtering for project, agent, model, provider, detector severity, time range.

Acceptance criteria:
- API remains usable on large histories

### 10.4 API tests
- [x] Add route tests for all core endpoints.
- [x] Add schema contract tests for frontend-critical responses.

Acceptance criteria:
- [x] frontend breakage risk is reduced

Note:
- response contracts now live in `agent_bi/api/models/contracts.py`
- session/span/event routes return pagination metadata while preserving existing top-level arrays
- filtering now covers project, agent, model, provider, status, tag, severity, and time windows where applicable

---

## Phase 11: Dashboard Upgrade
Goal: make the product feel like a serious BI platform, not just a trace browser.

### 11.1 Align frontend data sources with rollups
- [x] Move overview cards to KPI endpoints or rollup-backed endpoints.
- [x] Move trend charts to rollup-backed endpoints.
- [x] Keep raw span endpoints only for drilldown pages.

Acceptance criteria:
- overview page is fast and not span-scan bound

### 11.2 Add TTFT and streaming views
- [x] Add TTFT cards.
- [x] Add TTFT distribution charts.
- [x] Add provider/model streaming leaderboard.
- [x] Add session drilldown panels for stream events and chunk counts.

Acceptance criteria:
- latency analysis becomes a first-class experience

### 11.3 Add agent scorecards
- [x] Add per-agent metrics:
  - runs
  - average latency
  - average TTFT
  - token use
  - cost
  - anomaly rate
- [x] Add per-model comparison views.

Acceptance criteria:
- users can compare agent and model effectiveness directly

### 11.4 Improve session drilldown
- [-] Unify graph, waterfall, event timeline, and diagnostics.
- [x] Highlight problematic spans from detector findings.
- [-] Show message, memory, and tool relationships where available.

Acceptance criteria:
- one session view can explain what happened and why it went wrong

### 11.5 Dashboard tests
- [x] Add frontend tests for critical API integrations.
- [x] Add smoke tests for core pages.

Acceptance criteria:
- [x] UI regression risk is controlled

Note:
- dashboard and analytics pages now consume `/v1/kpis/overview`, `/v1/analytics/ttft`, `/v1/kpis/agents`, and `/v1/kpis/models`
- session drilldown now surfaces TTFT/chunk counts and flags spans referenced by detector findings
- frontend verification currently uses `vite build`; dedicated component test harness is still not present

---

## Phase 12: Performance, Hardening, and Release Readiness
Goal: make the platform production-worthy for real local and self-hosted users.

### 12.1 End-to-end sample scenarios
- [ ] Run `test_agent.py` through the full runtime.
- [ ] Run Ollama-based local streams with TTFT capture.
- [ ] Run at least one framework connector-generated project end-to-end.

Acceptance criteria:
- full pipeline works from instrumentation to dashboard

### 12.2 Performance tests
- [x] Benchmark collector under burst load.
- [x] Benchmark session list query with large histories.
- [x] Benchmark overview KPI endpoints on realistic data volumes.

Acceptance criteria:
- [x] key paths have measured, acceptable latency

### 12.3 Docs and migration docs
- [x] Update README quickstart.
- [x] Add migration guide for unified SDK/runtime.
- [x] Add docs for decorators and streaming telemetry.
- [x] Add docs for OTLP export mode.

Acceptance criteria:
- [x] users can adopt the new system without guessing

### 12.4 Release checklist
- [x] Verify tests pass.
- [ ] Verify schema migration path.
- [ ] Verify example projects run.
- [x] Verify dashboard build and API startup.
- [ ] Tag release milestone.

Acceptance criteria:
- release can be shipped with confidence

Note:
- added `agentbi verify-release` for local release-readiness checks covering registration, runtime export, API drilldowns, onboarding, and frontend build
- added `agentbi benchmark` for collector/query latency measurement on seeded local datasets
- refreshed examples and docs to use the canonical `agentbi` runtime instead of legacy internal setup
- external-runtime validation is still pending for real Ollama streams and framework-installed example projects

---

## Suggested Execution Order

### Sprint 1
- [ ] Phase 0
- [ ] Phase 1

### Sprint 2
- [ ] Phase 2
- [ ] Phase 3

### Sprint 3
- [ ] Phase 4
- [ ] Phase 5

### Sprint 4
- [ ] Phase 6
- [ ] Phase 7

### Sprint 5
- [ ] Phase 8
- [ ] Phase 9

### Sprint 6
- [ ] Phase 10
- [ ] Phase 11
- [ ] Phase 12

---

## Immediate Next Tasks
These are the next tasks that should be executed first, in order.

1. [x] Decide and codify the single canonical SDK/runtime entrypoint.
2. [x] Create the new internal OTel telemetry core package skeleton.
3. [x] Define `semconv.py` v1 with request/response/usage/streaming fields.
4. [x] Refactor init/shutdown to use one runtime state manager.
5. [x] Add the unified decorator API surface.
6. [x] Implement OpenAI sync streaming wrapper with TTFT.
7. [x] Implement OpenAI async streaming wrapper with TTFT.
8. [ ] Add metric schema and runtime counters for runs, turns, calls, tokens, and TTFT.

## Architecture Debt Cleanup Completed

- [x] Added architecture note in `agent_bi/api/ARCHITECTURE.md`
- [x] Split oversized API surface into route modules
- [x] Marked `agent_bi/sdk/` as compatibility-only in code comments/docs
- [ ] Remove or archive `agent_bi/dashboard_old/` after confirming no runtime dependency remains
- [x] Document frontend page-to-endpoint mapping

If these eight tasks land cleanly, AgentBI will stop being fragmented and start becoming a real platform.
