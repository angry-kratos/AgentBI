# AgentBI Next Evolution Plan

Historical strategy note: this document captures longer-term direction and architecture intent. For the current OSS alpha, prefer `README.md`, `docs/CONSTITUTION.md`, and the live code as the primary sources of truth.

## Goal
Build AgentBI into a local-first, enterprise-ready BI and observability platform for AI agents:

- zero-setup onboarding for existing multi-agent codebases
- first-class tracing for agent, task, tool, workflow, memory, and message flows
- fast KPI dashboards backed by pre-aggregated metrics
- precise streaming latency telemetry, especially TTFT
- OpenTelemetry-native internals so data can stay local or export cleanly to Datadog, Grafana, Jaeger, or any OTLP backend

This plan is grounded in the current `agent_bi_platform` codebase and compared against the implementation patterns already present in `agentops`.

## Current System Snapshot

### What already exists
- `agent_bi/api/main.py` already provides a usable local API for onboarding, ingest, sessions, diagnostics, analytics, and dashboard serving.
- `agent_bi/onboard/*` already gives AgentBI a strong differentiator: scan a codebase, infer framework/provider, and generate a connector.
- `agent_bi/telemetry/providers/openai_provider.py` and `anthropic_provider.py` already patch basic LLM calls.
- `agent_bi/intelligence/graph_builder.py` and `detectors/core_rules.py` already turn traces into DAGs and anomaly findings.
- `frontend/` already exists, so the product is beyond the “idea stage”.

### Structural gaps in the current implementation
- There are two SDK paths: `agentbi/` and `agent_bi/sdk/`. They overlap but do not form one clean runtime.
- Telemetry is not OTel-native today. It is custom-span-first, with HTTP ingestion to local FastAPI.
- Streaming support is missing in the provider patchers. Current OpenAI/Anthropic capture is request/response level only.
- The ingest path is still mostly span-centric. `EventRecord` exists, but the collector payload and API are not using events as a first-class stream.
- Aggregated metrics are computed on read in API endpoints instead of maintained incrementally.
- Semantic conventions are still thin compared with `agentops`, especially around streaming, memory, workflow, OpenAI-specific metadata, and multimodal outputs.
- Manual instrumentation exists as `trace_agent` and `trace_tool`, but the API is not yet coherent enough to become the public “manual control” surface.

## What AgentOps Gets Right

Your five focus areas are valid. The `agentops` repo shows working patterns for all of them:

1. OTel backbone
- `agentops/agentops/sdk/core.py` uses `TracerProvider`, `MeterProvider`, OTLP exporters, processors, and resource attributes.
- This is the correct architectural direction if AgentBI wants local-first plus enterprise export.

2. TTFT and streaming telemetry
- `agentops/agentops/instrumentation/providers/openai/stream_wrapper.py` measures first token time, generation time, chunk count, and final usage.
- `agentops/agentops/instrumentation/providers/anthropic/stream_wrapper.py` wraps stream managers instead of only wrapping top-level request calls.

3. Meters
- `agentops/agentops/semconv/meters.py` defines stable metric names for agent runs, turns, token usage, and streaming latency.
- This is why fast KPI dashboards are possible without heavy SQL scans.

4. Hybrid instrumentation
- `agentops/agentops/sdk/decorators/factory.py` gives a single decorator factory for `@agent`, `@task`, `@workflow`, `@operation`, `@tool`, and `@trace`.
- This is the right model for manual control on top of auto instrumentation.

5. Rich semantic conventions
- `agentops/agentops/semconv/span_attributes.py` covers request, response, usage, streaming, OpenAI-specific fields, and agent-specific metadata.
- This is essential if AgentBI wants reliable detectors and a serious BI layer rather than a generic trace viewer.

## Hard Truth About AgentBI Today

AgentBI is promising, but it is not yet one coherent telemetry product. Right now it is:

- a strong onboarding concept
- a usable local API and dashboard
- a basic custom tracing pipeline
- an early detector layer

It is not yet:

- OTel-native
- metrics-native
- streaming-native
- semconv-complete
- SDK-coherent

The first step is not “add more features”. The first step is to unify the telemetry core so every future feature lands on stable primitives.

## Product Direction

### The right positioning
AgentBI should not become a clone of AgentOps.

It should become:
- the best local-first observability and BI runtime for AI agents
- the easiest platform to point at an existing codebase and start learning from it
- the most analysis-oriented agent telemetry product, not just a span collector

