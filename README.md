# AgentBI

AgentBI is a local-first observability and BI platform for agentic systems. It combines a canonical Python runtime, OTel-backed telemetry internals, SQLite-first storage, onboarding for existing codebases, and a dashboard for session drilldown, KPI analysis, TTFT, and detector-backed diagnostics.

## Current architecture

- `agentbi/` is the public SDK facade
- `agent_bi/runtime.py` is the canonical runtime entrypoint
- `agent_bi/sdk/` is compatibility-only and should not gain new runtime features
- `agent_bi/telemetry/core/` owns the OTel tracer, meter, context, and semconv helpers
- `frontend/` is the active dashboard
- `agent_bi/dashboard_old/` is legacy fallback/reference only

See [agent_bi/api/ARCHITECTURE.md](agent_bi/api/ARCHITECTURE.md) for the backend module layout and storage contracts.

## Quickstart

1. Install the package and dev dependencies:

```bash
pip install -e .[dev]
```

2. Start the local API:

```bash
uvicorn agent_bi.api.main:app --reload
```

3. Instrument your agent code with the canonical facade:

```python
import agentbi

agentbi.init(project_name="my-agent-system", register=False, auto_instrument=True)

@agentbi.workflow(name="SupportWorkflow")
def run():
    return "ok"

try:
    run()
finally:
    agentbi.shutdown()
```

4. Build the dashboard when needed:

```bash
cd frontend
npm install
npm run build
```

## Manual instrumentation

AgentBI keeps manual decorators additive to auto-instrumentation:

- `@agentbi.agent`
- `@agentbi.task`
- `@agentbi.workflow`
- `@agentbi.operation`
- `@agentbi.tool`
- `@agentbi.trace`

Legacy aliases `agentbi.trace_agent` and `agentbi.trace_tool` remain available.

## Onboarding existing projects

Point AgentBI at an existing repository to scan files, infer framework/provider details, and generate an `agentbi_connector.py`:

```bash
agentbi onboard --path path/to/project
```

## Release verification

Phase 12 adds a local release-readiness path you can run before shipping:

```bash
agentbi verify-release
agentbi benchmark --sessions 250 --spans-per-session 8
```

`verify-release` checks project registration, runtime export to SQLite, API drilldowns, onboarding, and the frontend build when dependencies are installed. `benchmark` seeds a representative local dataset and measures the main read paths.

## Additional docs

- [AGENTBI_NEXT_EVOLUTION_PLAN.md](AGENTBI_NEXT_EVOLUTION_PLAN.md)
- [TASK.md](TASK.md)
- [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md)
- [frontend/README.md](frontend/README.md)
