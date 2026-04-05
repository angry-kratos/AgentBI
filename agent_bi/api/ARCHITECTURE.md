# AgentBI API Architecture

This note describes the active backend shape for the runtime-first alpha.

## Product contract

- `agentbi` is the public integration surface
- `agent_bi/runtime.py` is the canonical runtime implementation
- `agent_bi/cli.py` exposes the runtime-first local commands
- onboarding is supported, but it is not the default entry path

## API assembly

`agent_bi/api/main.py` builds the FastAPI app and includes the route modules.

### Route ownership

- `routes/onboard.py`: onboarding and project registration
- `routes/ingest.py`: telemetry ingestion
- `routes/sessions.py`: sessions, spans, events, diagnosis, end-session
- `routes/analytics.py`: KPIs, analytics, TTFT, agent scorecards, model scorecards
- `routes/safety.py`: anomaly summaries
- `routes/diagnostics.py`: health summary
- `routes/spa.py`: built dashboard assets and SPA fallback

## Storage model

Tables actively used by the runtime or dashboard include:

- `projects`
- `sessions`
- `spans`
- `events`
- `diagnosis_reports`
- `project_files`
- `metric_points`
- `metric_rollups_minute`
- `metric_rollups_hour`
- `session_kpis`
- `agent_kpis`
- `model_kpis`
- `detector_hits`

## Local-first assumptions

- SQLite is the default durable store
- the default database lives under `.agentbi/`
- the API serves `frontend/dist` when that build exists
- the API still runs without the SPA build and returns a helpful root message

## Current alpha caveats

- some analytics still mix raw and aggregate reads
- onboarding quality is still best-effort on unusual codebases
- cross-process trace propagation is still limited
