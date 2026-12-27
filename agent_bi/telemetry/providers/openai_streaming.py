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


def _has_content_delta(chunk: Any) -> bool:
    return bool(
        hasattr(chunk, "choices")
        and chunk.choices
        and any(
            getattr(getattr(choice, "delta", None), "content", None)
            for choice in chunk.choices
        )
    )


def _has_tool_call_delta(chunk: Any) -> bool:
    return bool(
        hasattr(chunk, "choices")
        and chunk.choices
        and any(
            getattr(getattr(choice, "delta", None), "tool_calls", None)
            for choice in chunk.choices
        )
    )


def _extract_content(chunk: Any) -> str:
    parts: list[str] = []
    if hasattr(chunk, "choices") and chunk.choices:
        for choice in chunk.choices:
            delta = getattr(choice, "delta", None)
            content = getattr(delta, "content", None)
            if content:
                parts.append(str(content))
    return "".join(parts)


def _extract_usage(chunk: Any):
    return getattr(chunk, "usage", None)


def _record_latency_metrics(collector, *, provider: str, model: str, ttft_ms: float | None, generation_ms: float | None):
    metrics = get_core_metrics()
    if ttft_ms is not None:
        metrics["ttft"].record(ttft_ms, {"provider": provider, "model": model})
        collector.record_metric(
            MetricData(
                session_id=collector.session_id,
                project_id=collector.project_id,
                name=MetricNames.TTFT,
                value=ttft_ms,
                unit="ms",
                metric_type="histogram",
                attributes={"provider": provider, "model": model},
            )
        )
    if generation_ms is not None:
        metrics["generation_time"].record(generation_ms, {"provider": provider, "model": model})
        collector.record_metric(
            MetricData(
                session_id=collector.session_id,
                project_id=collector.project_id,
                name=MetricNames.GENERATION_TIME,
                value=generation_ms,
                unit="ms",
                metric_type="histogram",
                attributes={"provider": provider, "model": model},
            )
        )


