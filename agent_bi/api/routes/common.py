"""Shared helpers for API routes."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlmodel import select

from agent_bi.api.models.database import SessionRecord, SpanRecord
from agent_bi.core.config import Config


def parse_datetime(value):
    """Return a naive UTC datetime, which is what every table stores."""
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if not isinstance(value, datetime):
        return None
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def close_stale_sessions(db) -> None:
    """Mark sessions as completed if the client disappeared without an end event."""
    cutoff = datetime.utcnow() - timedelta(seconds=Config.SESSION_STALE_TIMEOUT_SECONDS)
    running_sessions = db.exec(select(SessionRecord).where(SessionRecord.status == "running")).all()

    for session in running_sessions:
        latest_span = db.exec(
            select(SpanRecord)
            .where(SpanRecord.session_id == session.session_id)
            .order_by(SpanRecord.end_time.desc(), SpanRecord.start_time.desc())
        ).first()

        last_activity = None
        if latest_span:
            last_activity = latest_span.end_time or latest_span.start_time
        if last_activity is None:
            last_activity = session.start_time

        if last_activity and last_activity < cutoff:
            session.status = "completed"
            session.end_time = last_activity
            db.add(session)

    db.commit()