### Core differentiators to preserve
- LLM-powered project onboarding
- generated connectors for existing agent code
- self-hosted SQLite-first deployment
- DAG reconstruction and anomaly diagnostics
- strong multi-agent understanding instead of generic LLM request tracing only

## Recommended Target Architecture

### 1. OTel-native telemetry kernel
Create a new internal telemetry layer that owns:
- tracer provider
- meter provider
- semantic convention registry
- exporters
- context propagation
- span/event/metric creation

Proposed package shape:

```text
agent_bi/telemetry/
  core/
    otel.py
    tracer.py
    meter.py
    semconv.py
    context.py
  exporters/
    local_sqlite.py
    otlp.py
  providers/
    openai.py
    anthropic.py
    ollama.py
  decorators/
    agent.py
    task.py
    workflow.py
    operation.py
    tool.py
```

Key design rule:
- local SQLite export is the default exporter
- OTLP export is optional, not the primary runtime dependency

This preserves the local-first product while making enterprise export trivial.

### 2. Event-first ingestion model
Move from “send spans only” to “record spans, events, and metrics from one shared pipeline”.

Target ingest concepts:
- spans: durable units for agent/task/tool/LLM/workflow execution
- events: fine-grained facts like first token, tool requested, memory read, message delivered, error surfaced
- metrics: counters/histograms for fast dashboard reads

This matters because TTFT, chunk count, and anomaly triggers are often event-derived, not span-derived.

### 3. Pre-aggregated BI storage
Keep SQLite, but introduce dedicated summary tables.

Suggested new tables:
- `metric_points`
- `metric_rollups_minute`
- `metric_rollups_hour`
- `session_kpis`
- `agent_kpis`
- `model_kpis`
- `detector_hits`

Use these for:
- overview KPI cards
- trend charts
- model comparison
- agent performance scorecards
- anomaly rates

### 4. Hybrid instrumentation surface
Keep auto-discovery as the default.

Add a first-class public API:
- `@agent_bi.agent`
- `@agent_bi.task`
- `@agent_bi.workflow`
- `@agent_bi.operation`
- `@agent_bi.tool`
- `@agent_bi.trace`

This should sit on the same telemetry core as the auto-generated connectors, not a separate path.

### 5. Semantic convention registry
Create AgentBI semantic conventions aligned to OTel GenAI conventions and extend them only where necessary.

Priority attribute groups:
- request: model, temperature, max_tokens, stop_sequences, tool definitions, stream flag
- response: id, finish reason, stop reason, system fingerprint, usage
- streaming: TTFT, time to generate, chunk count, first tool-call token time
- workflow: agent name, task name, workflow id, communication pattern, memory type
- multimodal: image count, file count, audio duration
- safety/diagnostics: detector type, confidence, affected node ids

Rule:
- prefer OTel-compatible names first
- keep AgentBI-specific attributes only for genuinely product-specific semantics

## Gap Analysis Against Your Five Priorities

### 1. OTel Backbone
Current state:
- custom span objects in `agent_bi/core/models.py`
- custom collector in `agent_bi/telemetry/collector.py`
- custom HTTP ingest to `/v1/ingest`

Gap:
- no `TracerProvider`, `MeterProvider`, processors, or OTLP exporters

Plan:
- introduce OTel core without breaking the current local API
- make SQLite an exporter target
- keep the FastAPI app as a local query/UI layer, not the fundamental tracing runtime

### 2. TTFT and streaming support
Current state:
- `openai_provider.py` and `anthropic_provider.py` only wrap top-level create calls
- no stream wrapper logic
- no chunk count, first token timestamps, or streaming generation timing

Gap:
- AgentBI cannot yet answer the most important latency question in agent UX

Plan:
- add sync and async stream wrappers for OpenAI-compatible clients
- add Anthropic stream manager wrappers
- capture:
  - `gen_ai.streaming.time_to_first_token`
  - `gen_ai.streaming.time_to_generate`
  - `gen_ai.streaming.chunk_count`
  - first token event
  - stream-complete event
- feed TTFT into anomaly detectors and dashboard alerts

### 3. Aggregated metrics
Current state:
- `/v1/stats`, `/v1/analytics`, and `/v1/diagnostics/health` aggregate from sessions/spans at query time

Gap:
- this will become slow quickly as traces accumulate

Plan:
- add counters and histograms updated during ingestion
- build rollups for:
  - agent runs
  - agent turns
  - LLM calls
  - token usage by model/provider/agent
  - cost by model/provider/agent
  - TTFT and total generation latency distributions
  - detector hit counts

