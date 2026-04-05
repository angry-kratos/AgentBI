"""Stable API response contracts."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class PaginationMeta(BaseModel):
    total: int
    limit: int
    offset: int = 0


class SessionSummary(BaseModel):
    session_id: str
    project_id: str
    project_name: Optional[str] = None
    status: str
    health_score: Optional[float] = None
    tags: list[str] = Field(default_factory=list)
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    total_tokens: int = 0
    total_cost: float = 0.0
    span_count: int = 0
    primary_label: Optional[str] = None
    primary_agent: Optional[str] = None
    primary_model: Optional[str] = None
    llm_call_count: int = 0
    contains_instrumented_llm: bool = False


class SessionListResponse(BaseModel):
    sessions: list[SessionSummary]
    pagination: PaginationMeta


class SessionDetailResponse(BaseModel):
    session_id: str
    project_id: str
    project_name: Optional[str] = None
    organization_id: str
    status: str
    health_score: Optional[float] = None
    tags: list[str] = Field(default_factory=list)
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    total_tokens: int = 0
    total_cost: float = 0.0
    span_count: int = 0
    dag_snapshot: Optional[dict[str, Any]] = None
    primary_label: Optional[str] = None
    primary_agent: Optional[str] = None
    primary_model: Optional[str] = None
    llm_call_count: int = 0
    contains_instrumented_llm: bool = False


class SpanResponse(BaseModel):
    span_id: str
    parent_span_id: Optional[str] = None
    span_type: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    duration_ms: Optional[float] = None
    attributes: dict[str, Any] = Field(default_factory=dict)
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    cost_usd: Optional[float] = None


class SpanListResponse(BaseModel):
    spans: list[SpanResponse]
    pagination: PaginationMeta


class EventResponse(BaseModel):
    event_id: str
    span_id: Optional[str] = None
    event_type: str
    timestamp: Optional[str] = None
    data: dict[str, Any] = Field(default_factory=dict)


class EventListResponse(BaseModel):
    events: list[EventResponse]
    pagination: PaginationMeta


class DiagnosisResponse(BaseModel):
    findings: list[dict[str, Any]] = Field(default_factory=list)
    health_score: Optional[float] = None
    created_at: Optional[str] = None


class ActionResponse(BaseModel):
    status: str
    message: Optional[str] = None


class ProjectSummary(BaseModel):
    project_id: str
    name: str
    path: str
    framework: Optional[str] = None
    llm_provider: Optional[str] = None
    agents: list[dict[str, Any]] = Field(default_factory=list)
    connector_path: Optional[str] = None
    created_at: Optional[str] = None


class ProjectListResponse(BaseModel):
    projects: list[ProjectSummary]


class ProjectDetailResponse(BaseModel):
    project_id: str
    name: str
    path: str
    framework: Optional[str] = None
    llm_provider: Optional[str] = None
    agents: list[dict[str, Any]] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    entry_point: Optional[str] = None
    communication_pattern: Optional[str] = None
    connector_path: Optional[str] = None
    analysis_summary: str = ""
    created_at: Optional[str] = None
    last_scanned_at: Optional[str] = None


class AnalyticsResponse(BaseModel):
    cost_by_model: list[dict[str, Any]]
    cost_by_agent: list[dict[str, Any]]
    tool_calls_series: list[dict[str, Any]]
    total_cost: float
    total_tokens: int
    session_count: int
    active_agents: int


class StatsResponse(BaseModel):
    total_sessions: int
    total_spans: int
    total_tokens: int
    total_cost: float
    avg_health_score: Optional[float] = None
    avg_latency: float
    status_distribution: dict[str, int]
    anomaly_count: int
    span_type_distribution: dict[str, int]
    trend_data: list[dict[str, Any]]


class SafetyAnomaliesResponse(BaseModel):
    anomalies: list[dict[str, Any]]
    total_anomalies: int
    critical_count: int
    warning_count: int
    distribution: dict[str, int]


class DiagnosticsHealthResponse(BaseModel):
    health_score: float
    radar: list[dict[str, Any]]
    avg_latency_ms: float
    cost_per_1k_tokens: float
    safety_violations: int
    reliability_index: float
    node_failures: list[dict[str, Any]]
    rca_summary: str


class OverviewKPIResponse(BaseModel):
    total_sessions: int
    total_projects: int
    total_tokens: int
    total_cost: float
    avg_health_score: Optional[float] = None
    avg_session_duration_ms: float = 0.0
    avg_ttft_ms: Optional[float] = None
    anomaly_rate: float = 0.0
    active_agents: int = 0
    active_models: int = 0


class TTFTAnalyticsResponse(BaseModel):
    summary: dict[str, Any]
    distribution: list[dict[str, Any]]
    leaderboard: list[dict[str, Any]]


class AgentScorecardResponse(BaseModel):
    agents: list[dict[str, Any]]


class ModelScorecardResponse(BaseModel):
    models: list[dict[str, Any]]
