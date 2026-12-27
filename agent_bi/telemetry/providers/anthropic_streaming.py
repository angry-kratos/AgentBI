from __future__ import annotations

import time
from typing import Any

from agent_bi.core.enums import EventType, SpanType
from agent_bi.core.models import MetricData
from agent_bi.telemetry.core.context import current_span_id
from agent_bi.telemetry.core.meter import get_core_metrics
from agent_bi.telemetry.core.semconv import (
    MetricNames,
    normalize_request_attributes,
    normalize_response_attributes,
    normalize_streaming_attributes,
)
from agent_bi.telemetry.counter import count_tokens, estimate_cost
from agent_bi.telemetry.events import create_span, create_structured_event


def _record_metrics(collector, *, model: str, ttft_ms: float | None, generation_ms: float | None):
    metrics = get_core_metrics()
    if ttft_ms is not None:
        metrics["ttft"].record(ttft_ms, {"provider": "anthropic", "model": model})
        collector.record_metric(
            MetricData(
                session_id=collector.session_id,
                project_id=collector.project_id,
                name=MetricNames.TTFT,
                value=ttft_ms,
                unit="ms",
                metric_type="histogram",
                attributes={"provider": "anthropic", "model": model},
            )
        )
    if generation_ms is not None:
        metrics["generation_time"].record(generation_ms, {"provider": "anthropic", "model": model})
        collector.record_metric(
            MetricData(
                session_id=collector.session_id,
                project_id=collector.project_id,
                name=MetricNames.GENERATION_TIME,
                value=generation_ms,
                unit="ms",
                metric_type="histogram",
                attributes={"provider": "anthropic", "model": model},
            )
        )


class AnthropicTextStream:
    def __init__(self, iterator, owner):
        self._iterator = iter(iterator)
        self._owner = owner

    def __iter__(self):
        return self

    def __next__(self):
        try:
            text = next(self._iterator)
            self._owner.process_text(text)
            return text
        except StopIteration:
            self._owner.finalize()
            raise


class AnthropicStreamProxy:
    def __init__(self, inner, owner):
        self._inner = inner
        self.text_stream = AnthropicTextStream(getattr(inner, "text_stream", []), owner)

    def __getattr__(self, item):
        return getattr(self._inner, item)


class AnthropicStreamManagerWrapper:
    def __init__(self, manager: Any, *, collector, model: str, prompt_text: str, prompt_preview: str):
        self._manager = manager
        self._collector = collector
        self._model = model
        self._prompt_text = prompt_text
        self._prompt_preview = prompt_preview
        self._start_time = time.time()
        self._parent_span_id = current_span_id.get()
        self._first_token_time: float | None = None
        self._chunk_count = 0
        self._content_parts: list[str] = []
        self._closed = False

    def __enter__(self):
        inner = self._manager.__enter__()
        return AnthropicStreamProxy(inner, self)

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.finalize(error=exc_type is not None)
        return self._manager.__exit__(exc_type, exc_val, exc_tb)

    def process_text(self, text: str):
        self._chunk_count += 1
        if text:
            if self._first_token_time is None:
                self._first_token_time = time.time()
                ttft_ms = (self._first_token_time - self._start_time) * 1000.0
                self._collector.record_event(
                    create_structured_event(
                        session_id=self._collector.session_id,
                        event_type=EventType.STREAM_FIRST_TOKEN,
                        attributes={"provider": "anthropic", "model": self._model},
                        metrics={"ttft_ms": ttft_ms},
                        context={"provider": "anthropic", "model": self._model},
                    )
                )
                _record_metrics(self._collector, model=self._model, ttft_ms=ttft_ms, generation_ms=None)
            self._content_parts.append(text)

    def finalize(self, error: bool = False):
        if self._closed:
            return
        self._closed = True

        end_time = time.time()
        response_text = "".join(self._content_parts)
        prompt_tokens = count_tokens(self._prompt_text, "claude")
        completion_tokens = count_tokens(response_text, "claude")
        cost = estimate_cost(self._model, prompt_tokens, completion_tokens)
        generation_ms = None if self._first_token_time is None else (end_time - self._first_token_time) * 1000.0
        _record_metrics(self._collector, model=self._model, ttft_ms=None, generation_ms=generation_ms)

        span = create_span(
            session_id=self._collector.session_id,
            span_type=SpanType.LLM_CALL,
            start_time=self._start_time,
            end_time=end_time,
            parent_span_id=self._parent_span_id,
            attributes={
                "prompt_preview": self._prompt_preview,
                **normalize_request_attributes(provider="anthropic", model=self._model, stream=True),
                **normalize_response_attributes(
                    response_preview=response_text[:500],
                    status="error" if error else "success",
                ),
                **normalize_streaming_attributes(
                    chunk_count=self._chunk_count,
                    time_to_first_token_ms=None
                    if self._first_token_time is None
                    else round((self._first_token_time - self._start_time) * 1000.0, 3),
                    time_to_generate_ms=generation_ms,
                ),
            },
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_usd=cost,
        )
        self._collector.record_span(span)
        self._collector.record_event(
            create_structured_event(
                session_id=self._collector.session_id,
                event_type=EventType.STREAM_COMPLETED,
                span_id=span.span_id,
                attributes={
                    **normalize_request_attributes(provider="anthropic", model=self._model, stream=True),
                    "chunk_count": self._chunk_count,
                    "status": "error" if error else "success",
                },
                metrics={"chunk_count": self._chunk_count, "generation_ms": generation_ms or 0.0},
                context={"provider": "anthropic", "model": self._model},
            )
        )
        self._collector.record_event(
            create_structured_event(
                session_id=self._collector.session_id,
                event_type=EventType.LLM_RESPONSE,
                span_id=span.span_id,
                attributes={
                    **normalize_request_attributes(provider="anthropic", model=self._model, stream=True),
                    **normalize_response_attributes(
                        response_preview=response_text[:500],
                        status="error" if error else "success",
                    ),
                },
                metrics={
                    "duration_ms": span.duration_ms or 0.0,
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "cost_usd": cost,
                },
                context={"provider": "anthropic", "model": self._model},
            )
        )