### 4. Hybrid instrumentation
Current state:
- `trace_agent` and `trace_tool` exist in `agent_bi/telemetry/hooks/custom.py`
- there is also a separate `agent_bi/sdk/client.py` manual decorator system

Gap:
- the public API is split and confusing

Plan:
- collapse to one public instrumentation surface
- preserve zero-setup auto-instrumentation
- expose decorators for explicit grouping and custom workflows
- make decorator spans semantically identical to auto-captured spans

### 5. Detail-oriented semantic conventions
Current state:
- good start on span types and attributes
- not enough semantic depth for high-fidelity BI

Gap:
- detectors and dashboards cannot become world-class without richer metadata

Plan:
- standardize high-value attributes first:
  - `gen_ai.request.stop_sequences`
  - `gen_ai.openai.system_fingerprint`
  - `workflow.memory_type`
  - `workflow.output.image_count`
  - `gen_ai.request.streaming`
  - `gen_ai.streaming.time_to_first_token`
  - `gen_ai.streaming.chunk_count`
  - `agent.role`
  - `agent.turn_index`
  - `tool.call.arguments_hash`

## Phased Execution Plan

## Phase 1: Consolidate the Core
Objective: remove internal duplication before new feature work.

Deliverables:
- choose one SDK entrypoint and deprecate the other
- unify `agentbi/` and `agent_bi/sdk/` behind one public API
- define the canonical telemetry runtime
- define canonical span kinds, event types, and metric names

Must-fix issues in this phase:
- duplicate SDK concepts
- custom telemetry path not aligned with future OTel migration
- events table not fully used as an event stream

Success criteria:
- one initialization path
- one context propagation strategy
- one instrumentation API

## Phase 2: Introduce the OTel Backbone
Objective: keep local behavior but move internals onto OTel primitives.

Deliverables:
- `TracerProvider` and `MeterProvider`
- local SQLite exporter
- optional OTLP exporter
- resource attributes for project, host, framework, provider, environment
- span processors for local rollups and detector hooks

Implementation note:
- do not rip out the dashboard/API first
- replace the producer side first, then adapt ingestion/storage

Success criteria:
- existing traces still appear locally
- the same traces can also be sent to an OTLP target

## Phase 3: Streaming and TTFT
Objective: make AgentBI excellent at agent latency analysis.

Deliverables:
- OpenAI stream wrappers for sync and async
- Anthropic stream manager wrappers
- Ollama/OpenAI-compatible stream detection
- TTFT, time-to-generate, chunk count, streaming token accumulation
- first-token and stream-complete events

Detector additions:
- TTFT regression detector
- slow-first-token detector by provider/model
- high chunk-count / low output detector

Dashboard additions:
- TTFT percentile cards
- provider/model TTFT leaderboard
- session-level streaming breakdown

Success criteria:
- AgentBI can show exactly when the model started producing output
- TTFT anomalies can be ranked and explained

## Phase 4: Metrics-Native BI Layer
Objective: make dashboards fast and useful at scale.

Deliverables:
- metric tables and rollups
- counters for runs, turns, tool calls, LLM calls, errors
- token/cost metrics by project, session, agent, model, provider
- latency histograms for TTFT and total generation time

Dashboard additions:
- fast KPI overview
- model cost efficiency
- agent productivity scorecards
- trend lines without full-span rescans

Success criteria:
- overview page reads from rollups, not raw span scans
- dashboards stay responsive with large trace histories

## Phase 5: Semantic Depth and Diagnostics
Objective: turn traces into BI-grade insights.

Deliverables:
- richer semconv coverage
- memory and message instrumentation
- multimodal output metadata
- detector inputs based on stable attributes instead of ad hoc parsing

Detector upgrades:
- latency anomalies with model-specific baselines
- context growth by agent turn
- evidence mismatch for claimed actions vs actual tool spans
- memory misuse or excessive memory churn
- cost spikes by workflow stage

Success criteria:
- detectors become more explainable
- dashboards can filter and group by real semantic fields

## Phase 6: Best-in-Class Multi-Agent UX
Objective: make the product feel purpose-built for agent teams.

Deliverables:
- session replay centered on agents, tasks, tools, and messages
- workflow graph + waterfall + event timeline in one drilldown
- per-agent BI panels
- root-cause suggestions based on detector outputs and semconv
- compare sessions across model/provider changes

