# AgentBI

[![CI](https://github.com/angry-kratos/AgentBI/actions/workflows/ci.yml/badge.svg)](https://github.com/angry-kratos/AgentBI/actions/workflows/ci.yml)
![License](https://img.shields.io/badge/license-MIT-green)

AgentBI records what an AI agent program does and keeps the record on your machine. It stores
workflows, agent steps, tool calls and model calls as a tree of spans in SQLite, and serves them
through a FastAPI API and a React dashboard.

The problem it solves: seeing which step of an agent was slow, failed or cost the most, without
sending prompts to a hosted service.

Status: alpha, for one person on one machine.

## Quickstart

Python 3.10 or newer (tested on 3.11). No model or API key is needed.

```bash
git clone https://github.com/angry-kratos/AgentBI.git
cd AgentBI
pip install -e ".[dev]" -c constraints.txt
python examples/quickstart.py
agentbi ui
```

Then open <http://127.0.0.1:8000/v1/sessions>. Shortened output from a run on 27 December 2026:

```json
{"sessions": [{"project_id": "quickstart", "status": "completed", "span_count": 3,
               "primary_agent": "SupportAgent",
               "start_time": "2026-12-27 17:31:20.977115",
               "end_time": "2026-12-27 17:31:21.028165"}]}
```

For the dashboard at <http://127.0.0.1:8000>, build it once and restart `agentbi ui`
(Node 20.19+ or 22.12+):

```bash
cd frontend
npm ci
npm run build
```

## Use it in your own code

```python
import agentbi

agentbi.init(project_name="my-agent-system", register=False)

@agentbi.tool(name="lookup")
def lookup(customer): ...

@agentbi.agent(name="SupportAgent")
def answer(question): ...

@agentbi.workflow(name="SupportWorkflow")
def run(question): ...

try:
    run("...")
finally:
    agentbi.shutdown()
```

`init` also patches the OpenAI client (sync, async, streaming), the synchronous Anthropic client and
LiteLLM when they are installed. Their calls are recorded under the function that made them, with
tokens, an estimated cost and, for streams, the time to first token.

To run a program without editing it: `agentbi run -- python main.py`.

## How it works

```mermaid
flowchart LR
    A[Your agent code] -->|decorators| C
    A -->|patched OpenAI, Anthropic, LiteLLM clients| C
    C[Collector: queue and background thread] --> E[SQLite exporter]
    C -.->|optional| H[HTTP exporter]
    E --> D[(.agentbi/agentbi.db)]
    H --> F
    D --> F[FastAPI: sessions, spans, KPIs, diagnostics]
    F --> R[React dashboard]
```

- A context variable holds the current span, so nested and async calls find their parent.
- Your code only puts records in a bounded queue. A background thread writes them every 2 seconds.
  If the queue is full, records are dropped with a warning. If a write keeps failing, the batch goes
  to `.agentbi/dead_letters.jsonl`.
- Rule-based detectors look for loops of tool calls, growing prompts, slow first tokens and similar
  patterns. They are heuristics; how often they are right has not been measured.

More detail: [docs/CONSTITUTION.md](docs/CONSTITUTION.md) and
[agent_bi/api/ARCHITECTURE.md](agent_bi/api/ARCHITECTURE.md).

## Limits

- **No login.** The API serves stored prompts to anyone who can reach the port. `agentbi ui` listens
  on 127.0.0.1 only; do not expose it.
- **Prompts are stored in plain text**, cut to 2,000 characters.
- **One process.** Spans are not linked across processes or services.
- **Tokens and cost per agent stay at zero** when an agent only calls a model through a client:
  the numbers are on the model-call span and are not added up to its agent yet.
- **Cost is an estimate** from a price table in `agent_bi/telemetry/counter.py`. Unknown models count
  as free. Streams without a usage field get a token estimate.
- **Every write recomputes the KPIs from all spans of the project**, so writes slow down as a project
  grows. Where this starts to hurt has not been measured.
- The async Anthropic client, Anthropic `create(stream=True)` and LiteLLM streams are not recorded
  correctly yet.
- The data folder sits next to the source checkout. Set `DATABASE_URL` to move it.
- The connector generator (`agentbi onboard`) is experimental.

## Tests

```bash
pytest
agentbi verify-release --skip-frontend
agentbi benchmark --sessions 250 --spans-per-session 8
```

The OpenAI tests use the real client against a small local server. The Anthropic tests use fakes.
CI runs the tests, the release check and the frontend build.

## Licence

MIT
