from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import text
from sqlmodel import select

from agent_bi.api.jobs.cleanup import run_cleanup
from agent_bi.api.models.database import (
    EventRecord,
    MetricPointRecord,
    SessionRecord,
    SpanRecord,
    _reset_engine_for_tests,
    get_engine,
    get_session,
)
from agent_bi.api.services.migrations import SCHEMA_VERSION, apply_migrations
from agent_bi.core.config import Config
from agent_bi.core.models import EventData, MetricData, SpanData
from agent_bi.telemetry.collector import TelemetryCollector


def test_sqlite_engine_enables_wal_and_tracks_schema_version(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_reliability.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    _reset_engine_for_tests()

    with get_session() as db:
        db.commit()

    engine = get_engine()
    apply_migrations(engine)

    with engine.begin() as connection:
        journal_mode = connection.execute(text("PRAGMA journal_mode")).scalar()
        version = connection.execute(text("SELECT COALESCE(MAX(version), 0) FROM schema_migrations")).scalar()

    assert str(journal_mode).lower() == "wal"
    assert int(version) == SCHEMA_VERSION


def test_migrations_apply_on_populated_database(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_populated.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    _reset_engine_for_tests()

    with get_session() as db:
        db.add(
            SessionRecord(
                session_id="session-1",
                project_id="project-1",
                start_time=datetime.utcnow(),
                status="running",
            )
        )
        db.add(
            SpanRecord(
                span_id="span-1",
                session_id="session-1",
                project_id="project-1",
                span_type="AGENT_STEP",
                start_time=datetime.utcnow(),
                attributes=json.dumps({"agent_name": "Planner"}),
            )
        )
        db.commit()

    engine = get_engine()
    applied = apply_migrations(engine)

    with engine.begin() as connection:
        indexes = connection.execute(text("PRAGMA index_list('metric_points')")).fetchall()
        version = connection.execute(text("SELECT COALESCE(MAX(version), 0) FROM schema_migrations")).scalar()

    assert applied >= 0
    assert int(version) == SCHEMA_VERSION
    assert indexes


def test_collector_circuit_breaker_opens_after_repeated_failures(monkeypatch, tmp_path):
    class FailingExporter:
        def __init__(self):
            self.calls = 0

        def export_batch(self, **kwargs):
            self.calls += 1
            raise RuntimeError("boom")

        def end_session(self, **kwargs):
            return None

    collector = object.__new__(TelemetryCollector)
    collector.session_id = "session-1"
    collector.project_id = "project-1"
    collector.exporters = []
    collector._circuit_breakers = {}

    dead_letter_path = tmp_path / "dead_letters.jsonl"
    monkeypatch.setattr(Config, "TELEMETRY_EXPORT_RETRY_COUNT", 0)
    monkeypatch.setattr(Config, "TELEMETRY_EXPORT_CIRCUIT_BREAKER_THRESHOLD", 2)
    monkeypatch.setattr(Config, "TELEMETRY_EXPORT_CIRCUIT_BREAKER_COOLDOWN", 60.0)
    monkeypatch.setattr(Config, "telemetry_dead_letter_path", staticmethod(lambda: dead_letter_path))

    exporter = FailingExporter()
    span = SpanData(
        span_id="span-1",
        session_id="session-1",
        project_id="project-1",
        span_type="AGENT_STEP",
        start_time=datetime.utcnow(),
        end_time=datetime.utcnow(),
        attributes={},
    )
    event = EventData(
        event_id="event-1",
        session_id="session-1",
        event_type="AGENT_START",
        timestamp=datetime.utcnow(),
        data={},
    )
    metric = MetricData(name="gen_ai.agent.runs", value=1)

    collector._export_with_resilience(exporter, [span], [event], [metric])
    collector._export_with_resilience(exporter, [span], [event], [metric])
    calls_after_open = exporter.calls
    collector._export_with_resilience(exporter, [span], [event], [metric])

    assert calls_after_open == 2
    assert exporter.calls == 2
    assert collector._circuit_breakers["FailingExporter"]["open_until"] > 0


def test_cleanup_purges_old_metrics_and_sessions(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_cleanup.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    monkeypatch.setattr(Config, "RETENTION_DAYS", 30)
    _reset_engine_for_tests()

    old_time = datetime.utcnow() - timedelta(days=60)

    with get_session() as db:
        db.add(SessionRecord(session_id="old-session", project_id="project-1", start_time=old_time, status="completed"))
        db.add(SpanRecord(span_id="old-span", session_id="old-session", project_id="project-1", span_type="AGENT_STEP", start_time=old_time, attributes="{}"))
        db.add(EventRecord(event_id="old-event", session_id="old-session", event_type="AGENT_START", timestamp=old_time, data="{}"))
        db.add(
            MetricPointRecord(
                metric_id="old-metric",
                session_id="old-session",
                project_id="project-1",
                metric_name="gen_ai.agent.runs",
                value=1,
                timestamp=old_time,
            )
        )
        db.commit()

    run_cleanup()

    with get_session() as db:
        assert db.exec(select(SessionRecord).where(SessionRecord.session_id == "old-session")).first() is None
        assert db.exec(select(MetricPointRecord).where(MetricPointRecord.metric_id == "old-metric")).first() is None
