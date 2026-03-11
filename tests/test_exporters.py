from __future__ import annotations

from datetime import datetime
from pathlib import Path

from sqlmodel import select

from agent_bi.api.models.database import EventRecord, SessionRecord, SpanRecord, _reset_engine_for_tests, get_session
from agent_bi.core.config import Config
from agent_bi.core.models import EventData, MetricData, SpanData
from agent_bi.telemetry.exporters.factory import build_exporters
from agent_bi.telemetry.exporters.local_sqlite import LocalSQLiteExporter


def _make_span() -> SpanData:
    now = datetime.utcnow()
    return SpanData(
        span_id="span-1",
        session_id="session-1",
        project_id="project-1",
        parent_span_id=None,
        span_type="AGENT_STEP",
        start_time=now,
        end_time=now,
        duration_ms=1.0,
        attributes={"agent_name": "Planner"},
        total_tokens=10,
        cost_usd=0.01,
    )


def _make_event() -> EventData:
    return EventData(
        event_id="event-1",
        span_id="span-1",
        session_id="session-1",
        event_type="AGENT_START",
        timestamp=datetime.utcnow(),
        data={"agent_name": "Planner"},
    )


def _make_metric() -> MetricData:
    return MetricData(
        session_id="session-1",
        project_id="project-1",
        name="gen_ai.agent.runs",
        value=1,
        unit="1",
    )


def test_local_sqlite_exporter_writes_span_event_and_session(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_test.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    _reset_engine_for_tests()

    exporter = LocalSQLiteExporter()
    exporter.export_batch(
        session_id="session-1",
        project_id="project-1",
        spans=[_make_span()],
        events=[_make_event()],
        metrics=[_make_metric()],
    )
    exporter.end_session(session_id="session-1", project_id="project-1")

    with get_session() as db:
        session = db.exec(select(SessionRecord).where(SessionRecord.session_id == "session-1")).first()
        span = db.exec(select(SpanRecord).where(SpanRecord.span_id == "span-1")).first()
        event = db.exec(select(EventRecord).where(EventRecord.event_id == "event-1")).first()

    assert session is not None
    assert session.status == "completed"
    assert session.project_id == "project-1"
    assert span is not None
    assert span.session_id == "session-1"
    assert event is not None
    assert event.session_id == "session-1"


def test_build_exporters_respects_local_and_http_toggles(monkeypatch):
    monkeypatch.setattr(Config, "EXPORTER_LOCAL_ENABLED", True)
    monkeypatch.setattr(Config, "EXPORTER_HTTP_ENABLED", False)
    exporters = build_exporters(api_url="http://localhost:8000")
    assert [type(exporter).__name__ for exporter in exporters] == ["LocalSQLiteExporter"]

    monkeypatch.setattr(Config, "EXPORTER_LOCAL_ENABLED", False)
    monkeypatch.setattr(Config, "EXPORTER_HTTP_ENABLED", True)
    exporters = build_exporters(api_url="http://localhost:8000")
    assert [type(exporter).__name__ for exporter in exporters] == ["HttpApiExporter"]
