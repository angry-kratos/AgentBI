"""Retention cleanup and SQLite maintenance jobs."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging

from sqlalchemy import text
from sqlmodel import delete

from agent_bi.api.models.database import (
    AgentKPIRecord,
    DiagnosisReportRecord,
    EventRecord,
    MetricPointRecord,
    MetricRollupHourRecord,
    MetricRollupMinuteRecord,
    ModelKPIRecord,
    SessionKPIRecord,
    SessionRecord,
    SpanRecord,
    get_session,
)
from agent_bi.core.config import Config

logger = logging.getLogger(__name__)


def run_cleanup() -> None:
    """Delete telemetry older than `RETENTION_DAYS`."""
    cutoff = datetime.utcnow() - timedelta(days=Config.RETENTION_DAYS)
    logger.info("Starting retention cleanup", extra={"cutoff": cutoff.isoformat()})

    with get_session() as db:
        span_res = db.exec(delete(SpanRecord).where(SpanRecord.start_time < cutoff))
        event_res = db.exec(delete(EventRecord).where(EventRecord.timestamp < cutoff))
        session_res = db.exec(delete(SessionRecord).where(SessionRecord.start_time < cutoff))
        diag_res = db.exec(delete(DiagnosisReportRecord).where(DiagnosisReportRecord.created_at < cutoff))
        metric_res = db.exec(delete(MetricPointRecord).where(MetricPointRecord.timestamp < cutoff))
        minute_rollup_res = db.exec(delete(MetricRollupMinuteRecord).where(MetricRollupMinuteRecord.bucket_start < cutoff))
        hour_rollup_res = db.exec(delete(MetricRollupHourRecord).where(MetricRollupHourRecord.bucket_start < cutoff))
        session_kpi_res = db.exec(delete(SessionKPIRecord).where(SessionKPIRecord.updated_at < cutoff))
        agent_kpi_res = db.exec(delete(AgentKPIRecord).where(AgentKPIRecord.updated_at < cutoff))
        model_kpi_res = db.exec(delete(ModelKPIRecord).where(ModelKPIRecord.updated_at < cutoff))
        db.commit()

    logger.info(
        "Retention cleanup complete",
        extra={
            "spans": span_res.rowcount,
            "events": event_res.rowcount,
            "sessions": session_res.rowcount,
            "diagnosis_reports": diag_res.rowcount,
            "metric_points": metric_res.rowcount,
            "metric_rollups_minute": minute_rollup_res.rowcount,
            "metric_rollups_hour": hour_rollup_res.rowcount,
            "session_kpis": session_kpi_res.rowcount,
            "agent_kpis": agent_kpi_res.rowcount,
            "model_kpis": model_kpi_res.rowcount,
        },
    )


def compact_sqlite() -> None:
    """Run SQLite compaction commands after cleanup."""
    if not Config.DATABASE_URL.startswith("sqlite") or not Config.SQLITE_AUTO_VACUUM:
        return
    with get_session() as db:
        db.exec(text("PRAGMA wal_checkpoint(TRUNCATE)"))
        db.commit()
        raw_connection = db.connection().connection
        raw_connection.execute("VACUUM")
    logger.info("SQLite compaction complete")


def run_maintenance() -> None:
    run_cleanup()
    compact_sqlite()


if __name__ == "__main__":
    run_maintenance()
