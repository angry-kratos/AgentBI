# AgentBI API Architecture

This note freezes the current backend shape before more telemetry and BI work lands.

## Canonical runtime surface

Public package entrypoints:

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

Implementation source of truth:

- `agentbi/` is the ergonomic public facade
- `agent_bi/runtime.py` is the canonical runtime implementation
- `agent_bi/sdk/` is legacy compatibility surface and should not grow new behavior

## API module layout

`agent_bi/api/main.py` now assembles the app and includes routers only.

Route ownership:

- `routes/onboard.py`: onboarding and project registration
- `routes/ingest.py`: telemetry ingestion
- `routes/sessions.py`: session detail, spans, events, diagnosis, end-session
- `routes/analytics.py`: `/v1/stats` and `/v1/analytics`
- `routes/safety.py`: anomaly summaries
- `routes/diagnostics.py`: health summary
- `routes/spa.py`: frontend static assets and SPA fallback

Shared route helpers:

- `routes/common.py`: stale-session cleanup and datetime parsing

## Current storage model

Tables actively used by runtime or API:

- `projects`: onboarded or package-registered projects
- `sessions`: session lifecycle and coarse aggregates
- `spans`: raw span records
- `events`: raw event records
- `diagnosis_reports`: detector output snapshots
- `project_files`: scanned file index for onboarding

Current limitation:

- KPI and analytics endpoints still compute from raw session/span reads
- metrics rollup tables from the roadmap do not exist yet

## Frontend status

Active product UI path:

- `frontend/` is the primary dashboard codebase

Legacy path:

- `agent_bi/dashboard_old/` is retained only as historical fallback/reference and should not receive new feature work

## Non-negotiable product principles

- Local-first SQLite remains the default mode
- OTel is the internal backbone, not a requirement for local users
- Onboarding and connector generation remain a core differentiator
- Manual decorators are additive, not the primary setup path
