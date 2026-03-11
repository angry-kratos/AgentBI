from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import text
from sqlmodel import Session


SCHEMA_VERSION = 3


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    sql: tuple[str, ...]


MIGRATIONS: tuple[Migration, ...] = (
    Migration(
        version=1,
        name="baseline_schema_tracking",
        sql=(),
    ),
    Migration(
        version=2,
        name="metrics_native_tables",
        sql=(),
    ),
    Migration(
        version=3,
        name="sqlite_reliability_indexes",
        sql=(
            "CREATE INDEX IF NOT EXISTS idx_spans_session_start ON spans(session_id, start_time)",
            "CREATE INDEX IF NOT EXISTS idx_events_session_timestamp ON events(session_id, timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_metric_points_project_name_time ON metric_points(project_id, metric_name, timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_metric_rollups_hour_project_name_bucket ON metric_rollups_hour(project_id, metric_name, bucket_start)",
            "CREATE INDEX IF NOT EXISTS idx_metric_rollups_minute_project_name_bucket ON metric_rollups_minute(project_id, metric_name, bucket_start)",
            "CREATE INDEX IF NOT EXISTS idx_session_kpis_project ON session_kpis(project_id)",
            "CREATE INDEX IF NOT EXISTS idx_agent_kpis_project_agent ON agent_kpis(project_id, agent_name)",
            "CREATE INDEX IF NOT EXISTS idx_model_kpis_project_provider_model ON model_kpis(project_id, provider, model_name)",
        ),
    ),
)


def ensure_schema_migrations_table(session: Session) -> None:
    session.connection().execute(
        text(
            """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
        """
        )
    )


def current_schema_version(session: Session) -> int:
    ensure_schema_migrations_table(session)
    result = session.connection().execute(text("SELECT COALESCE(MAX(version), 0) FROM schema_migrations")).scalar()
    return int(result or 0)


def apply_migrations(engine) -> int:
    applied = 0
    with Session(engine) as session:
        ensure_schema_migrations_table(session)
        current = current_schema_version(session)
        for migration in MIGRATIONS:
            if migration.version <= current:
                continue
            for statement in migration.sql:
                session.connection().execute(text(statement))
            session.connection().execute(
                text("INSERT INTO schema_migrations(version, name, applied_at) VALUES (:version, :name, :applied_at)"),
                {
                    "version": migration.version,
                    "name": migration.name,
                    "applied_at": datetime.utcnow().isoformat(),
                },
            )
            applied += 1
        session.commit()
    return applied
