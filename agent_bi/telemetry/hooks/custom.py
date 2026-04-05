"""Custom tracing decorators for manual instrumentation."""

from __future__ import annotations

import contextvars
import functools
import inspect
import time
import uuid
from typing import Any, Optional

from agent_bi.core.enums import EventType, SpanType
from agent_bi.telemetry.collector import get_collector
from agent_bi.telemetry.core.semconv import (
    normalize_agent_attributes,
    normalize_operation_attributes,
    normalize_task_attributes,
    normalize_tool_attributes,
    normalize_workflow_attributes,
)
from agent_bi.telemetry.events import create_span, create_structured_event

_current_span_id: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "agentbi_current_span_id",
    default=None,
)

_EVENT_TYPE_MAP: dict[str, tuple[EventType, EventType]] = {
    "agent": (EventType.AGENT_START, EventType.AGENT_END),
    "task": (EventType.TASK_START, EventType.TASK_END),
    "workflow": (EventType.WORKFLOW_START, EventType.WORKFLOW_END),
    "operation": (EventType.OPERATION_START, EventType.OPERATION_END),
    "tool": (EventType.TOOL_INVOCATION, EventType.TOOL_RESULT),
}


def _record_event_if_supported(collector, event) -> None:
    if hasattr(collector, "record_event"):
        collector.record_event(event)


def _serialize_call(args: tuple[Any, ...], kwargs: dict[str, Any]) -> str:
    payload = str(args[1:]) if len(args) > 1 else str(kwargs)
    return payload[:200]


def _semantic_attributes(kind: str, entity_name: str, args: tuple[Any, ...], kwargs: dict[str, Any], extra_attributes: Optional[dict[str, Any]]) -> dict[str, Any]:
    if kind == "agent":
        return normalize_agent_attributes(
            name=entity_name,
            role=None if not extra_attributes else extra_attributes.get("role"),
            turn_index=None if not extra_attributes else extra_attributes.get("turn_index"),
        )
    if kind == "task":
        return normalize_task_attributes(name=entity_name)
    if kind == "workflow":
        return normalize_workflow_attributes(
            name=entity_name,
            workflow_type=None if not extra_attributes else extra_attributes.get("workflow_type"),
            communication_pattern=None if not extra_attributes else extra_attributes.get("communication_pattern"),
            memory_type=None if not extra_attributes else extra_attributes.get("memory_type"),
            output_image_count=None if not extra_attributes else extra_attributes.get("output_image_count"),
            output_file_count=None if not extra_attributes else extra_attributes.get("output_file_count"),
            output_audio_duration_ms=None if not extra_attributes else extra_attributes.get("output_audio_duration_ms"),
        )
    if kind == "operation":
        return normalize_operation_attributes(name=entity_name)
    if kind == "tool":
        return normalize_tool_attributes(name=entity_name, arguments={"args": args, "kwargs": kwargs})
    return {}


