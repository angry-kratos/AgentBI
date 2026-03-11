from __future__ import annotations

import json
from datetime import datetime

from sqlmodel import select

from agent_bi.api.services.metrics import derive_metrics_from_span, record_metric_point, refresh_project_kpis, refresh_session_kpi
from agent_bi.api.models.database import EventRecord, SessionRecord, SpanRecord, get_session
from agent_bi.core.models import EventData, MetricData, SpanData


class LocalSQLiteExporter:
    def export_batch(
        self,
        *,
        session_id: str,
        project_id: str,
        spans: list[SpanData],
        events: list[EventData],
        metrics: list[MetricData],
    ) -> None:
        if not spans and not events and not metrics:
            return

        with get_session() as db:
            session = db.exec(select(SessionRecord).where(SessionRecord.session_id == session_id)).first()
            if not session:
                session = SessionRecord(
                    session_id=session_id,
                    project_id=project_id,
                    start_time=datetime.utcnow(),
                    status="running",
                )
                db.add(session)

            inserted_spans = 0
            latest_end = session.end_time
            effective_metrics = list(metrics)

            for span in spans:
                existing = db.exec(select(SpanRecord).where(SpanRecord.span_id == span.span_id)).first()
                if existing:
                    continue

                record = SpanRecord(
                    span_id=span.span_id,
                    session_id=span.session_id,
                    project_id=span.project_id,
                    parent_span_id=span.parent_span_id,
                    span_type=span.span_type,
                    start_time=span.start_time,
                    end_time=span.end_time,
                    duration_ms=span.duration_ms,
                    attributes=json.dumps(span.attributes, default=str),
                    prompt_tokens=span.prompt_tokens,
                    completion_tokens=span.completion_tokens,
                    total_tokens=span.total_tokens,
                    cost_usd=span.cost_usd,
                )
                db.add(record)
                inserted_spans += 1
                latest_end = span.end_time or span.start_time or latest_end
                effective_metrics.extend(derive_metrics_from_span(span))

            for event in events:
                existing = db.exec(select(EventRecord).where(EventRecord.event_id == event.event_id)).first()
                if existing:
                    continue

                db.add(
                    EventRecord(
                        event_id=event.event_id,
                        span_id=event.span_id,
                        session_id=event.session_id,
                        event_type=event.event_type,
                        timestamp=event.timestamp,
                        data=json.dumps(event.data, default=str),
                    )
                )

            session.span_count = (session.span_count or 0) + inserted_spans
            session.total_tokens = (session.total_tokens or 0) + sum(span.total_tokens or 0 for span in spans)
            session.total_cost = (session.total_cost or 0.0) + sum(span.cost_usd or 0.0 for span in spans)
            if latest_end:
                session.end_time = latest_end
            session.status = "running"

            db.add(session)
            for metric in effective_metrics:
                record_metric_point(db, metric)
            refresh_session_kpi(db, session_id)
            refresh_project_kpis(db, project_id)
            db.commit()

    def end_session(self, *, session_id: str, project_id: str) -> None:
        with get_session() as db:
            session = db.exec(select(SessionRecord).where(SessionRecord.session_id == session_id)).first()
            if not session:
                session = SessionRecord(
                    session_id=session_id,
                    project_id=project_id,
                    start_time=datetime.utcnow(),
                )
            session.status = "completed"
            session.end_time = session.end_time or datetime.utcnow()
            db.add(session)
            refresh_session_kpi(db, session_id)
            refresh_project_kpis(db, project_id)
            db.commit()
