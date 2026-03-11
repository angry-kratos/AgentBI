from __future__ import annotations

from agent_bi.telemetry.core import (
    bootstrap_telemetry,
    get_core_metrics,
    get_meter_provider,
    get_runtime_context,
    get_tracer_provider,
)
from agent_bi.telemetry.core.meter import _reset_metric_state_for_tests
from agent_bi.telemetry.core.otel import _reset_telemetry_state_for_tests
from agent_bi.telemetry.core.semconv import MetricNames
from agent_bi.telemetry.core.semconv import ResourceAttributes


def setup_function():
    _reset_telemetry_state_for_tests()
    _reset_metric_state_for_tests()


def teardown_function():
    _reset_telemetry_state_for_tests()
    _reset_metric_state_for_tests()


def test_bootstrap_telemetry_initializes_singletons():
    tracer_provider_1, meter_provider_1 = bootstrap_telemetry(
        project_id="project-1",
        project_name="Project One",
        framework="custom",
        llm_provider="ollama",
    )
    tracer_provider_2, meter_provider_2 = bootstrap_telemetry(
        project_id="project-2",
        project_name="Project Two",
        framework="crewai",
        llm_provider="openai",
    )

    assert tracer_provider_1 is tracer_provider_2
    assert meter_provider_1 is meter_provider_2
    assert get_tracer_provider() is tracer_provider_1
    assert get_meter_provider() is meter_provider_1


def test_bootstrap_telemetry_sets_resource_attributes_and_runtime_context():
    tracer_provider, meter_provider = bootstrap_telemetry(
        project_id="project-1",
        project_name="Project One",
        framework="custom",
        llm_provider="ollama",
    )

    assert tracer_provider is not None
    assert meter_provider is not None
    assert (
        tracer_provider.resource.attributes[ResourceAttributes.AGENTBI_PROJECT_ID]
        == "project-1"
    )
    assert (
        tracer_provider.resource.attributes[ResourceAttributes.AGENTBI_PROJECT_NAME]
        == "Project One"
    )
    assert (
        tracer_provider.resource.attributes[ResourceAttributes.AGENTBI_FRAMEWORK]
        == "custom"
    )
    assert (
        tracer_provider.resource.attributes[ResourceAttributes.AGENTBI_LLM_PROVIDER]
        == "ollama"
    )

    runtime_context = get_runtime_context()
    assert runtime_context["project_id"] == "project-1"
    assert runtime_context["project_name"] == "Project One"
    assert runtime_context["framework"] == "custom"
    assert runtime_context["llm_provider"] == "ollama"


def test_core_metrics_registry_is_cached():
    bootstrap_telemetry(
        project_id="project-1",
        project_name="Project One",
        framework="custom",
        llm_provider="ollama",
    )

    metrics_first = get_core_metrics()
    metrics_second = get_core_metrics()

    assert metrics_first["agent_runs"] is metrics_second["agent_runs"]
    assert metrics_first["ttft"] is metrics_second["ttft"]
    assert metrics_first["agent_runs"].name == MetricNames.AGENT_RUNS
    assert metrics_first["ttft"].name == MetricNames.TTFT


def test_bootstrap_telemetry_handles_otlp_toggle(monkeypatch):
    monkeypatch.setattr(
        "agent_bi.core.config.Config.OTEL_EXPORTER_OTLP_ENDPOINT",
        "http://localhost:4318/v1/traces",
    )
    tracer_provider, meter_provider = bootstrap_telemetry(
        project_id="project-1",
        project_name="Project One",
        framework="custom",
        llm_provider="ollama",
    )

    assert tracer_provider is not None
    assert meter_provider is not None
