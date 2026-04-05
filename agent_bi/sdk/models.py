from enum import Enum
from typing import Any, Dict, Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
import uuid

class SpanType(str, Enum):
    AGENT_STEP = "AGENT_STEP"
    LLM_CALL = "LLM_CALL"
    TOOL_CALL = "TOOL_CALL"
    MEMORY_READ = "MEMORY_READ"
    MEMORY_WRITE = "MEMORY_WRITE"
    PROMPT_COMPOSE = "PROMPT_COMPOSE"
    ARTIFACT_CHANGE = "ARTIFACT_CHANGE"
    MESSAGE = "MESSAGE"
    ERROR = "ERROR"

class StrictSpan(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    span_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    parent_span_id: Optional[str] = None
    session_id: str
    project_id: str
    organization_id: str
    span_type: SpanType
    start_time: datetime = Field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    attributes: Dict[str, Any] = Field(default_factory=dict)

class SessionInfo(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str
    organization_id: str
    start_time: datetime = Field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    status: str = "running"
    tags: list[str] = Field(default_factory=list)
