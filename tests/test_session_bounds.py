"""A session starts with its first span and ends with its last one."""

from __future__ import annotations

from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlmodel import select

from agent_bi.api.main import app
from agent_bi.api.models.database import SessionKPIRecord, SessionRecord, _reset_engine_for_tests, get_session
from agent_bi.core.config import Config
from agent_bi.core.models import SpanData
from agent_bi.telemetry.exporters.local_sqlite import LocalSQLiteExporter

START = datetime(2026, 1, 1, 12, 0, 0)


def _span(span_id: str, start_s: float, end_s: float) -> SpanData:
    return SpanData(
        span_id=span_id,
        session_id="session-1",
        project_id="project-1",
        span_type="TOOL_CALL",
        start_time=START + timedelta(seconds=start_s),
        end_time=START + timedelta(seconds=end_s),
        duration_ms=(end_s - start_s) * 1000,
    )


def _use_database(monkeypatch, tmp_path):
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{(tmp_path / 'bounds.db').as_posix()}")
    _reset_engine_for_tests()


def test_exporter_measures_the_session_from_its_spans(monkeypatch, tmp_path):
    _use_database(monkeypatch, tmp_path)
    exporter = LocalSQLiteExporter()
    # The long outer span ends last but is not the last one in the batch.
    batch = [_span("outer", 0, 10), _span("inner", 2, 3)]
    exporter.export_batch(session_id="session-1", project_id="project-1", spans=batch, events=[], metrics=[])
    exporter.end_session(session_id="session-1", project_id="project-1")

    with get_session() as db:
        kpi = db.exec(select(SessionKPIRecord)).one()
    assert kpi.session_duration_ms == 10_000


def test_ingest_route_measures_the_session_from_its_spans(monkeypatch, tmp_path):
    _use_database(monkeypatch, tmp_path)
    spans = [
        # 17:30 at UTC+5:30 is 12:00 UTC.
        {"span_id": "outer", "start_time": "2026-01-01T17:30:00+05:30", "end_time": "2026-01-01T17:30:10+05:30"},
        {"span_id": "inner", "start_time": "2026-01-01T12:00:02Z", "end_time": "2026-01-01T12:00:03Z"},
    ]
    response = TestClient(app).post("/v1/ingest", json={"session_id": "session-1", "spans": spans})
    assert response.status_code == 200

    with get_session() as db:
        session = db.exec(select(SessionRecord)).one()
    assert session.start_time == START
    assert session.end_time == START + timedelta(seconds=10)
