# AgentBI Migration Guide

AgentBI now teaches one primary story:

- import `agentbi`
- call `agentbi.init(...)`
- use `agentbi run -- ...` when you want wrapper-style bootstrap
- open the local stack with `agentbi ui`

## Import migration

Prefer:

```python
import agentbi
```

Instead of:

```python
from agent_bi.telemetry.interceptor import auto_instrument
from agent_bi.telemetry.hooks.custom import trace_agent
```

## Initialization migration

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

Always pair it with:

```python
agentbi.shutdown()
```

## Decorator migration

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

Compatibility aliases `agentbi.trace_agent` and `agentbi.trace_tool` still exist, but new code should use the unified decorator family.

## CLI migration

Prefer:

```bash
agentbi ui
agentbi run -- python main.py
```

Onboarding still exists, but it is now considered an advanced path:

```bash
agentbi onboard --path path/to/project
```
