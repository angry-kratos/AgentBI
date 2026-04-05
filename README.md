# AgentBI

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

AgentBI is a local-first alpha for observability and BI for AI agent systems.

It is built around one simple idea: you should be able to instrument an agent app, keep the data on your machine, and inspect sessions, TTFT, KPIs, diagnostics, and drilldowns without needing a hosted platform.

## What AgentBI Is Best At

- low-friction runtime setup with `agentbi.init(...)` or `agentbi run -- ...`
- local SQLite-backed telemetry by default
- manual tracing for orchestrators, agents, tools, and workflows
- session drilldown, analytics, diagnostics, and KPI views in a local dashboard
- onboarding existing repos when you want a generated connector as a starting point

## Alpha Status

AgentBI is an open-source alpha. It is strong enough for local experimentation, internal evaluation, demos, and early real-system integrations.

### Supported now

- `agentbi.init(...)`
- `agentbi.run -- ...`
- manual decorators: `agent`, `workflow`, `task`, `operation`, `tool`, `trace`
- OpenAI-compatible auto-instrumentation
- Anthropic auto-instrumentation
- SQLite-first local persistence
- FastAPI APIs for sessions, spans, events, analytics, diagnostics, and onboarding
- React dashboard served from the local API when `frontend/dist` exists

### Best-effort or partial

- onboarding and generated connectors on complex repos
- Ollama through OpenAI-compatible paths
- framework-heavy multi-agent systems without a few manual decorators
- end-to-end trace propagation across multiple processes or services

### Not the promise of this alpha

- enterprise-ready production guarantees
- hosted SaaS workflows
- broad provider coverage across every framework and SDK
- multi-tenant auth, billing, or enterprise controls

## Quickstart

### 1. Install

```bash
pip install -e .[dev]
```

### 2. Start the local UI/API

```bash
agentbi ui
```

### 3. Instrument code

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

### 4. Or run an existing Python entrypoint

```bash
agentbi run -- python main.py
```

### 5. Build the dashboard when needed

```bash
cd frontend
npm install
npm run build
```

Recommended Node.js version for the current Vite toolchain: `20.19+` or `22.12+`.

## The Three Integration Modes

### 1. Runtime-first

Use this first.

- `agentbi.init(...)`
- `agentbi run -- python ...`

This is the fastest path to value and the default story for the project.

### 2. High-fidelity manual instrumentation

Use decorators when you want meaningful business and orchestration boundaries:

- `@agentbi.agent`
- `@agentbi.workflow`
- `@agentbi.task`
- `@agentbi.operation`
- `@agentbi.tool`
- `@agentbi.trace`

### 3. Advanced onboarding

Use onboarding when you want AgentBI to scan a codebase and generate a connector:

```bash
agentbi onboard --path path/to/project
```

This is powerful, but it is not the recommended first step for new users.

## Public Commands

```bash
agentbi --help
agentbi ui --help
agentbi run --help
agentbi onboard --help
agentbi reset-local-data --include-projects -y
agentbi verify-release
agentbi benchmark --sessions 250 --spans-per-session 8
pytest -q
```

## Local-First Defaults

- telemetry is stored in `.agentbi/agentbi.db` by default
- dead-letter payloads live under `.agentbi/`
- the FastAPI app serves the built SPA from `frontend/dist`
- no cloud account is required for the happy path
- local data can be wiped with `agentbi reset-local-data`

## Supported Matrix

### Auto-instrumented paths

- OpenAI-compatible SDKs: supported
- Anthropic SDKs: supported

### Manual instrumentation paths

- orchestrators and workflows: supported
- custom tool boundaries: supported
- multi-agent systems with manual decorators: supported

### Advanced onboarding paths

- codebase scan: supported
- generated connectors: alpha / best-effort

## Real Systems

See [docs/REAL_SYSTEMS.md](docs/REAL_SYSTEMS.md) for the practical guidance on using AgentBI with real apps and multi-agent systems.

## Validation for Shipping

The current alpha release gate is:

- `pytest -q`
- `agentbi verify-release`
- `npm run build` in `frontend`

## Repo Map

- `agentbi/`: public runtime facade
- `agent_bi/runtime.py`: canonical runtime
- `agent_bi/cli.py`: runtime-first CLI
- `agent_bi/telemetry/`: instrumentation and exporters
- `agent_bi/api/`: FastAPI backend
- `frontend/`: active dashboard
- `docs/archive/`: historical planning docs kept for context only

## Docs

- [CONSTITUTION.md](CONSTITUTION.md)
- [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md)
- [ROADMAP.md](ROADMAP.md)
- [DEMO.md](DEMO.md)
- [docs/REAL_SYSTEMS.md](docs/REAL_SYSTEMS.md)
- [agent_bi/api/ARCHITECTURE.md](agent_bi/api/ARCHITECTURE.md)
- [frontend/README.md](frontend/README.md)
- [frontend/API_SURFACE.md](frontend/API_SURFACE.md)
