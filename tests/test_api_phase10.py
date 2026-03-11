from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from agent_bi.api.main import app
from agent_bi.api.models.database import EventRecord, SessionRecord, SpanRecord, _reset_engine_for_tests, get_session
from agent_bi.core.config import Config


def _seed_session_data():
    now = datetime.utcnow()
    with get_session() as db:
        db.add(SessionRecord(session_id="session-1", project_id="project-1", start_time=now - timedelta(hours=1), status="completed", total_tokens=100, total_cost=0.1, span_count=2))
        db.add(SessionRecord(session_id="session-2", project_id="project-1", start_time=now, status="running", total_tokens=50, total_cost=0.05, span_count=1))
        db.add(
            SpanRecord(
                span_id="span-1",
                session_id="session-1",
                project_id="project-1",
                span_type="LLM_CALL",
                start_time=now - timedelta(hours=1),
                end_time=now - timedelta(hours=1) + timedelta(seconds=1),
                duration_ms=1000,
                attributes='{"agent.name":"Planner","gen_ai.request.provider":"openai","gen_ai.request.model":"gpt-4o"}',
                prompt_tokens=60,
                completion_tokens=40,
                total_tokens=100,
                cost_usd=0.1,
            )
        )
        db.add(
            SpanRecord(
                span_id="span-2",
                session_id="session-2",
                project_id="project-1",
                span_type="TOOL_CALL",
                start_time=now,
                end_time=now + timedelta(milliseconds=200),
                duration_ms=200,
                attributes='{"agent.name":"Executor","tool.name":"search"}',
            )
        )
        db.add(
            EventRecord(
                event_id="event-1",
                session_id="session-1",
                span_id="span-1",
                event_type="LLM_RESPONSE",
                timestamp=now - timedelta(hours=1),
                data='{"attributes":{"status":"success"}}',
            )
        )
        db.add(
            EventRecord(
                event_id="event-2",
                session_id="session-2",
                span_id="span-2",
                event_type="TOOL_RESULT",
                timestamp=now,
                data='{"attributes":{"status":"success"}}',
            )
        )
        db.commit()


def test_phase10_sessions_endpoint_has_stable_contract_and_pagination(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_phase10_sessions.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    _reset_engine_for_tests()
    _seed_session_data()

    client = TestClient(app)
    response = client.get("/v1/sessions", params={"limit": 1, "offset": 0, "provider": "openai", "model": "gpt-4o"})
    assert response.status_code == 200
    payload = response.json()
    assert set(payload.keys()) == {"sessions", "pagination"}
    assert payload["pagination"]["total"] == 1
    assert payload["pagination"]["limit"] == 1
    assert payload["sessions"][0]["session_id"] == "session-1"


def test_phase10_spans_and_events_endpoints_support_filters_and_meta(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_phase10_events.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    _reset_engine_for_tests()
    _seed_session_data()

    client = TestClient(app)
    spans_res = client.get("/v1/sessions/session-1/spans", params={"provider": "openai", "limit": 10, "offset": 0})
    events_res = client.get("/v1/sessions/session-1/events", params={"event_type": "LLM_RESPONSE", "limit": 10, "offset": 0})

    assert spans_res.status_code == 200
    assert events_res.status_code == 200
    spans_payload = spans_res.json()
    events_payload = events_res.json()
    assert set(spans_payload.keys()) == {"spans", "pagination"}
    assert set(events_payload.keys()) == {"events", "pagination"}
    assert spans_payload["pagination"]["total"] == 1
    assert events_payload["pagination"]["total"] == 1
    assert spans_payload["spans"][0]["span_id"] == "span-1"
    assert events_payload["events"][0]["event_id"] == "event-1"


def test_phase10_contract_routes_return_typed_shapes(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_phase10_contracts.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    _reset_engine_for_tests()
    _seed_session_data()

    client = TestClient(app)
    detail = client.get("/v1/sessions/session-1")
    diagnosis = client.get("/v1/sessions/session-1/diagnosis")
    stats = client.get("/v1/stats")
    analytics = client.get("/v1/analytics")

    assert detail.status_code == 200
    assert diagnosis.status_code == 200
    assert stats.status_code == 200
    assert analytics.status_code == 200
    assert "dag_snapshot" in detail.json()
    assert set(diagnosis.json().keys()) == {"findings", "health_score", "created_at"}
    assert "trend_data" in stats.json()
    assert "cost_by_model" in analytics.json()
