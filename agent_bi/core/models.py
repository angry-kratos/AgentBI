"""AgentBI Core Models — Pydantic models for API I/O and internal data transfer."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ──────────────────────────────────────────────
#  Scanner / Onboard Models
# ──────────────────────────────────────────────

class FileInfo(BaseModel):
    """Metadata about a single scanned file."""
    path: str
    relative_path: str
    size_bytes: int
    role: str = "other"
    file_hash: Optional[str] = None
    changed: bool = True
    imports: list[str] = []
    classes: list[str] = []
    functions: list[str] = []
    decorators: list[str] = []
    snippet: str = ""  # first N lines for LLM context


class ScanResult(BaseModel):
    """Result of scanning a project directory."""
    project_path: str
    total_files: int
    files: list[FileInfo]
    scan_duration_ms: float
    changed_files: int = 0
    unchanged_files: int = 0


class AgentInfo(BaseModel):
    """Discovered agent in the target codebase."""
    name: str
    role: Optional[str] = None
    tools: list[str] = []
    file_path: str = ""
    class_name: Optional[str] = None


class ProjectAnalysis(BaseModel):
    """Result of LLM-powered project analysis."""
    framework: str  # FrameworkType value
    framework_confidence: float = 0.0
    llm_provider: str = "unknown"  # LLMProvider value
    agents: list[AgentInfo] = []
    tools: list[str] = []
    entry_point: Optional[str] = None
    communication_pattern: Optional[str] = None  # sequential, hierarchical, parallel, blackboard
    summary: str = ""
    raw_llm_response: Optional[str] = None


class OnboardRequest(BaseModel):
    """API request to onboard a project."""
    project_path: str
    framework_override: Optional[str] = None  # CLI fallback: skip LLM, use this framework
    llm_provider_override: Optional[str] = None


class OnboardResponse(BaseModel):
    """API response after onboarding."""
    project_id: str
    project_name: str
    analysis: ProjectAnalysis
    connector_path: str
    connector_preview: str = ""  # first 50 lines
    status: str = "success"
    message: str = ""


class ProjectRegistrationRequest(BaseModel):
    """API request for direct package-based project registration."""
    name: str
    path: str
    framework: str = "pypi_sdk"
    llm_provider: str = "self_hosted"
    entry_point: Optional[str] = None
    communication_pattern: Optional[str] = None
    analysis_summary: str = "Registered via package setup."


class ProjectRegistrationResponse(BaseModel):
    """API response for direct package-based project registration."""
    status: str = "success"
    project_id: str
    project_name: str
    created: bool = False


# ──────────────────────────────────────────────
#  Telemetry Models
# ──────────────────────────────────────────────

class SpanData(BaseModel):
    """A single telemetry span."""
    span_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    project_id: Optional[str] = None
    parent_span_id: Optional[str] = None
    span_type: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_ms: Optional[float] = None
    attributes: dict[str, Any] = {}
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    cost_usd: Optional[float] = None


class EventData(BaseModel):
    """Raw event before span aggregation."""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    span_id: Optional[str] = None
    session_id: str
    event_type: str
    timestamp: datetime
    data: dict[str, Any] = {}


class MetricData(BaseModel):
    """Lightweight metric event for exporter pipelines."""
    metric_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: Optional[str] = None
    project_id: Optional[str] = None
    name: str
    value: float
    unit: str = "1"
    metric_type: str = "counter"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    attributes: dict[str, Any] = {}


class SessionData(BaseModel):
    """Session summary."""
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    status: str = "running"
    tags: list[str] = []
    health_score: Optional[float] = None
    total_tokens: int = 0
    total_cost: float = 0.0
    span_count: int = 0


# ──────────────────────────────────────────────
#  Diagnosis Models
# ──────────────────────────────────────────────

class Finding(BaseModel):
    """Single anomaly detection finding."""
    detector: str
    severity: str
    description: str
    confidence: float = 0.0
    nodes: list[str] = []  # affected span IDs
    metrics: dict[str, Any] = {}


class DiagnosisReport(BaseModel):
    """Complete diagnosis report for a session."""
    session_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    findings: list[Finding] = []
    health_score: float = 100.0
