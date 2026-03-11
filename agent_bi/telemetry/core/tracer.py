from __future__ import annotations

from typing import Any

from opentelemetry.trace import NoOpTracer, Tracer

from agent_bi.telemetry.core.otel import get_tracer_provider


def get_tracer(name: str = "agentbi") -> Tracer:
    provider = get_tracer_provider()
    if provider is None:
        return NoOpTracer()
    return provider.get_tracer(name)


def record_span_snapshot(
    *,
    name: str,
    start_time_ns: int,
    end_time_ns: int,
    attributes: dict[str, Any],
) -> None:
    tracer = get_tracer("agentbi.snapshot")
    span = tracer.start_span(name, start_time=start_time_ns)
    try:
        for key, value in attributes.items():
            if value is None:
                continue
            if isinstance(value, (bool, int, float, str)):
                span.set_attribute(key, value)
            else:
                span.set_attribute(key, str(value))
    finally:
        span.end(end_time=end_time_ns)