High-value screens:
- Executive overview
- Session deep dive
- Agent scorecards
- Model performance and cost analysis
- Safety and anomaly center
- Project onboarding and connector validation

## Priority Order

1. Consolidate SDK and telemetry core
2. Introduce OTel tracer/meter backbone
3. Add streaming wrappers and TTFT
4. Add metrics tables and rollups
5. Expand semantic conventions
6. Upgrade detectors and dashboards

This order matters. If you do dashboards first, you will build UI on unstable data structures and rewrite it later.

## Concrete Engineering Tasks

### Workstream A: SDK and API cleanup
- merge the public SDK story around one package namespace
- keep `agentbi.init(...)` as the ergonomic public entrypoint
- route decorators through the same tracing backend used by provider auto-instrumentation
- define a stable config object for exporter mode, retention, sampling, and metric rollups

### Workstream B: OTel kernel
- create an internal tracer factory
- create an internal meter factory
- implement a local exporter that writes spans/events/metrics to SQLite
- implement an OTLP exporter toggle
- define resource attributes for project, framework, environment, and agent runtime

### Workstream C: Streaming instrumentation
- wrap OpenAI `chat.completions.create` for `stream=True`
- wrap OpenAI Responses API if you plan to support it
- wrap Anthropic stream context managers
- support Ollama through OpenAI-compatible wrappers and base URL detection
- write tests for:
  - first content token
  - first tool-call token
  - usage-only final chunk
  - async stream completion

### Workstream D: Metrics and storage
- create metrics schema
- increment counters at ingestion/export time
- backfill session-level KPI rows when a session ends
- add hourly rollups and optional daily compaction

### Workstream E: Semconv and detectors
- define `agent_bi/telemetry/core/semconv.py`
- map request/response/provider-specific fields consistently
- instrument memory, messaging, and workflow outputs
- update detectors to consume normalized semantic fields only

### Workstream F: Dashboard redesign
- make KPI pages consume rollup endpoints
- add TTFT-focused charts
- add model/provider comparisons
- add agent scorecards and workflow bottleneck views
- keep raw trace details available, but not as the only analysis interface

## Success Metrics For “Best Ever BI Platform”

You need explicit product targets, not only implementation tasks.

### Developer experience
- under 5 minutes from install to first visible trace
- under 10 minutes from codebase path to generated connector and running project
- one-line manual decorator usage for custom workflows

### Observability quality
- TTFT captured for all supported streaming providers
- token/cost attribution available per project, session, agent, model, and tool-invoking turn
- consistent parent-child relationships across auto and manual instrumentation

### BI performance
- overview dashboard loads from pre-aggregates in under 300 ms on local datasets
- session drilldown stays usable for 500+ spans
- trend charts do not require scanning the full spans table

### Diagnostics quality
- detectors operate on normalized semantic fields
- anomaly ranking uses severity plus confidence plus recurrence
- every finding links back to exact spans/events and explains why it triggered

## Risks To Manage

### Risk 1: copying AgentOps too literally
AgentBI should borrow the architecture, not the product boundaries. Your advantage is local-first onboarding plus agent BI.

### Risk 2: keeping duplicate internal paths
If both `agentbi/` and `agent_bi/sdk/` keep evolving, velocity will collapse.

### Risk 3: building UI on raw spans
Without metrics rollups, dashboard performance and product polish will stall.

### Risk 4: weak semantic normalization
If provider fields are stored inconsistently, detectors and BI queries become brittle.

## Recommended Immediate Next Sprint

Sprint objective: establish the telemetry foundation for everything else.

Ship these first:
- unify SDK entrypoint and deprecate duplicate path
- introduce internal OTel tracer/meter bootstrap
- define semconv registry v1
- add metrics schema and local exporter interfaces
- implement OpenAI streaming wrapper with TTFT and chunk count
- expose `@agent_bi.agent`, `@agent_bi.task`, `@agent_bi.workflow`, `@agent_bi.tool`

If this sprint lands cleanly, the rest of the roadmap becomes additive instead of chaotic.

## Final Recommendation

The best version of AgentBI is not “AgentOps but local”.

It is:
- AgentOps-grade telemetry internals
- better onboarding than anyone else
- deeper agent-specific BI than anyone else
- faster self-hosted analysis than cloud-first tools

That means the immediate mandate is clear:
- unify the core
- go OTel-native internally
- become streaming-first
- make metrics first-class
- deepen semantics aggressively

Everything else should follow from those decisions.
