from __future__ import annotations

import agent_bi.runtime as runtime
import agent_bi
import agentbi
from agent_bi import cli
from agent_bi import sdk as internal_sdk
from agent_bi.telemetry.hooks import custom
import asyncio


class FakeCollector:
    def __init__(self):
        self.session_id = "session-1"
        self.spans = []
        self.events = []
        self.shutdown_calls = 0

    def record_span(self, span):
        self.spans.append(span)

    def record_event(self, event):
        self.events.append(event)

    def shutdown(self):
        self.shutdown_calls += 1


def test_agentbi_facade_matches_canonical_runtime():
    assert agentbi.init is agent_bi.init
    assert agentbi.shutdown is agent_bi.shutdown
    assert agentbi.agent is agent_bi.agent
    assert agentbi.task is agent_bi.task
    assert agentbi.workflow is agent_bi.workflow
    assert agentbi.operation is agent_bi.operation
    assert agentbi.tool is agent_bi.tool
    assert agentbi.trace is agent_bi.trace


def test_internal_sdk_facade_matches_canonical_runtime():
    assert internal_sdk.init is agent_bi.init
    assert internal_sdk.shutdown is agent_bi.shutdown
    assert internal_sdk.end_session is agent_bi.shutdown
    assert internal_sdk.agent is agent_bi.agent
    assert internal_sdk.task is agent_bi.task
    assert internal_sdk.workflow is agent_bi.workflow
    assert internal_sdk.operation is agent_bi.operation
    assert internal_sdk.tool is agent_bi.tool
    assert internal_sdk.trace is agent_bi.trace


def test_nested_manual_decorators_preserve_parent_span(monkeypatch):
    fake_collector = FakeCollector()
    monkeypatch.setattr(custom, "get_collector", lambda: fake_collector)

    @agent_bi.agent(name="Planner", role="planner")
    def parent():
        return child()

    @agent_bi.tool(name="Search")
    def child():
        return "ok"

    result = parent()

    assert result == "ok"
    assert len(fake_collector.spans) == 2

    child_span, parent_span = fake_collector.spans
    assert child_span.attributes["tool_name"] == "Search"
    assert parent_span.attributes["agent_name"] == "Planner"
    assert child_span.parent_span_id == parent_span.span_id


def test_runtime_shutdown_is_callable_multiple_times(monkeypatch):
    fake_collector = FakeCollector()

    monkeypatch.setattr("agent_bi.telemetry.collector.get_collector", lambda: fake_collector)

    agent_bi.shutdown()
    agent_bi.shutdown()

    assert fake_collector.shutdown_calls == 2


def test_runtime_init_is_idempotent(monkeypatch):
    fake_collector = FakeCollector()
    register_calls = []
    auto_instrument_calls = []

    monkeypatch.setattr(
        "agent_bi.telemetry.collector.get_collector",
        lambda: fake_collector,
    )
    monkeypatch.setattr(
        runtime,
        "register_project",
        lambda **kwargs: register_calls.append(kwargs) or {"project_id": "project-1"},
    )
    monkeypatch.setattr(runtime, "bootstrap_telemetry", lambda **kwargs: None)
    monkeypatch.setattr(
        "agent_bi.telemetry.interceptor.auto_instrument",
        lambda: auto_instrument_calls.append("called"),
    )

    first = agent_bi.init(project_name="demo", register=True, auto_instrument=True)
    second = agent_bi.init(project_name="demo", register=True, auto_instrument=True)

    assert first["session_id"] == "session-1"
    assert second["session_id"] == "session-1"
    assert len(register_calls) == 1
    assert auto_instrument_calls == ["called"]

    agent_bi.shutdown()


def test_auto_instrument_and_manual_decorators_can_coexist(monkeypatch):
    fake_collector = FakeCollector()
    auto_instrument_calls = []

    monkeypatch.setattr(custom, "get_collector", lambda: fake_collector)
    monkeypatch.setattr(
        "agent_bi.telemetry.collector.get_collector",
        lambda: fake_collector,
    )
    monkeypatch.setattr(runtime, "bootstrap_telemetry", lambda **kwargs: None)
    monkeypatch.setattr(runtime, "register_project", lambda **kwargs: {"project_id": "project-1"})
    monkeypatch.setattr(
        "agent_bi.telemetry.interceptor.auto_instrument",
        lambda: auto_instrument_calls.append("called"),
    )

    agent_bi.init(project_name="demo", register=True, auto_instrument=True)

    @agent_bi.agent(name="Planner")
    def run():
        return "ok"

    assert run() == "ok"
    assert auto_instrument_calls == ["called"]
    assert len(fake_collector.spans) == 1
    assert fake_collector.spans[0].attributes["agent_name"] == "Planner"

    agent_bi.shutdown()


def test_async_manual_decorators_preserve_parent_span(monkeypatch):
    fake_collector = FakeCollector()
    monkeypatch.setattr(custom, "get_collector", lambda: fake_collector)

    @agent_bi.workflow(name="AsyncWorkflow")
    async def parent():
        return await child()

    @agent_bi.tool(name="AsyncSearch")
    async def child():
        return "ok"

    result = asyncio.run(parent())

    assert result == "ok"
    assert len(fake_collector.spans) == 2

    child_span, parent_span = fake_collector.spans
    assert child_span.attributes["tool_name"] == "AsyncSearch"
    assert parent_span.attributes["workflow_name"] == "AsyncWorkflow"
    assert child_span.parent_span_id == parent_span.span_id


def test_cli_normalizes_runtime_command_and_browser_url():
    assert cli._normalize_command(["--", "python", "main.py"]) == ["python", "main.py"]
    assert cli._normalize_command(["python", "main.py"]) == ["python", "main.py"]
    assert cli._browser_url("0.0.0.0", 8010) == "http://127.0.0.1:8010"
    assert cli._browser_url("127.0.0.1", 8010) == "http://127.0.0.1:8010"


def test_cli_detects_python_entrypoints():
    assert cli._is_python_entrypoint("python")
    assert cli._is_python_entrypoint("python.exe")
    assert cli._is_python_entrypoint("py")
    assert not cli._is_python_entrypoint("node")
