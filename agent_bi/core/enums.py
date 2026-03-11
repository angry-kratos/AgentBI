"""AgentBI Core Enums — strict enumerations for all type fields."""

from enum import Enum


class FrameworkType(str, Enum):
    """Detected multi-agent framework."""
    CREWAI = "crewai"
    LANGCHAIN = "langchain"
    LANGGRAPH = "langgraph"
    AUTOGEN = "autogen"           # AG2 / AutoGen
    OPENAI_AGENTS = "openai_agents"
    AUTOGPT = "autogpt"
    AGNO = "agno"
    SMOLAGENTS = "smolagents"
    CUSTOM = "custom"
    UNKNOWN = "unknown"


class LLMProvider(str, Enum):
    """LLM provider detected or configured."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"
    AZURE_OPENAI = "azure_openai"
    GOOGLE = "google"
    COHERE = "cohere"
    MISTRAL = "mistral"
    LOCAL = "local"
    UNKNOWN = "unknown"


class SpanType(str, Enum):
    """Type of telemetry span."""
    SESSION = "SESSION"
    WORKFLOW = "WORKFLOW"
    TASK = "TASK"
    OPERATION = "OPERATION"
    AGENT_STEP = "AGENT_STEP"
    LLM_CALL = "LLM_CALL"
    TOOL_CALL = "TOOL_CALL"
    TOOL_RESULT = "TOOL_RESULT"
    MEMORY_READ = "MEMORY_READ"
    MEMORY_WRITE = "MEMORY_WRITE"
    PROMPT_COMPOSE = "PROMPT_COMPOSE"
    MESSAGE_SENT = "MESSAGE_SENT"
    MESSAGE_RECEIVED = "MESSAGE_RECEIVED"
    ERROR = "ERROR"


class EventType(str, Enum):
    """Raw event type before span aggregation."""
    WORKFLOW_START = "WORKFLOW_START"
    WORKFLOW_END = "WORKFLOW_END"
    TASK_START = "TASK_START"
    TASK_END = "TASK_END"
    OPERATION_START = "OPERATION_START"
    OPERATION_END = "OPERATION_END"
    LLM_REQUEST = "LLM_REQUEST"
    LLM_RESPONSE = "LLM_RESPONSE"
    STREAM_FIRST_TOKEN = "STREAM_FIRST_TOKEN"
    STREAM_COMPLETED = "STREAM_COMPLETED"
    TOOL_INVOCATION = "TOOL_INVOCATION"
    TOOL_RESULT = "TOOL_RESULT"
    AGENT_START = "AGENT_START"
    AGENT_END = "AGENT_END"
    MESSAGE_SENT = "MESSAGE_SENT"
    MESSAGE_RECEIVED = "MESSAGE_RECEIVED"
    MEMORY_READ = "MEMORY_READ"
    MEMORY_WRITE = "MEMORY_WRITE"
    ERROR = "ERROR"
    SESSION_START = "SESSION_START"
    SESSION_END = "SESSION_END"


class SessionStatus(str, Enum):
    """Session lifecycle status."""
    RUNNING = "running"
    COMPLETED = "completed"
    ERROR = "error"
    TIMEOUT = "timeout"


class Severity(str, Enum):
    """Diagnosis finding severity."""
    CRITICAL = "critical"
    HIGH = "high"
    WARNING = "warning"
    INFO = "info"