def _decorate(
    *,
    span_type: SpanType,
    name: str | None = None,
    kind: str,
    attr_name: str,
    extra_attributes: Optional[dict[str, Any]] = None,
):
    def decorator(func):
        entity_name = name or func.__name__

        def _build_attrs(args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
            start_time = time.time()
            attrs = {
                "function": func.__name__,
                "args": _serialize_call(args, kwargs),
            }
            attrs.update(_semantic_attributes(kind, entity_name, args, kwargs, extra_attributes))
            if extra_attributes:
                attrs.update(extra_attributes)
            return attrs, start_time

        def _begin_call(collector, span_id: str, parent_span_id: str | None, attrs: dict[str, Any]) -> None:
            start_event_type, _ = _EVENT_TYPE_MAP[kind]
            _record_event_if_supported(
                collector,
                create_structured_event(
                    session_id=collector.session_id,
                    event_type=start_event_type,
                    span_id=span_id,
                    parent_span_id=parent_span_id,
                    attributes=attrs,
                    context={attr_name: entity_name},
                ),
            )

        def _finish_call(
            collector,
            *,
            span_id: str,
            parent_span_id: str | None,
            attrs: dict[str, Any],
            start_time: float,
            token,
        ) -> None:
            _, end_event_type = _EVENT_TYPE_MAP[kind]
            _current_span_id.reset(token)
            end_time = time.time()
            span = create_span(
                session_id=collector.session_id,
                span_type=span_type,
                start_time=start_time,
                end_time=end_time,
                parent_span_id=parent_span_id,
                attributes=attrs,
            )
            span.span_id = span_id
            collector.record_span(span)
            _record_event_if_supported(
                collector,
                create_structured_event(
                    session_id=collector.session_id,
                    event_type=end_event_type,
                    span_id=span_id,
                    parent_span_id=parent_span_id,
                    attributes=attrs,
                    metrics={"duration_ms": span.duration_ms or 0.0},
                    context={attr_name: entity_name},
                ),
            )

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            collector = get_collector()
            parent_span_id = _current_span_id.get()
            span_id = str(uuid.uuid4())
            token = _current_span_id.set(span_id)
            attrs, start_time = _build_attrs(args, kwargs)

            try:
                _begin_call(collector, span_id, parent_span_id, attrs)
                result = func(*args, **kwargs)
                attrs["status"] = "success"
                if isinstance(result, str):
                    attrs["result_preview"] = result[:300]
                if kind == "tool":
                    attrs.update(
                        normalize_tool_attributes(
                            name=entity_name,
                            arguments={"args": args, "kwargs": kwargs},
                            result=result,
                            status="success",
                        )
                    )
                return result
            except Exception as exc:
                attrs["status"] = "error"
                attrs["error_type"] = type(exc).__name__
                attrs["error_msg"] = str(exc)[:200]
                if kind == "tool":
                    attrs.update(
                        normalize_tool_attributes(
                            name=entity_name,
                            arguments={"args": args, "kwargs": kwargs},
                            status="error",
                        )
                )
                raise
            finally:
                _finish_call(
                    collector,
                    span_id=span_id,
                    parent_span_id=parent_span_id,
                    attrs=attrs,
                    start_time=start_time,
                    token=token,
                )

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            collector = get_collector()
            parent_span_id = _current_span_id.get()
            span_id = str(uuid.uuid4())
            token = _current_span_id.set(span_id)
            attrs, start_time = _build_attrs(args, kwargs)

            try:
                _begin_call(collector, span_id, parent_span_id, attrs)
                result = await func(*args, **kwargs)
                attrs["status"] = "success"
                if isinstance(result, str):
                    attrs["result_preview"] = result[:300]
                if kind == "tool":
                    attrs.update(
                        normalize_tool_attributes(
                            name=entity_name,
                            arguments={"args": args, "kwargs": kwargs},
                            result=result,
                            status="success",
                        )
                    )
                return result
            except Exception as exc:
                attrs["status"] = "error"
                attrs["error_type"] = type(exc).__name__
                attrs["error_msg"] = str(exc)[:200]
                if kind == "tool":
                    attrs.update(
                        normalize_tool_attributes(
                            name=entity_name,
                            arguments={"args": args, "kwargs": kwargs},
                            status="error",
                        )
                    )
                raise
            finally:
                _finish_call(
                    collector,
                    span_id=span_id,
                    parent_span_id=parent_span_id,
                    attrs=attrs,
                    start_time=start_time,
                    token=token,
                )

        if inspect.iscoroutinefunction(func):
            return async_wrapper
        return wrapper

    return decorator


def trace_agent(name: str, role: Optional[str] = None):
    """Backward-compatible alias for agent tracing."""
    extra = {"role": role} if role else None
    return _decorate(
        span_type=SpanType.AGENT_STEP,
        name=name,
        kind="agent",
        attr_name="agent_name",
        extra_attributes=extra,
    )


def trace_tool(name: str):
    """Backward-compatible alias for tool tracing."""
    return _decorate(
        span_type=SpanType.TOOL_CALL,
        name=name,
        kind="tool",
        attr_name="tool_name",
    )


def agent(name: str | None = None, role: str | None = None):
    extra = {"role": role} if role else None
    return _decorate(
        span_type=SpanType.AGENT_STEP,
        name=name,
        kind="agent",
        attr_name="agent_name",
        extra_attributes=extra,
    )


def task(name: str | None = None):
    return _decorate(
        span_type=SpanType.TASK,
        name=name,
        kind="task",
        attr_name="task_name",
    )


def workflow(name: str | None = None):
    return _decorate(
        span_type=SpanType.WORKFLOW,
        name=name,
        kind="workflow",
        attr_name="workflow_name",
    )


def operation(name: str | None = None):
    return _decorate(
        span_type=SpanType.OPERATION,
        name=name,
        kind="operation",
        attr_name="operation_name",
    )


def tool(name: str | None = None):
    return _decorate(
        span_type=SpanType.TOOL_CALL,
        name=name,
        kind="tool",
        attr_name="tool_name",
    )


def trace(name: str | None = None):
    return operation(name=name)
