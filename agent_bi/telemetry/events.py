"""
AgentBI Telemetry — Event generation and formatting (Step 2.1)
"""
import os
import time
import uuid
from datetime import datetime
from threading import current_thread
from typing import Any, Optional

from agent_bi.core.config import Config
from agent_bi.core.enums import EventType, SpanType
from agent_bi.core.models import EventData, SpanData
from agent_bi.telemetry.core.context import current_span_id
from agent_bi.telemetry.core.tracer import record_span_snapshot


def _normalized_event_data(
    *,
    attributes: Optional[dict[str, Any]] = None,
    context: Optional[dict[str, Any]] = None,
    metrics: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    return {
        "context": context or {},
        "attributes": attributes or {},
        "metrics": metrics or {},
    }

def create_event(
    session_id: str,
    event_type: EventType,
    data: dict[str, Any],
    span_id: Optional[str] = None,
) -> EventData:
    """Create a raw event record."""
    return EventData(
        session_id=session_id,
        span_id=span_id,
        event_type=event_type.value,
        timestamp=datetime.utcnow(),
        data=data,
    )


def create_structured_event(
    *,
    session_id: str,
    event_type: EventType,
    span_id: Optional[str] = None,
    parent_span_id: Optional[str] = None,
    attributes: Optional[dict[str, Any]] = None,
    metrics: Optional[dict[str, Any]] = None,
    context: Optional[dict[str, Any]] = None,
) -> EventData:
    merged_context = {
        "project_id": Config.project_id(),
        "session_id": session_id,
        "span_id": span_id,
        "parent_span_id": parent_span_id,
    }
    if context:
        merged_context.update({k: v for k, v in context.items() if v is not None})
    return create_event(
        session_id=session_id,
        event_type=event_type,
        span_id=span_id,
        data=_normalized_event_data(
            attributes=attributes,
            metrics=metrics,
            context=merged_context,
        ),
    )

def create_span(
    session_id: str,
    span_type: SpanType,
    start_time: float,
    end_time: float,
    parent_span_id: Optional[str] = None,
    attributes: Optional[dict[str, Any]] = None,
    prompt_tokens: Optional[int] = None,
    completion_tokens: Optional[int] = None,
    cost_usd: Optional[float] = None,
) -> SpanData:
    """Create a structured span record.

    Without an explicit parent, the span belongs to the decorated function that is
    running now. This is how provider calls end up under their agent or workflow.
    """
    if parent_span_id is None:
        parent_span_id = current_span_id.get()
    total_tokens = None
    if prompt_tokens is not None or completion_tokens is not None:
        total_tokens = (prompt_tokens or 0) + (completion_tokens or 0)
        
    duration_ms = (end_time - start_time) * 1000.0
    
    # Enrich default attributes
    attrs = attributes or {}
    attrs["thread_id"] = current_thread().ident
    attrs["pid"] = os.getpid()

    record_span_snapshot(
        name=span_type.value,
        start_time_ns=int(start_time * 1_000_000_000),
        end_time_ns=int(end_time * 1_000_000_000),
        attributes={
            "session_id": session_id,
            "project_id": Config.project_id(),
            "span_type": span_type.value,
            **attrs,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "cost_usd": cost_usd,
        },
    )

    return SpanData(
        session_id=session_id,
        project_id=Config.project_id(),
        parent_span_id=parent_span_id,
        span_type=span_type.value,
        start_time=datetime.utcfromtimestamp(start_time),
        end_time=datetime.utcfromtimestamp(end_time),
        duration_ms=duration_ms,
        attributes=attrs,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        cost_usd=cost_usd,
    )
