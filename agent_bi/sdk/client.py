"""Legacy telemetry client kept for backward compatibility only.

Do not add new runtime behavior here. The canonical runtime lives in
`agent_bi.runtime` and is re-exported through `agentbi`.
"""

import os
import uuid
import inspect
from functools import wraps
from typing import Any, Callable, Dict, Optional, TypeVar
import json
import logging
from datetime import datetime
import contextvars

from .models import StrictSpan, SpanType, SessionInfo
from .dispatcher import BackgroundDispatcher

F = TypeVar('F', bound=Callable[..., Any])
logger = logging.getLogger(__name__)

class TelemetryClient:
    def __init__(self):
        self._dispatcher: Optional[BackgroundDispatcher] = None
        self._session: Optional[SessionInfo] = None
        
        # Async-safe context variables for span hierarchy
        self._current_span_id = contextvars.ContextVar('current_span_id', default=None)
        
    def init(self, project_id: str, organization_id: str, api_url: str = "http://localhost:8000"):
        """Initialize the telemetry client and begin a session."""
        self._dispatcher = BackgroundDispatcher(endpoint_url=api_url)
        self._session = SessionInfo(
            project_id=project_id,
            organization_id=organization_id,
        )
        
        logger.info(f"Initialized AgentBI telemetry session {self._session.session_id}")
        # Note: In a complete implementation we would trigger an API call to create the session here

    def flush(self):
        if self._dispatcher:
            self._dispatcher._flush_remaining()
            
    def end_session(self, status: str = "completed"):
        if not self._session:
            return
        
        self._session.status = status
        self._session.end_time = datetime.utcnow()
        # Note: In a complete implementation we would trigger an API call to close the session here
        self.flush()

    def record_span(
        self, 
        span_type: SpanType, 
        start_time: datetime,
        end_time: datetime,
        attributes: Dict[str, Any],
        parent_id: Optional[str] = None
    ):
        """Records a strictly structured span into the dispatcher."""
        if not self._session or not self._dispatcher:
            # We silently drop metrics if not initialized, preventing host app crash
            return
            
        span = StrictSpan(
            session_id=self._session.session_id,
            project_id=self._session.project_id,
            organization_id=self._session.organization_id,
            span_type=span_type,
            parent_span_id=parent_id or self._current_span_id.get(),
            start_time=start_time,
            end_time=end_time,
            attributes=attributes
        )
        self._dispatcher.enqueue(span)

    # --- Decorators ---

    def _decorator_loop(self, span_type: SpanType, attributes_extractor=None):
        def decorator(func: F) -> F:
            @wraps(func)
            def sync_wrapper(*args, **kwargs):
                start = datetime.utcnow()
                span_id = str(uuid.uuid4())
                parent_id = self._current_span_id.get()
                
                # Push span ID to context so descendants attach correctly
                token = self._current_span_id.set(span_id)
                
                error = None
                result = None
                try:
                    result = func(*args, **kwargs)
                    return result
                except Exception as e:
                    error = str(e)
                    raise e
                finally:
                    # Pop context
                    self._current_span_id.reset(token)
                    
                    end = datetime.utcnow()
                    attrs = {"function": func.__name__}
                    
                    # Ensure args are serializable
                    try:
                        attrs["args"] = str(args)
                        attrs["kwargs"] = str(kwargs)
                    except:
                        attrs["args"] = "unserializable"
                        
                    if error:
                        attrs["error"] = error
                        
                    if attributes_extractor:
                        try:
                            attrs.update(attributes_extractor(result))
                        except:
                            pass
                            
                    self.record_span(
                        span_type=span_type,
                        start_time=start,
                        end_time=end,
                        attributes=attrs,
                        parent_id=parent_id
                    )
                    
            return sync_wrapper # type: ignore
        return decorator

    def agent(self):
        return self._decorator_loop(SpanType.AGENT_STEP)
        
    def tool(self):
        return self._decorator_loop(SpanType.TOOL_CALL)

# Global singleton
_client = TelemetryClient()

def init(*args, **kwargs):
    _client.init(*args, **kwargs)

def end_session(*args, **kwargs):
    _client.end_session(*args, **kwargs)

def agent():
    return _client.agent()

def tool():
    return _client.tool()
