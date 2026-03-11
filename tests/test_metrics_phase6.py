from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import select

from agent_bi.api.main import app
from agent_bi.api.models.database import (
    AgentKPIRecord,
    MetricPointRecord,
    MetricRollupHourRecord,
    ModelKPIRecord,
    SessionKPIRecord,
    _reset_engine_for_tests,
    get_session,
)
from agent_bi.core.config import Config
from agent_bi.core.models import MetricData
from agent_bi.telemetry.exporters.local_sqlite import LocalSQLiteExporter
from tests.test_exporters import _make_event, _make_metric, _make_span


def test_local_sqlite_exporter_writes_metric_points_and_kpis(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_metrics.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    _reset_engine_for_tests()

    exporter = LocalSQLiteExporter()
    span = _make_span()
    span.attributes = {
        "agent.name": "Planner",
        "tool.name": "search",
        "gen_ai.request.provider": "openai",
        "gen_ai.request.model": "gpt-4o",
        "status": "success",
    }
    span.span_type = "LLM_CALL"
    metric = MetricData(
        session_id="session-1",
        project_id="project-1",
        name="gen_ai.client.ttft",
        value=123.0,
        unit="ms",
        metric_type="histogram",
        timestamp=datetime.utcnow(),
        attributes={"provider": "openai", "model": "gpt-4o"},
    )
    exporter.export_batch(
        session_id="session-1",
        project_id="project-1",
        spans=[span],
        events=[_make_event()],
        metrics=[metric, _make_metric()],
    )
    exporter.end_session(session_id="session-1", project_id="project-1")

    with get_session() as db:
        metric_points = db.exec(select(MetricPointRecord)).all()
        rollups = db.exec(select(MetricRollupHourRecord)).all()
        session_kpi = db.exec(select(SessionKPIRecord).where(SessionKPIRecord.session_id == "session-1")).first()
        model_kpi = db.exec(select(ModelKPIRecord).where(ModelKPIRecord.model_name == "gpt-4o")).first()

    assert len(metric_points) >= 3
    assert len(rollups) >= 1
    assert session_kpi is not None
    assert session_kpi.llm_calls == 1
    assert session_kpi.total_tokens == 10
    assert session_kpi.avg_ttft_ms == 123.0
    assert model_kpi is not None
    assert model_kpi.provider == "openai"
    assert model_kpi.llm_calls == 1


def test_exporter_derives_agent_and_tool_kpis(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_agent_metrics.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    _reset_engine_for_tests()

    exporter = LocalSQLiteExporter()
    agent_span = _make_span()
    agent_span.span_type = "AGENT_STEP"
    agent_span.attributes = {"agent.name": "Planner", "status": "success"}
    tool_span = _make_span()
    tool_span.span_id = "span-2"
    tool_span.span_type = "TOOL_CALL"
    tool_span.attributes = {"agent.name": "Planner", "tool.name": "search", "status": "success"}
    tool_span.start_time = datetime.utcnow()
    tool_span.end_time = tool_span.start_time + timedelta(milliseconds=5)
    tool_span.duration_ms = 5.0

    exporter.export_batch(
        session_id="session-1",
        project_id="project-1",
        spans=[agent_span, tool_span],
        events=[],
        metrics=[],
    )

    with get_session() as db:
        agent_kpi = db.exec(select(AgentKPIRecord).where(AgentKPIRecord.agent_name == "Planner")).first()
        metric_points = db.exec(select(MetricPointRecord).where(MetricPointRecord.metric_name == "gen_ai.tool.calls")).all()

    assert agent_kpi is not None
    assert agent_kpi.runs == 2
    assert metric_points


def test_stats_and_analytics_read_from_phase6_aggregate_tables(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_metrics_api.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    _reset_engine_for_tests()

    exporter = LocalSQLiteExporter()
    span = _make_span()
    span.span_type = "LLM_CALL"
    span.attributes = {
        "agent.name": "Planner",
        "gen_ai.request.provider": "openai",
        "gen_ai.request.model": "gpt-4o",
        "status": "success",
    }
    exporter.export_batch(
        session_id="session-1",
        project_id="project-1",
        spans=[span],
        events=[],
        metrics=[
            MetricData(
                session_id="session-1",
                project_id="project-1",
                name="gen_ai.client.ttft",
                value=50,
                unit="ms",
                metric_type="histogram",
                timestamp=datetime.utcnow(),
                attributes={"provider": "openai", "model": "gpt-4o"},
            )
        ],
    )
    exporter.end_session(session_id="session-1", project_id="project-1")

    client = TestClient(app)
    stats_response = client.get("/v1/stats")
    analytics_response = client.get("/v1/analytics")

    assert stats_response.status_code == 200
    assert analytics_response.status_code == 200
    stats = stats_response.json()
    analytics = analytics_response.json()
    assert stats["total_tokens"] == 10
    assert analytics["total_tokens"] == 10
    assert analytics["cost_by_model"][0]["name"] == "gpt-4o"
