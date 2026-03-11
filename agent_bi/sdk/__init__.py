"""Legacy compatibility exports for older `agent_bi.sdk` imports.

New runtime work should target `agentbi` or `agent_bi.runtime`.
"""

from agent_bi.core.enums import SpanType
from agent_bi.runtime import agent, init, operation, shutdown, task, tool, trace, workflow
from agent_bi.sdk.models import StrictSpan
from agent_bi.telemetry.providers.openai_provider import patch_openai

end_session = shutdown

__all__ = [
    "SpanType",
    "StrictSpan",
    "agent",
    "end_session",
    "init",
    "operation",
    "patch_openai",
    "shutdown",
    "task",
    "tool",
    "trace",
    "workflow",
]
