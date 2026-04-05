# AgentBI Constitution

This document is the durable map of the repository.

The active product contract for AgentBI is now:

- runtime first
- local first
- onboarding optional
- compatibility surfaces kept thin

## Plain-English Summary

AgentBI is a local-first observability and BI tool for AI agent systems.

It does four things end to end:

1. instruments agent applications through `agentbi`
2. stores spans, events, and metrics locally in SQLite
3. exposes sessions, KPIs, analytics, and diagnostics through FastAPI
4. visualizes the results in the React dashboard

## Product Shape

AgentBI has three explicit integration modes.

### 1. Runtime-first

This is the default path and the main product story.

- `agentbi.init(...)`
- `agentbi.shutdown()`
- `agentbi run -- python ...`
- `agentbi ui`

### 2. High-fidelity manual instrumentation

Use manual decorators around orchestration boundaries:

- `@agentbi.agent`
- `@agentbi.workflow`
- `@agentbi.task`
- `@agentbi.operation`
- `@agentbi.tool`
- `@agentbi.trace`

### 3. Advanced onboarding

Use onboarding when you want AgentBI to scan an existing repo and generate a connector:

- `agentbi onboard --path ...`

This is valuable, but it is not the default entry path.

## Public API

The public Python surface is:

- `agentbi.init`
- `agentbi.shutdown`
- `agentbi.register_project`
- `agentbi.agent`
- `agentbi.task`
- `agentbi.workflow`
- `agentbi.operation`
- `agentbi.tool`
- `agentbi.trace`
- `agentbi.trace_agent`
- `agentbi.trace_tool`

New integrations should import from `agentbi`, not internal modules.

## End-to-End Flow

1. user code imports `agentbi`
2. `agentbi.init()` resolves project defaults and optional registration
3. auto-instrumentation patches supported SDKs when requested
4. manual decorators emit higher-level spans and events
5. the collector buffers and exports telemetry
6. the local SQLite exporter persists raw and aggregate records
7. FastAPI routes query the local database
8. the dashboard consumes those routes

## Core Principles

### Local-first is non-negotiable

The happy path should work on one machine with SQLite and no hosted dependency.

### Runtime before onboarding

The easiest way to get value should be `init()` or `run`, not code generation.

### BI matters as much as tracing

Sessions, TTFT, scorecards, KPIs, and diagnostics are part of the product identity.

### Manual instrumentation is additive

Auto-instrumentation should help, and decorators should make real systems legible.

### Legacy should not drive new design

Compatibility modules may remain, but new product work should not accumulate there.

## Current Source of Truth by Area

### Runtime

- `agentbi/__init__.py`: public facade
- `agentbi/sdk.py`: compatibility convenience re-export
- `agent_bi/runtime.py`: canonical runtime implementation
- `agent_bi/bootstrap_runner.py`: runtime bootstrap for `agentbi run`
- `agent_bi/cli.py`: public CLI

### Telemetry

- `agent_bi/telemetry/interceptor.py`: auto-instrumentation entrypoint
- `agent_bi/telemetry/hooks/custom.py`: manual decorators
- `agent_bi/telemetry/providers/`: provider-specific patches
- `agent_bi/telemetry/collector.py`: batching and export coordination
- `agent_bi/telemetry/exporters/local_sqlite.py`: default local exporter

### Backend

- `agent_bi/api/main.py`: FastAPI assembly
- `agent_bi/api/routes/`: route modules
- `agent_bi/api/models/database.py`: SQLModel schema and engine lifecycle
- `agent_bi/api/services/`: rollups, migrations, diagnostics helpers

### Frontend

- `frontend/`: active dashboard
- `frontend/src/App.jsx`: route tree
- `frontend/src/services/api.js`: client wrappers

### Onboarding

- `agent_bi/onboard/scanner.py`
- `agent_bi/onboard/analyzer.py`
- `agent_bi/onboard/connector_gen.py`

## Storage Defaults

- local SQLite path: `.agentbi/agentbi.db`
- dead-letter path: `.agentbi/dead_letters.jsonl`
- built frontend path: `frontend/dist`

## What Is Legacy

### `agent_bi/sdk/`

This is a compatibility layer for older imports. Keep it thin.

### Historical planning docs

Old planning material now lives in `docs/archive/`. It is context, not contract.

## What Was Removed

- `agent_bi/dashboard_old/` is no longer part of the repo
- old planning docs no longer live at the top level

## Reading Order for New Contributors

1. `README.md`
2. this file
3. `agent_bi/runtime.py`
4. `agent_bi/cli.py`
5. `agent_bi/telemetry/interceptor.py`
6. `agent_bi/telemetry/hooks/custom.py`
7. `agent_bi/telemetry/collector.py`
8. `agent_bi/telemetry/exporters/local_sqlite.py`
9. `agent_bi/api/main.py`
10. `frontend/src/App.jsx`
11. `docs/REAL_SYSTEMS.md`

## Update Rule

Update this file when:

- the public API changes
- runtime defaults change
- a major route or storage contract changes
- onboarding stops being optional or becomes deeper
- local-first defaults move
- a legacy layer is removed or reintroduced
