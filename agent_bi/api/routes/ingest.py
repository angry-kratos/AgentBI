"""Telemetry ingestion routes."""

from __future__ import annotations

import json
import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException
from sqlmodel import select

from agent_bi.api.models.database import EventRecord, SessionRecord, SpanRecord, get_session
from agent_bi.api.routes.common import parse_datetime

router = APIRouter()


@router.post("/v1/ingest")
async def ingest_spans(payload: dict):
    """Receive a batch of spans or events from a connector."""
    session_id = payload.get("session_id")
    project_id = payload.get("project_id", "default")
    org_id = payload.get("organization_id", "default")

    if not session_id:
        raise HTTPException(400, "session_id required")

    spans = payload.get("spans", [])
    events = payload.get("events", [])
    if not spans and not events:
        raise HTTPException(400, "No spans or events to ingest")

    with get_session() as db:
        last_span_end = None
        session = db.exec(select(SessionRecord).where(SessionRecord.session_id == session_id)).first()

        if not session:
            session = SessionRecord(
                session_id=session_id,
                project_id=project_id,
                organization_id=org_id,
                start_time=datetime.utcnow(),
                status="running",
            )
            db.add(session)

        inserted = 0
        for item in spans:
            span = SpanRecord(
                span_id=item.get("span_id", str(uuid.uuid4())),
                session_id=session_id,
                project_id=project_id,
                parent_span_id=item.get("parent_span_id"),
                span_type=item.get("span_type", "AGENT_STEP"),
                start_time=parse_datetime(item.get("start_time")),
                end_time=parse_datetime(item.get("end_time")),
                duration_ms=item.get("duration_ms"),
                attributes=json.dumps(item.get("attributes", {}), default=str),
                prompt_tokens=item.get("prompt_tokens"),
                completion_tokens=item.get("completion_tokens"),
                total_tokens=item.get("total_tokens"),
                cost_usd=item.get("cost_usd"),
            )
            last_span_end = span.end_time or span.start_time or last_span_end
            db.add(span)
            inserted += 1

        for item in events:
            db.add(
                EventRecord(
                    event_id=item.get("event_id", str(uuid.uuid4())),
                    span_id=item.get("span_id"),
                    session_id=session_id,
                    event_type=item.get("event_type", "UNKNOWN"),
                    timestamp=parse_datetime(item.get("timestamp")),
                    data=json.dumps(item.get("data", {}), default=str),
                )
            )

        session.span_count = (session.span_count or 0) + inserted
        session.total_tokens = (session.total_tokens or 0) + sum(item.get("total_tokens", 0) or 0 for item in spans)
        session.total_cost = (session.total_cost or 0) + sum(item.get("cost_usd", 0) or 0 for item in spans)
        if last_span_end:
            session.end_time = last_span_end
        session.status = "running"

        db.commit()

    return {"status": "ok", "inserted": inserted}
