from __future__ import annotations

import os
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from agent_bi.api.main import app
from agent_bi.api.models.database import SessionRecord, SpanRecord, _reset_engine_for_tests, get_session
from agent_bi.core.config import Config
from agent_bi.core.models import SpanData
from agent_bi.telemetry.collector import _reset_collector_state_for_tests, get_collector


def benchmark_local_queries(*, session_count: int = 250, spans_per_session: int = 8, collector_span_count: int = 400) -> dict[str, Any]:
    original_db_url = Config.DATABASE_URL
    original_project_id = os.environ.get("AGENTBI_PROJECT_ID")
    with tempfile.TemporaryDirectory(prefix="agentbi-benchmark-") as temp_dir:
        db_path = Path(temp_dir) / "bench.db"
        Config.DATABASE_URL = f"sqlite:///{db_path.as_posix()}"
        _reset_engine_for_tests()
        _reset_collector_state_for_tests()
        os.environ["AGENTBI_PROJECT_ID"] = "bench-project"
        try:
            now = datetime.utcnow()
            collector = get_collector()
            start = time.perf_counter()
            for span_index in range(collector_span_count):
                span_start = now + timedelta(milliseconds=span_index)
                collector.record_span(
                    SpanData(
                        session_id=collector.session_id,
                        project_id="bench-project",
                        span_type="LLM_CALL" if span_index % 2 == 0 else "TOOL_CALL",
                        start_time=span_start,
                        end_time=span_start + timedelta(milliseconds=100),
                        duration_ms=100.0,
                        attributes={
                            "agent.name": "BenchAgent",
                            "gen_ai.request.provider": "openai",
                            "gen_ai.request.model": "gpt-4o-mini",
                        },
                        prompt_tokens=50,
                        completion_tokens=50,
                        total_tokens=100,
                        cost_usd=0.001,
                    )
                )
            collector.flush(force=True)
            collector_ms = round((time.perf_counter() - start) * 1000.0, 3)

            with get_session() as db:
                for session_index in range(session_count):
                    session_id = f"bench-session-{session_index}"
                    started = now - timedelta(minutes=session_index)
                    db.add(
                        SessionRecord(
                            session_id=session_id,
                            project_id="bench-project",
                            start_time=started,
                            end_time=started + timedelta(seconds=4),
                            status="completed",
                            total_tokens=spans_per_session * 120,
                            total_cost=round(spans_per_session * 0.002, 4),
                            span_count=spans_per_session,
                        )
                    )
                    for span_index in range(spans_per_session):
                        db.add(
                            SpanRecord(
                                span_id=f"bench-span-{session_index}-{span_index}",
                                session_id=session_id,
                                project_id="bench-project",
                                span_type="LLM_CALL" if span_index % 2 == 0 else "TOOL_CALL",
                                start_time=started + timedelta(milliseconds=span_index * 200),
                                end_time=started + timedelta(milliseconds=(span_index * 200) + 150),
                                duration_ms=150.0,
                                attributes='{"agent.name":"BenchAgent","gen_ai.request.provider":"openai","gen_ai.request.model":"gpt-4o-mini"}',
                                prompt_tokens=60,
                                completion_tokens=60,
                                total_tokens=120,
                                cost_usd=0.002,
                            )
                        )
                db.commit()

            client = TestClient(app)

            start = time.perf_counter()
            sessions_response = client.get("/v1/sessions", params={"limit": 50, "offset": 0})
            sessions_ms = round((time.perf_counter() - start) * 1000.0, 3)

            start = time.perf_counter()
            overview_response = client.get("/v1/kpis/overview")
            overview_ms = round((time.perf_counter() - start) * 1000.0, 3)

            start = time.perf_counter()
            analytics_response = client.get("/v1/analytics")
            analytics_ms = round((time.perf_counter() - start) * 1000.0, 3)

            for response in (sessions_response, overview_response, analytics_response):
                response.raise_for_status()

            return {
                "dataset": {
                    "session_count": session_count,
                    "spans_per_session": spans_per_session,
                    "collector_span_count": collector_span_count,
                    "total_spans": session_count * spans_per_session,
                },
                "timings_ms": {
                    "collector_flush": collector_ms,
                    "sessions": sessions_ms,
                    "overview": overview_ms,
                    "analytics": analytics_ms,
                },
            }
        finally:
            _reset_collector_state_for_tests()
            _reset_engine_for_tests()
            Config.DATABASE_URL = original_db_url
            if original_project_id is None:
                os.environ.pop("AGENTBI_PROJECT_ID", None)
            else:
                os.environ["AGENTBI_PROJECT_ID"] = original_project_id


def main() -> int:
    result = benchmark_local_queries(
        session_count=int(os.getenv("AGENTBI_BENCH_SESSION_COUNT", "250")),
        spans_per_session=int(os.getenv("AGENTBI_BENCH_SPANS_PER_SESSION", "8")),
        collector_span_count=int(os.getenv("AGENTBI_BENCH_COLLECTOR_SPANS", "400")),
    )
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
