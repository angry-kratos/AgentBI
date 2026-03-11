# AgentBI Migration Guide

This guide covers the runtime changes introduced by the unified AgentBI v2 architecture.

## What changed

- `agentbi` is the canonical public namespace.
- `agent_bi/runtime.py` is the runtime source of truth.
- `agent_bi/sdk/` remains only for compatibility.
- OTel is now the internal telemetry backbone, but local SQLite remains the default storage path.
- Manual decorators and auto-instrumentation now share the same collector/export pipeline.

## Update imports

Prefer:

```python
import agentbi
```

Instead of reaching into internal modules like:

```python
from agent_bi.telemetry.interceptor import auto_instrument
from agent_bi.telemetry.collector import get_collector
```

## Update initialization

Old style:

```python
from agent_bi.telemetry.interceptor import auto_instrument

auto_instrument()
```

New style:

```python
import agentbi

agentbi.init(project_name="my-project", register=False, auto_instrument=True)
```

Always pair `init()` with `shutdown()`:

```python
try:
    run()
finally:
    agentbi.shutdown()
```

## Update manual tracing

Old style:

```python
from agent_bi.telemetry.hooks.custom import trace_agent, trace_tool
```

New style:

```python
import agentbi

@agentbi.agent(name="Planner")
def planner():
    ...

@agentbi.tool(name="search")
def search():
    ...
```

Backward-compatible aliases `agentbi.trace_agent` and `agentbi.trace_tool` still work, but new code should prefer the unified decorator family.

## Runtime config

The main runtime knobs now live behind `agent_bi.core.config.Config` and environment variables:

- `AGENTBI_API_URL`
- `DATABASE_URL`
- `AGENTBI_EXPORTER_LOCAL_ENABLED`
- `AGENTBI_EXPORTER_HTTP_ENABLED`
- `AGENTBI_OTEL_EXPORTER_OTLP_ENDPOINT`
- `RETENTION_DAYS`

## Release verification

Before shipping a refactor or release candidate:

```bash
agentbi verify-release
agentbi benchmark
```

That validates the public runtime, SQLite export path, API contracts, onboarding flow, and frontend build.
