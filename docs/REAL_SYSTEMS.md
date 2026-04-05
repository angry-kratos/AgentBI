# AgentBI on Real Systems

AgentBI is designed to be useful before you commit to a deep integration. The practical integration model is:

1. start with `agentbi.init(...)` or `agentbi run -- ...`
2. rely on auto-instrumentation for supported SDKs
3. add manual decorators around orchestrators, tools, and workflow boundaries
4. use onboarding only when you want generated connector help

## Integration Modes

### 1. Runtime-first

Best for direct SDK apps and most new projects.

```python
import agentbi

agentbi.init(project_name="my-system", register=False, auto_instrument=True)
```

This path works best with:

- OpenAI-compatible SDKs
- Anthropic SDKs
- apps where you control the main entrypoint

### 2. Manual orchestration tracing

Best for multi-agent systems, service orchestrators, and custom tool flows.

```python
import agentbi

@agentbi.workflow(name="BankingWorkflow")
def run_workflow():
    return route_request()

@agentbi.agent(name="HostAgent")
def route_request():
    return call_account_service()

@agentbi.tool(name="account_service")
def call_account_service():
    ...
```

This is currently the most reliable way to capture meaningful boundaries in real multi-agent systems.

### 3. Advanced onboarding

Use onboarding when you want AgentBI to scan a codebase and generate a starter connector:

```bash
agentbi onboard --path path/to/project
```

Onboarding is useful, but it is still alpha and best-effort on large or unusual repos.

## Real-system caveats

- Cross-process trace propagation is still limited.
- Generated connectors are a starting point, not a guarantee.
- Framework-heavy systems often need a few manual decorators around orchestration seams.
- The local UI works best after building `frontend/dist`.

## Recommended path

For the best experience on a real system:

1. start the local UI with `agentbi ui`
2. run the target app with `agentbi run -- python ...`
3. add `@agentbi.workflow`, `@agentbi.agent`, and `@agentbi.tool` on the highest-value boundaries
4. inspect sessions and analytics locally