class OpenAIStreamWrapper:
    def __init__(
        self,
        stream: Any,
        *,
        collector,
        provider: str,
        model: str,
        prompt_text: str,
        prompt_preview: str,
        start_time: float | None = None,
    ):
        self._source = stream
        self._stream = iter(stream)
        self._collector = collector
        self._provider = provider
        self._model = model
        self._prompt_text = prompt_text
        self._prompt_preview = prompt_preview
        # The request was sent before the stream object existed. Counting from here
        # would leave the server's queueing and prefill out of time to first token.
        self._start_time = time.time() if start_time is None else start_time
        self._parent_span_id = current_span_id.get()
        self._first_token_time: float | None = None
        self._usage = None
        self._chunk_count = 0
        self._content_parts: list[str] = []
        self._first_tool_call_time: float | None = None
        self._closed = False

    def __iter__(self):
        return self

    def __getattr__(self, name: str):
        # Anything AgentBI does not wrap (response, headers, ...) comes from the SDK stream.
        if name.startswith("_"):
            raise AttributeError(name)
        return getattr(self._source, name)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close(error=exc_type is not None)

    def close(self, error: bool = False) -> None:
        """Close the SDK stream and record the call, even if it was not read to the end."""
        self._finalize(error=error)
        close = getattr(self._source, "close", None)
        if close is not None:
            close()

    def __next__(self):
        try:
            chunk = next(self._stream)
            self._process_chunk(chunk)
            return chunk
        except StopIteration:
            self._finalize()
            raise
        except Exception:
            self._finalize(error=True)
            raise

    def _process_chunk(self, chunk: Any) -> None:
        self._chunk_count += 1
        usage = _extract_usage(chunk)
        if usage is not None:
            self._usage = usage

        if self._first_token_time is None and (_has_content_delta(chunk) or _has_tool_call_delta(chunk)):
            self._first_token_time = time.time()
            ttft_ms = (self._first_token_time - self._start_time) * 1000.0
            self._collector.record_event(
                create_structured_event(
                    session_id=self._collector.session_id,
                    event_type=EventType.STREAM_FIRST_TOKEN,
                    attributes={"provider": self._provider, "model": self._model},
                    metrics={"ttft_ms": ttft_ms},
                    context={"provider": self._provider, "model": self._model},
                )
            )
            _record_latency_metrics(
                self._collector,
                provider=self._provider,
                model=self._model,
                ttft_ms=ttft_ms,
                generation_ms=None,
            )
        if self._first_tool_call_time is None and _has_tool_call_delta(chunk):
            self._first_tool_call_time = time.time()

        content = _extract_content(chunk)
        if content:
            self._content_parts.append(content)

    def _finalize(self, error: bool = False) -> None:
        if self._closed:
            return
        self._closed = True

        end_time = time.time()
        response_text = "".join(self._content_parts)
        prompt_tokens = getattr(self._usage, "prompt_tokens", None) if self._usage is not None else None
        completion_tokens = getattr(self._usage, "completion_tokens", None) if self._usage is not None else None
        if prompt_tokens is None:
            prompt_tokens = count_tokens(self._prompt_text, self._model)
        if completion_tokens is None:
            completion_tokens = count_tokens(response_text, self._model)
        cost = estimate_cost(self._model, prompt_tokens, completion_tokens)

        generation_ms = None
        if self._first_token_time is not None:
            generation_ms = (end_time - self._first_token_time) * 1000.0
        first_tool_call_time_ms = None
        if self._first_tool_call_time is not None:
            first_tool_call_time_ms = (self._first_tool_call_time - self._start_time) * 1000.0

        _record_latency_metrics(
            self._collector,
            provider=self._provider,
            model=self._model,
            ttft_ms=None,
            generation_ms=generation_ms,
        )

        span = create_span(
            session_id=self._collector.session_id,
            span_type=SpanType.LLM_CALL,
            start_time=self._start_time,
            end_time=end_time,
            parent_span_id=self._parent_span_id,
            attributes={
                "function": "chat.completions.create",
                "prompt_preview": self._prompt_preview,
                **normalize_request_attributes(
                    provider=self._provider,
                    model=self._model,
                    stream=True,
                ),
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
                    first_tool_call_time_ms=first_tool_call_time_ms,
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
                    **normalize_request_attributes(provider=self._provider, model=self._model, stream=True),
                    "chunk_count": self._chunk_count,
                    "status": "error" if error else "success",
                },
                metrics={
                    "chunk_count": self._chunk_count,
                    "generation_ms": generation_ms or 0.0,
                },
                context={"provider": self._provider, "model": self._model},
            )
        )
        self._collector.record_event(
            create_structured_event(
                session_id=self._collector.session_id,
                event_type=EventType.LLM_RESPONSE,
                span_id=span.span_id,
                attributes={
                    **normalize_request_attributes(provider=self._provider, model=self._model, stream=True),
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
                context={"provider": self._provider, "model": self._model},
            )
        )


class OpenAIAsyncStreamWrapper:
    def __init__(
        self,
        stream: Any,
        *,
        collector,
        provider: str,
        model: str,
        prompt_text: str,
        prompt_preview: str,
        start_time: float | None = None,
    ):
        self._stream = stream
        self._delegate = OpenAIStreamWrapper(
            stream=[],
            collector=collector,
            provider=provider,
            model=model,
            prompt_text=prompt_text,
            prompt_preview=prompt_preview,
            start_time=start_time,
        )

    def __aiter__(self):
        return self

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        return getattr(self._stream, name)

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        await self.close(error=exc_type is not None)

    async def close(self, error: bool = False) -> None:
        self._delegate._finalize(error=error)
        close = getattr(self._stream, "close", None)
        if close is not None:
            await close()

    async def __anext__(self):
        try:
            chunk = await self._stream.__anext__()
            self._delegate._process_chunk(chunk)
            return chunk
        except StopAsyncIteration:
            self._delegate._finalize()
            raise
        except Exception:
            self._delegate._finalize(error=True)
            raise
