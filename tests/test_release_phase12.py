from __future__ import annotations

from agent_bi.benchmarks import benchmark_local_queries
from agent_bi.release import run_release_checks


def test_phase12_release_checks_cover_runtime_api_and_onboarding():
    result = run_release_checks(include_frontend=False, include_onboarding=True)

    assert result["status"] == "passed"
    assert result["checks"]["project_registration"]["status"] == "passed"
    assert result["checks"]["runtime_pipeline"]["status"] == "passed"
    assert result["checks"]["api_queries"]["status"] == "passed"
    assert result["checks"]["onboarding"]["status"] == "passed"
    assert result["checks"]["runtime_pipeline"]["workflow_result"] == "verified:release-check"


def test_phase12_benchmark_returns_timing_summary():
    result = benchmark_local_queries(session_count=20, spans_per_session=4, collector_span_count=25)

    assert result["dataset"]["session_count"] == 20
    assert result["dataset"]["collector_span_count"] == 25
    assert result["dataset"]["total_spans"] == 80
    assert result["timings_ms"]["collector_flush"] >= 0
    assert result["timings_ms"]["sessions"] >= 0
    assert result["timings_ms"]["overview"] >= 0
    assert result["timings_ms"]["analytics"] >= 0
