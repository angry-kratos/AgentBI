from __future__ import annotations

import contextvars
from typing import Any

_runtime_context: contextvars.ContextVar[dict[str, Any]] = contextvars.ContextVar(
    "agentbi_runtime_context",
    default={},
)

# The span of the decorated function that is running now, if any.
current_span_id: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "agentbi_current_span_id",
    default=None,
)


def set_runtime_context(**values: Any) -> dict[str, Any]:
    current = dict(_runtime_context.get())
    current.update({k: v for k, v in values.items() if v is not None})
    _runtime_context.set(current)
    return current


def get_runtime_context() -> dict[str, Any]:
    return dict(_runtime_context.get())
