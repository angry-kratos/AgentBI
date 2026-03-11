"""
AgentBI Telemetry — LangChain Callback Handler
"""

import time
from typing import Any, Dict, List, Optional
from uuid import UUID

from agent_bi.core.enums import SpanType
from agent_bi.telemetry.events import create_span
from agent_bi.telemetry.collector import get_collector

try:
    from langchain_core.callbacks import BaseCallbackHandler
    from langchain_core.messages import BaseMessage
    from langchain_core.outputs import LLMResult
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    class BaseCallbackHandler:
        pass


class AgentBICallbackHandler(BaseCallbackHandler):
    """Callback handler for LangChain telemetry integration."""
    
    def __init__(self):
        super().__init__()
        self.runs = {}  # Track run start times

    def on_chain_start(
        self, serialized: Dict[str, Any], inputs: Dict[str, Any], *, run_id: UUID, **kwargs: Any
    ) -> Any:
        self.runs[run_id] = {"start": time.time(), "name": serialized.get("name", "Chain")}

    def on_chain_end(self, outputs: Dict[str, Any], *, run_id: UUID, **kwargs: Any) -> Any:
        if run_id in self.runs:
            start_time = self.runs[run_id]["start"]
            name = self.runs[run_id]["name"]
            end_time = time.time()
            
            span = create_span(
                session_id=get_collector().session_id,
                span_type=SpanType.AGENT_STEP,
                start_time=start_time,
                end_time=end_time,
                attributes={"chain_name": name, "status": "success"}
            )
            get_collector().record_span(span)
            del self.runs[run_id]

    def on_chain_error(self, error: Exception, *, run_id: UUID, **kwargs: Any) -> Any:
        if run_id in self.runs:
            start_time = self.runs[run_id]["start"]
            name = self.runs[run_id]["name"]
            end_time = time.time()
            
            span = create_span(
                session_id=get_collector().session_id,
                span_type=SpanType.AGENT_STEP,
                start_time=start_time,
                end_time=end_time,
                attributes={"chain_name": name, "status": "error", "error": str(error)}
            )
            get_collector().record_span(span)
            del self.runs[run_id]

    # Note: We rely on the core provider patches (openai/anthropic) to catch LLMs,
    # so we don't strictly need on_llm_start here unless we want Langchain-specific LLM spans.
    # Same goes for tools - we could trace tools here.


def get_agentbi_callback():
    """Returns an instance of AgentBICallbackHandler if LangChain is installed."""
    if not LANGCHAIN_AVAILABLE:
        print("[AgentBI] Warning: LangChain not installed. Cannot use callback.")
        return None
    return AgentBICallbackHandler()
