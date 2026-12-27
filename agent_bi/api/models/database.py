"""AgentBI v2 Database Schema — SQLModel tables for projects, sessions, spans, events, diagnosis."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import DateTime, text
from sqlmodel import Field, SQLModel, Column, TEXT, create_engine, Session as DBSession

# Timestamps are naive UTC throughout the app. Recent sqlmodel releases map a plain
# `datetime` field to a column that rejects naive values, so each column says DateTime.


# ──────────────────────────────────────────────
#  Project (onboarded codebases)
# ──────────────────────────────────────────────

class ProjectRecord(SQLModel, table=True):
    __tablename__ = "projects"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: str = Field(index=True, unique=True)
    name: str
    path: str
    framework: str = "unknown"
    llm_provider: str = "unknown"
    agents_json: str = Field(default="[]", sa_column=Column(TEXT))   # JSON list of AgentInfo
    tools_json: str = Field(default="[]", sa_column=Column(TEXT))
    entry_point: Optional[str] = None
    communication_pattern: Optional[str] = None
    connector_path: Optional[str] = None
    analysis_summary: str = Field(default="", sa_column=Column(TEXT))
    created_at: datetime = Field(default_factory=datetime.utcnow, sa_type=DateTime)
    last_scanned_at: Optional[datetime] = Field(default=None, sa_type=DateTime)

    # ── Helpers ──
    @property
    def agents(self) -> list[dict]:
        return json.loads(self.agents_json) if self.agents_json else []

    @agents.setter
    def agents(self, val: list[dict]):
        self.agents_json = json.dumps(val, default=str)

    @property
    def tools(self) -> list[str]:
        return json.loads(self.tools_json) if self.tools_json else []

    @tools.setter
    def tools(self, val: list[str]):
        self.tools_json = json.dumps(val)


# ──────────────────────────────────────────────
#  Session
# ──────────────────────────────────────────────

class SessionRecord(SQLModel, table=True):
    __tablename__ = "sessions"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(index=True, unique=True)
    project_id: str = Field(index=True)
    organization_id: str = "default"
    start_time: Optional[datetime] = Field(default=None, sa_type=DateTime)
    end_time: Optional[datetime] = Field(default=None, sa_type=DateTime)
    status: str = "running"
    tags: str = Field(default="[]", sa_column=Column(TEXT))   # JSON list
    health_score: Optional[float] = None
    dag_snapshot: Optional[str] = Field(default=None, sa_column=Column(TEXT))  # JSON
    total_tokens: int = 0
    total_cost: float = 0.0
    span_count: int = 0

    def include_span(self, start_time: Optional[datetime], end_time: Optional[datetime]) -> None:
        """Widen the session so that it covers this span."""
        first = start_time or end_time
        last = end_time or start_time
        if first and (self.start_time is None or first < self.start_time):
            self.start_time = first
        if last and (self.end_time is None or last > self.end_time):
            self.end_time = last

    @property
    def tags_list(self) -> list[str]:
        return json.loads(self.tags) if self.tags else []

    @tags_list.setter
    def tags_list(self, val: list[str]):
        self.tags = json.dumps(val)


# ──────────────────────────────────────────────
#  Span
# ──────────────────────────────────────────────

class SpanRecord(SQLModel, table=True):
    __tablename__ = "spans"

    id: Optional[int] = Field(default=None, primary_key=True)
    span_id: str = Field(index=True, unique=True)
    session_id: str = Field(index=True)
    project_id: Optional[str] = Field(default=None, index=True)
    parent_span_id: Optional[str] = None
    span_type: str
    start_time: Optional[datetime] = Field(default=None, sa_type=DateTime)
    end_time: Optional[datetime] = Field(default=None, sa_type=DateTime)
    duration_ms: Optional[float] = None
    attributes: str = Field(default="{}", sa_column=Column(TEXT))
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    cost_usd: Optional[float] = None

    @property
    def attrs(self) -> dict:
        return json.loads(self.attributes) if self.attributes else {}

    @attrs.setter
    def attrs(self, val: dict):
        self.attributes = json.dumps(val, default=str)


# ──────────────────────────────────────────────
#  Event (raw events before span aggregation)
# ──────────────────────────────────────────────

class EventRecord(SQLModel, table=True):
    __tablename__ = "events"

    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: str = Field(index=True, unique=True)
    span_id: Optional[str] = Field(default=None, index=True)
    session_id: str = Field(index=True)
    event_type: str
    timestamp: Optional[datetime] = Field(default=None, sa_type=DateTime)
    data: str = Field(default="{}", sa_column=Column(TEXT))


# ──────────────────────────────────────────────
#  Diagnosis Report
# ──────────────────────────────────────────────

class DiagnosisReportRecord(SQLModel, table=True):
    __tablename__ = "diagnosis_reports"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, sa_type=DateTime)
    findings: str = Field(default="[]", sa_column=Column(TEXT))   # JSON
    health_score: float = 100.0


class MetricPointRecord(SQLModel, table=True):
    __tablename__ = "metric_points"

    id: Optional[int] = Field(default=None, primary_key=True)
    metric_id: str = Field(index=True, unique=True)
    session_id: Optional[str] = Field(default=None, index=True)
    project_id: Optional[str] = Field(default=None, index=True)
    metric_name: str = Field(index=True)
    metric_type: str = "counter"
    unit: str = "1"
    value: float = 0.0
    timestamp: datetime = Field(default_factory=datetime.utcnow, index=True, sa_type=DateTime)
    attributes_json: str = Field(default="{}", sa_column=Column(TEXT))

    @property
    def attrs(self) -> dict[str, Any]:
        return json.loads(self.attributes_json) if self.attributes_json else {}


class MetricRollupMinuteRecord(SQLModel, table=True):
    __tablename__ = "metric_rollups_minute"

    id: Optional[int] = Field(default=None, primary_key=True)
    bucket_start: datetime = Field(index=True, sa_type=DateTime)
    project_id: Optional[str] = Field(default=None, index=True)
    session_id: Optional[str] = Field(default=None, index=True)
    metric_name: str = Field(index=True)
    dimensions_json: str = Field(default="{}", sa_column=Column(TEXT))
    point_count: int = 0
    value_sum: float = 0.0
    value_min: Optional[float] = None
    value_max: Optional[float] = None

    @property
    def dimensions(self) -> dict[str, Any]:
        return json.loads(self.dimensions_json) if self.dimensions_json else {}


class MetricRollupHourRecord(SQLModel, table=True):
    __tablename__ = "metric_rollups_hour"

    id: Optional[int] = Field(default=None, primary_key=True)
    bucket_start: datetime = Field(index=True, sa_type=DateTime)
    project_id: Optional[str] = Field(default=None, index=True)
    session_id: Optional[str] = Field(default=None, index=True)
    metric_name: str = Field(index=True)
    dimensions_json: str = Field(default="{}", sa_column=Column(TEXT))
    point_count: int = 0
    value_sum: float = 0.0
    value_min: Optional[float] = None
    value_max: Optional[float] = None

    @property
    def dimensions(self) -> dict[str, Any]:
        return json.loads(self.dimensions_json) if self.dimensions_json else {}


class SessionKPIRecord(SQLModel, table=True):
    __tablename__ = "session_kpis"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(index=True, unique=True)
    project_id: str = Field(index=True)
    agent_runs: int = 0
    workflow_runs: int = 0
    llm_calls: int = 0
    tool_calls: int = 0
    error_count: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    avg_ttft_ms: Optional[float] = None
    avg_generation_ms: Optional[float] = None
    session_duration_ms: Optional[float] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_type=DateTime)


class AgentKPIRecord(SQLModel, table=True):
    __tablename__ = "agent_kpis"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: str = Field(index=True)
    agent_name: str = Field(index=True)
    runs: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    avg_latency_ms: Optional[float] = None
    avg_ttft_ms: Optional[float] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_type=DateTime)


class ModelKPIRecord(SQLModel, table=True):
    __tablename__ = "model_kpis"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: str = Field(index=True)
    provider: str = Field(index=True, default="unknown")
    model_name: str = Field(index=True)
    llm_calls: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    avg_ttft_ms: Optional[float] = None
    avg_generation_ms: Optional[float] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_type=DateTime)


class DetectorHitRecord(SQLModel, table=True):
    __tablename__ = "detector_hits"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(index=True)
    project_id: Optional[str] = Field(default=None, index=True)
    detector: str = Field(index=True)
    severity: str = Field(index=True, default="INFO")
    confidence: Optional[float] = None
    description: str = Field(default="", sa_column=Column(TEXT))
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True, sa_type=DateTime)


# ──────────────────────────────────────────────
#  Scanned Files (per-project file index)
# ──────────────────────────────────────────────

class ProjectFileRecord(SQLModel, table=True):
    __tablename__ = "project_files"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: str = Field(index=True)
    file_path: str
    relative_path: str
    role: Optional[str] = None      # "agent", "tool", "config", "entry_point", "other"
    file_hash: Optional[str] = None  # for change detection
    size_bytes: int = 0
    imports_json: str = Field(default="[]", sa_column=Column(TEXT))
    classes_json: str = Field(default="[]", sa_column=Column(TEXT))


# ──────────────────────────────────────────────
#  Database engine factory
# ──────────────────────────────────────────────

_engine = None


def get_engine():
    """Get or create the database engine (singleton)."""
    global _engine
    if _engine is None:
        from agent_bi.core.config import Config
        connect_args = {}
        if Config.DATABASE_URL.startswith("sqlite"):
            db_path = Config.DATABASE_URL.replace("sqlite:///", "", 1)
            if db_path:
                Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            connect_args["check_same_thread"] = False
        _engine = create_engine(
            Config.DATABASE_URL,
            echo=False,
            connect_args=connect_args,
        )
        if Config.DATABASE_URL.startswith("sqlite"):
            with _engine.begin() as connection:
                connection.execute(text("PRAGMA journal_mode=WAL;"))
                connection.execute(text("PRAGMA synchronous=NORMAL;"))
                connection.execute(text("PRAGMA foreign_keys=ON;"))
    return _engine


def create_tables():
    """Create all tables if they don't exist."""
    engine = get_engine()
    SQLModel.metadata.create_all(engine)
    from agent_bi.api.services.migrations import apply_migrations

    apply_migrations(engine)


