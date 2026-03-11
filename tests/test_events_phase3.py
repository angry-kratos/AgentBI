from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import select

import agent_bi
from agent_bi.api.main import app
from agent_bi.api.models.database import EventRecord, SessionRecord, SpanRecord, _reset_engine_for_tests, get_session
from agent_bi.core.config import Config
from agent_bi.core.models import EventData, MetricData, SpanData
from agent_bi.telemetry.collector import TelemetryCollector
from agent_bi.telemetry.hooks import custom


class FakeCollector:
    def __init__(self):
        self.session_id = "session-1"
        self.project_id = "project-1"
        self.spans = []
        self.events = []
        self.metrics = []
        self.shutdown_calls = 0

    def record_span(self, span):
        self.spans.append(span)

    def record_event(self, event):
        self.events.append(event)

    def record_metric(self, metric):
        self.metrics.append(metric)

    def shutdown(self):
        self.shutdown_calls += 1


def test_manual_decorator_emits_start_and_end_events(monkeypatch):
    fake_collector = FakeCollector()
    monkeypatch.setattr(custom, "get_collector", lambda: fake_collector)

    @agent_bi.agent(name="Planner")
    def run():
        return "ok"

    assert run() == "ok"
    assert len(fake_collector.spans) == 1
    assert len(fake_collector.events) == 2
    assert fake_collector.events[0].event_type == "AGENT_START"
    assert fake_collector.events[1].event_type == "AGENT_END"
    assert fake_collector.events[1].data["metrics"]["duration_ms"] >= 0


def test_session_and_span_event_routes_support_filters(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_events.db"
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
                attributes="{}",
            )
        )
        db.add(
            EventRecord(
                event_id="event-1",
                span_id="span-1",
                session_id="session-1",
                event_type="AGENT_START",
                timestamp=datetime.utcnow(),
                data='{"context":{"span_id":"span-1"}}',
            )
        )
        db.add(
            EventRecord(
                event_id="event-2",
                span_id="span-1",
                session_id="session-1",
                event_type="AGENT_END",
                timestamp=datetime.utcnow(),
                data='{"context":{"span_id":"span-1"}}',
            )
        )
        db.commit()

    client = TestClient(app)
    response = client.get("/v1/sessions/session-1/events", params={"event_type": "AGENT_START"})
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["events"]) == 1
    assert payload["events"][0]["event_type"] == "AGENT_START"

    response = client.get("/v1/spans/span-1/events", params={"event_type": "AGENT_END"})
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["events"]) == 1
    assert payload["events"][0]["event_type"] == "AGENT_END"


def test_collector_dead_letters_after_retries(monkeypatch, tmp_path):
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

    dead_letter_path = tmp_path / "dead_letters.jsonl"
    monkeypatch.setattr(Config, "TELEMETRY_EXPORT_RETRY_COUNT", 1)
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

    assert exporter.calls == 2
    assert dead_letter_path.exists()
    lines = dead_letter_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["exporter"] == "FailingExporter"
    assert payload["session_id"] == "session-1"
