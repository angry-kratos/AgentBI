from __future__ import annotations

import threading
from typing import Any

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider

from agent_bi.core.config import Config
from agent_bi.telemetry.core.context import set_runtime_context
from agent_bi.telemetry.core.semconv import ResourceAttributes

_lock = threading.Lock()
_tracer_provider: TracerProvider | None = None
_meter_provider: MeterProvider | None = None


def _resource_attributes(
    *,
    project_id: str | None,
    project_name: str | None,
    framework: str | None,
    llm_provider: str | None,
) -> dict[str, Any]:
    return {
        ResourceAttributes.SERVICE_NAME: Config.OTEL_SERVICE_NAME,
        ResourceAttributes.SERVICE_VERSION: "2.0.0",
        ResourceAttributes.DEPLOYMENT_ENVIRONMENT: "local",
        ResourceAttributes.AGENTBI_PROJECT_ID: project_id or "unregistered",
        ResourceAttributes.AGENTBI_PROJECT_NAME: project_name or "unknown",
        ResourceAttributes.AGENTBI_FRAMEWORK: framework or "unknown",
        ResourceAttributes.AGENTBI_LLM_PROVIDER: llm_provider or "unknown",
    }


def bootstrap_telemetry(
    *,
    project_id: str | None = None,
    project_name: str | None = None,
    framework: str | None = None,
    llm_provider: str | None = None,
) -> tuple[TracerProvider | None, MeterProvider | None]:
    if not Config.OTEL_ENABLED:
        return None, None

    global _tracer_provider, _meter_provider

    attrs = _resource_attributes(
        project_id=project_id,
        project_name=project_name,
        framework=framework,
        llm_provider=llm_provider,
    )

    with _lock:
        if _tracer_provider is None:
            resource = Resource.create(attrs)
            _tracer_provider = TracerProvider(resource=resource)
            trace.set_tracer_provider(_tracer_provider)
            if Config.OTEL_EXPORTER_OTLP_ENDPOINT:
                _tracer_provider.add_span_processor(
                    BatchSpanProcessor(
                        OTLPSpanExporter(endpoint=Config.OTEL_EXPORTER_OTLP_ENDPOINT)
                    )
                )

        if _meter_provider is None:
            resource = Resource.create(attrs)
            _meter_provider = MeterProvider(resource=resource)

    set_runtime_context(
        project_id=project_id,
        project_name=project_name,
        framework=framework,
        llm_provider=llm_provider,
    )
    return _tracer_provider, _meter_provider


def get_tracer_provider() -> TracerProvider | None:
    return _tracer_provider


def get_meter_provider() -> MeterProvider | None:
    return _meter_provider


def _reset_telemetry_state_for_tests() -> None:
    global _tracer_provider, _meter_provider
    if _tracer_provider is not None:
        try:
            _tracer_provider.shutdown()
        except Exception:
            pass
    if _meter_provider is not None:
        try:
            _meter_provider.shutdown()
        except Exception:
            pass
    _tracer_provider = None
    _meter_provider = None