def get_session() -> DBSession:
    """Create a new database session."""
    create_tables()
    return DBSession(get_engine())


def reset_local_data(*, include_projects: bool = True) -> dict[str, int]:
    """Delete local runtime data while keeping the schema intact."""
    engine = get_engine()
    table_names = [
        "detector_hits",
        "diagnosis_reports",
        "metric_rollups_hour",
        "metric_rollups_minute",
        "metric_points",
        "model_kpis",
        "agent_kpis",
        "session_kpis",
        "project_files",
        "events",
        "spans",
        "sessions",
    ]
    if include_projects:
        table_names.append("projects")

    deleted_counts: dict[str, int] = {}
    with engine.begin() as connection:
        if str(engine.url).startswith("sqlite"):
            connection.execute(text("PRAGMA foreign_keys=OFF;"))
        for table_name in table_names:
            result = connection.execute(text(f"DELETE FROM {table_name};"))
            deleted_counts[table_name] = int(result.rowcount or 0)
        if str(engine.url).startswith("sqlite"):
            connection.execute(text("PRAGMA foreign_keys=ON;"))
    if str(engine.url).startswith("sqlite"):
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
            connection.execute(text("VACUUM;"))
    return deleted_counts


def _reset_engine_for_tests():
    global _engine
    if _engine is not None:
        try:
            _engine.dispose()
        except Exception:
            pass
    _engine = None
