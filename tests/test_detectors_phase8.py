from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import select

from agent_bi.api.main import app
from agent_bi.api.models.database import DetectorHitRecord, SessionRecord, SpanRecord, _reset_engine_for_tests, get_session
from agent_bi.core.config import Config
from agent_bi.intelligence.detectors.core_rules import run_all_detectors


def _span(
    span_id: str,
    span_type: str,
    *,
    parent_span_id: str | None = None,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    total_tokens: int = 0,
    cost_usd: float = 0.0,
    duration_ms: float = 100.0,
    attrs: dict | None = None,
):
    now = datetime.utcnow().isoformat()
    return {
        "span_id": span_id,
        "parent_span_id": parent_span_id,
        "span_type": span_type,
        "start_time": now,
        "end_time": now,
        "duration_ms": duration_ms,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "cost_usd": cost_usd,
        "attributes": attrs or {},
    }


def test_phase8_detectors_trigger_on_normalized_semconv_fields():
    spans = [
        _span("agent-1", "AGENT_STEP", attrs={"agent.name": "Planner", "status": "success"}),
        _span(
            "tool-1",
            "TOOL_CALL",
            parent_span_id="agent-1",
            attrs={"tool.name": "search", "tool.call.arguments_hash": "abc", "tool.result.preview": ""},
        ),
        _span(
            "tool-2",
            "TOOL_CALL",
            parent_span_id="agent-1",
            attrs={"tool.name": "search", "tool.call.arguments_hash": "abc", "tool.result.preview": ""},
        ),
        _span(
            "tool-3",
            "TOOL_CALL",
            parent_span_id="agent-1",
            attrs={"tool.name": "search", "tool.call.arguments_hash": "abc", "tool.result.preview": ""},
        ),
        _span(
            "llm-1",
            "LLM_CALL",
            prompt_tokens=5000,
            completion_tokens=80,
            total_tokens=5080,
            cost_usd=3.2,
            attrs={
                "gen_ai.request.provider": "openai",
                "gen_ai.request.model": "gpt-4o",
                "gen_ai.streaming.time_to_first_token": 2500.0,
                "gen_ai.streaming.chunk_count": 14,
                "response_preview": "short",
            },
        ),
        _span(
            "llm-2",
            "LLM_CALL",
            prompt_tokens=5200,
            completion_tokens=50,
            total_tokens=5250,
            cost_usd=3.5,
            attrs={
                "gen_ai.request.provider": "openai",
                "gen_ai.request.model": "gpt-4o",
                "gen_ai.streaming.time_to_first_token": 300.0,
                "response_preview": "I saved the file for you",
            },
        ),
        _span(
            "llm-3",
            "LLM_CALL",
            prompt_tokens=5400,
            completion_tokens=60,
            total_tokens=5460,
            cost_usd=7.5,
            attrs={
                "gen_ai.request.provider": "openai",
                "gen_ai.request.model": "gpt-4o",
                "gen_ai.streaming.time_to_first_token": 1200.0,
                "response_preview": "done",
            },
        ),
        _span("mem-1", "MEMORY_READ", attrs={"memory.type": "vector"}),
        _span("mem-2", "MEMORY_WRITE", attrs={"memory.type": "vector"}),
        _span("mem-3", "MEMORY_READ", attrs={"memory.type": "vector"}),
        _span("mem-4", "MEMORY_WRITE", attrs={"memory.type": "vector"}),
        _span("mem-5", "MEMORY_READ", attrs={"memory.type": "vector"}),
        _span("mem-6", "MEMORY_WRITE", attrs={"memory.type": "vector"}),
    ]
    dag = {
        "nodes": [{"id": span["span_id"], "label": span["span_id"], "type": span["span_type"], "attributes": span["attributes"]} for span in spans],
        "edges": [{"source": "agent-1", "target": "tool-1"}, {"source": "agent-1", "target": "tool-2"}, {"source": "agent-1", "target": "tool-3"}],
    }

    findings, health_score = run_all_detectors(spans, dag)
    detectors = {finding["detector"] for finding in findings}

    assert "tool_thrash" in detectors
    assert "ttft_threshold" in detectors
    assert "streaming_anomaly" in detectors
    assert "session_cost_spike" in detectors
    assert "model_cost_outlier" in detectors
    assert "prompt_inefficiency" in detectors
    assert "evidence_mismatch" in detectors
    assert "memory_churn" in detectors
    assert health_score < 100.0


def test_phase8_diagnosis_route_persists_detector_hits(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_detector_hits.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    _reset_engine_for_tests()

    with get_session() as db:
        db.add(SessionRecord(session_id="session-1", project_id="project-1", start_time=datetime.utcnow(), status="running"))
        db.add(
            SpanRecord(
                span_id="agent-1",
                session_id="session-1",
                project_id="project-1",
                span_type="AGENT_STEP",
                start_time=datetime.utcnow(),
                end_time=datetime.utcnow(),
                duration_ms=10,
                attributes='{"agent.name":"Planner","status":"success"}',
            )
        )
        for idx in range(3):
            db.add(
                SpanRecord(
                    span_id=f"tool-{idx}",
                    session_id="session-1",
                    project_id="project-1",
                    parent_span_id="agent-1",
                    span_type="TOOL_CALL",
                    start_time=datetime.utcnow(),
                    end_time=datetime.utcnow(),
                    duration_ms=10,
                    attributes='{"tool.name":"search","tool.call.arguments_hash":"abc"}',
                )
            )
        db.commit()

    client = TestClient(app)
    response = client.post("/v1/sessions/session-1/diagnose")
    assert response.status_code == 200

    with get_session() as db:
        hits = db.exec(select(DetectorHitRecord).where(DetectorHitRecord.session_id == "session-1")).all()

    assert hits
    assert any(hit.detector == "tool_thrash" for hit in hits)


def test_phase8_safety_endpoint_uses_detector_hit_storage(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_safety_hits.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    _reset_engine_for_tests()

    with get_session() as db:
        db.add(
            DetectorHitRecord(
                session_id="session-1",
                project_id="project-1",
                detector="ttft_threshold",
                severity="HIGH",
                confidence=0.9,
                description="TTFT too high",
            )
        )
        db.commit()

    client = TestClient(app)
    response = client.get("/v1/safety/anomalies")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total_anomalies"] == 1
    assert payload["anomalies"][0]["detector"] == "ttft_threshold"
