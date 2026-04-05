# Banking System E2E Test

This document captures a serious local end-to-end integration test of AgentBI against the real `multi-agent-banking-system` repository.

## Test Date

- April 5, 2026

## Repos

- AgentBI: `C:\Users\Akarsh Jha\Desktop\xe\ai_dash\agent_bi_platform`
- Banking system: `C:\Users\Akarsh Jha\Desktop\xe\ai_dash\multi-agent-banking-system`

## Goal

Validate that AgentBI can observe a real multi-agent system with:

- a registry service
- a host or orchestrator agent
- multiple specialized agents
- live request routing across processes
- real model-backed agent flows

## Runtime Modes Used

Two validation passes were run.

### Pass 1: Compat mode

- `OLLAMA_COMPAT_MODE=true`
- `AGENTBI_API_URL=http://127.0.0.1:8010`
- `AGENT_REGISTRY_URL=http://127.0.0.1:8000`

This keeps orchestration deterministic and exercises AgentBI's manual and low-friction runtime instrumentation path.

### Pass 2: Real LLM mode

- `OLLAMA_COMPAT_MODE=false`
- `MODEL_NEEV=openai/gpt-5-mini`
- `AGENTBI_API_URL=http://127.0.0.1:8010`
- `AGENT_REGISTRY_URL=http://127.0.0.1:8000`

This pass validates real model-backed orchestration and confirms that AgentBI can capture model and token telemetry from the live banking stack.

## Services Used

- AgentBI UI/API: `127.0.0.1:8010`
- Agent Registry: `127.0.0.1:8000`
- Host Agent: `127.0.0.1:10000`
- Greeting Agent: `127.0.0.1:10001`
- TellTime Agent: `127.0.0.1:10002`
- AccountBalance Agent: `127.0.0.1:10003`

## Startup Pattern

### 1. Start AgentBI

```bash
cd agent_bi_platform
agentbi ui --host 127.0.0.1 --port 8010
```

### 2. Start the registry

```bash
cd multi-agent-banking-system/agent_registry_service
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### 3. Start the specialized agents

```bash
cd multi-agent-banking-system
python -m agents.greeting_agent.__main__ --host 127.0.0.1 --port 10001
python -m agents.tell_time_agent.__main__ --host 127.0.0.1 --port 10002
python -m agents.account_balance_agent.__main__ --host 127.0.0.1 --port 10003
```

### 4. Start the host agent

```bash
cd multi-agent-banking-system
python -m agents.host_agent.entry --host 127.0.0.1 --port 10000
```

## Request Suite

Requests were sent to the host agent at `http://127.0.0.1:10000/`.

### Compat-mode requests

#### Request 1

- prompt: `hello there`
- elapsed: `490.22 ms`
- response:
  `Good evening. Welcome to HDFC Bank. I can help with time, greetings, and account balance queries.`

#### Request 2

- prompt: `what time is it right now?`
- elapsed: `3218.17 ms`
- response:
  `The current time in India is Sunday, April 05, 2026, 05:21 PM IST.`

#### Request 3

- prompt: `what is the account balance for customer id CUST-0001?`
- elapsed: `395.9 ms`
- response:
  `Customer has 2 account(s):`
  `[1] Account: 100000011, Balance: 1100.0 USD, Type: CHECKING, Status: ACTIVE, Cheque Eligible: No`
  `[2] Account: 100000012, Balance: 2100.0 USD, Type: SAVINGS, Status: ACTIVE, Cheque Eligible: Yes`

### Real LLM requests

#### Request 1

- prompt: `hello there`
- elapsed: `13340.43 ms`
- response:
  `I've forwarded your greeting to our GreetingAgent. They replied: "Hello! Welcome to HDFC Bank..."`

#### Request 2

- prompt: `what time is it in new york right now?`
- elapsed: `14086.11 ms`
- response:
  `I've forwarded your request to our TellTimeAgent. They replied: "The current time in New York (Eastern Time) is 8:41 AM EDT on Sunday, April 5, 2026..."`

#### Request 3

- prompt: `what is the account balance for customer id CUST-0001?`
- result:
  host agent returned `400 Bad Request` while delegating to `AccountBalanceAgent`

This failure is real and should be treated as an integration gap in the banking-system path, not hidden.

## Registry Validation

The registry reported three specialized agents alive:

- `GreetingAgent`
- `TellTimeAgent`
- `AccountBalanceAgent`

During the real LLM pass, registry state drifted into placeholder `example.com` URLs after heartbeat-based self-registration. Re-registering each child agent from its `/.well-known/agent.json` endpoint corrected the live registry state.

## Observability Results

AgentBI captured live sessions for the banking-system project id:

- `e2eedd50-eae5-4464-b126-0abe741e37c2`

### Captured orchestrator spans

- `OrchestratorAgent.invoke`
- `list_agents`
- `delegate_task`
- `litellm.acompletion`

### Captured child-agent spans

- `GreetingAgent.invoke`
- `TellTimeAgent.invoke`
- `AccountBalanceAgent.invoke`
- `get_current_time`
- `extract_customer_id`
- `extract_account_number`
- `accounts_for_customer`

### KPI snapshot after the real LLM pass

- total sessions: `19`
- active agents: `4`
- active models: `1`
- total tokens: `22798`
- total cost: `0.0041`

### Real LLM capture proof

AgentBI recorded live `LLM_CALL` spans for:

- provider: `openai`
- model: `gpt-5-mini`

Observed recent span samples:

- `534 tokens` / `$0.000133`
- `516 tokens` / `$0.000129`
- `931 tokens` / `$0.000233`
- `1149 tokens` / `$0.000287`

Model KPI snapshot:

- `32` LLM calls
- `22798` total tokens
- `$0.0041` total estimated cost

## What Worked

- AgentBI observed a real multi-process multi-agent system.
- The host agent successfully routed real requests to the greeting and tell-time agents in the real LLM pass.
- Manual instrumentation around agent and operation boundaries produced meaningful spans.
- LiteLLM-backed `gpt-5-mini` calls were captured with non-zero token counts and non-zero estimated cost.
- The local AgentBI API surfaced the captured banking sessions and span drilldowns.
- The UI now has a cleaner workspace-first home screen centered on tracked projects and recent sessions.

## What Did Not Yet Become Ideal

- Trace continuity is still process-local. The orchestrator and child agents appear as separate sessions instead of one unified distributed trace.
- The account-balance path still fails in the real LLM pass when the host delegates to `AccountBalanceAgent`.
- Registry state can drift into bad placeholder URLs if agents heartbeat before correct registration.
- The host agent is not discoverable through the registry in the current banking-repo setup.
- The first session list query can lag slightly behind the request burst because the collector flush is asynchronous.

## Log Locations

This test run used:

- `multi-agent-banking-system/tmp/real_llm_test/agentbi_ui.err.log`
- `multi-agent-banking-system/tmp/real_llm_test/registry.err.log`
- `multi-agent-banking-system/tmp/real_llm_test/host.err.log`
- `multi-agent-banking-system/tmp/real_llm_test/greeting.err.log`
- `multi-agent-banking-system/tmp/real_llm_test/tell_time.err.log`
- `multi-agent-banking-system/tmp/real_llm_test/account_balance.err.log`

## Product Takeaway

This test validates that AgentBI is already useful on a real multi-agent system when:

- the runtime is initialized at process startup
- the local control plane is running
- provider calls are auto-instrumented
- meaningful boundaries are manually decorated

The biggest next-step improvements remain:

- cross-process trace propagation
- richer auto-capture for framework-driven runs
- stronger registry and service registration reliability
- better zero-touch onboarding for service-oriented repos
