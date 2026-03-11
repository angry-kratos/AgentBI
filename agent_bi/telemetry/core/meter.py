from __future__ import annotations

from typing import Any

from opentelemetry.metrics import NoOpMeter, Meter

from agent_bi.telemetry.core.otel import get_meter_provider
from agent_bi.telemetry.core.semconv import MetricNames

_INSTRUMENTS: dict[tuple[str, str], Any] = {}


def get_meter(name: str = "agentbi") -> Meter:
    provider = get_meter_provider()
    if provider is None:
        return NoOpMeter(name)
    return provider.get_meter(name)


def get_counter(name: str, *, unit: str = "1", description: str = ""):
    key = ("counter", name)
    if key not in _INSTRUMENTS:
        _INSTRUMENTS[key] = get_meter().create_counter(
            name=name,
            unit=unit,
            description=description,
        )
    return _INSTRUMENTS[key]


def get_histogram(name: str, *, unit: str = "ms", description: str = ""):
    key = ("histogram", name)
    if key not in _INSTRUMENTS:
        _INSTRUMENTS[key] = get_meter().create_histogram(
            name=name,
            unit=unit,
            description=description,
        )
    return _INSTRUMENTS[key]


def get_core_metrics() -> dict[str, Any]:
    return {
        "agent_runs": get_counter(MetricNames.AGENT_RUNS, description="Count of agent runs"),
        "agent_turns": get_counter(MetricNames.AGENT_TURNS, description="Count of agent turns"),
        "workflow_runs": get_counter(MetricNames.WORKFLOW_RUNS, description="Count of workflow runs"),
        "llm_calls": get_counter(MetricNames.LLM_CALLS, description="Count of LLM calls"),
        "tool_calls": get_counter(MetricNames.TOOL_CALLS, description="Count of tool calls"),
        "errors": get_counter(MetricNames.ERRORS, description="Count of telemetry-recorded errors"),
        "token_usage": get_counter(MetricNames.TOKEN_USAGE, unit="tokens", description="Token usage"),
        "cost_usage": get_counter(MetricNames.COST_USAGE, unit="usd", description="Estimated cost usage"),
        "ttft": get_histogram(MetricNames.TTFT, description="Time to first token"),
        "generation_time": get_histogram(MetricNames.GENERATION_TIME, description="Generation time"),
        "tool_duration": get_histogram(MetricNames.TOOL_DURATION, description="Tool execution duration"),
        "session_duration": get_histogram(MetricNames.SESSION_DURATION, description="Session duration"),
    }


def _reset_metric_state_for_tests():
    _INSTRUMENTS.clear()
