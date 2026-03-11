from __future__ import annotations

import asyncio
from types import SimpleNamespace

from agent_bi.telemetry.providers.anthropic_streaming import AnthropicStreamManagerWrapper
from agent_bi.telemetry.providers.openai_provider import _detect_provider
from agent_bi.telemetry.providers.openai_streaming import OpenAIAsyncStreamWrapper, OpenAIStreamWrapper


class FakeCollector:
    def __init__(self):
        self.session_id = "session-1"
        self.project_id = "project-1"
        self.spans = []
        self.events = []
        self.metrics = []

    def record_span(self, span):
        self.spans.append(span)

    def record_event(self, event):
        self.events.append(event)

    def record_metric(self, metric):
        self.metrics.append(metric)


def _chat_chunk(content=None, tool_calls=None, usage=None):
    delta = SimpleNamespace(content=content, tool_calls=tool_calls)
    choice = SimpleNamespace(delta=delta)
    return SimpleNamespace(choices=[choice], usage=usage)


def test_openai_sync_stream_wrapper_records_ttft_and_chunk_counts():
    collector = FakeCollector()
    usage = SimpleNamespace(prompt_tokens=10, completion_tokens=5)
    stream = iter(
        [
            _chat_chunk(content="Hel"),
            _chat_chunk(content="lo"),
            SimpleNamespace(choices=[], usage=usage),
        ]
    )
    wrapper = OpenAIStreamWrapper(
        stream,
        collector=collector,
        provider="openai",
        model="gpt-4o",
        prompt_text="hi",
        prompt_preview="hi",
    )

    result = []
    for chunk in wrapper:
        result.append(chunk)

    assert len(result) == 3
    assert len(collector.spans) == 1
    assert collector.spans[0].attributes["stream"] is True
    assert collector.spans[0].attributes["gen_ai.streaming.chunk_count"] == 3
    event_types = [event.event_type for event in collector.events]
    assert "STREAM_FIRST_TOKEN" in event_types
    assert "STREAM_COMPLETED" in event_types
    assert "LLM_RESPONSE" in event_types
    assert any(metric.name == "gen_ai.client.ttft" for metric in collector.metrics)
    assert any(metric.name == "gen_ai.client.generation.time" for metric in collector.metrics)


def test_openai_async_stream_wrapper_handles_usage_only_final_chunk():
    collector = FakeCollector()
    usage = SimpleNamespace(prompt_tokens=11, completion_tokens=7)

    class AsyncStream:
        def __init__(self):
            self.items = iter(
                [
                    _chat_chunk(content="Hi"),
                    SimpleNamespace(choices=[], usage=usage),
                ]
            )

        def __aiter__(self):
            return self

        async def __anext__(self):
            try:
                return next(self.items)
            except StopIteration:
                raise StopAsyncIteration

    async def run():
        wrapper = OpenAIAsyncStreamWrapper(
            AsyncStream(),
            collector=collector,
            provider="openai",
            model="gpt-4o",
            prompt_text="hello",
            prompt_preview="hello",
        )
        result = []
        async for chunk in wrapper:
            result.append(chunk)
        return result

    result = asyncio.run(run())
    assert len(result) == 2
    assert len(collector.spans) == 1
    assert collector.spans[0].completion_tokens == 7
    assert any(event.event_type == "STREAM_COMPLETED" for event in collector.events)


def test_anthropic_stream_manager_wrapper_records_stream_events():
    collector = FakeCollector()

    class InnerStream:
        def __init__(self):
            self.text_stream = iter(["hello", " world"])

    class Manager:
        def __enter__(self):
            return InnerStream()

        def __exit__(self, exc_type, exc_val, exc_tb):
            return False

    wrapper = AnthropicStreamManagerWrapper(
        Manager(),
        collector=collector,
        model="claude-3-5-sonnet-20240620",
        prompt_text="hi",
        prompt_preview="hi",
    )

    with wrapper as stream:
        text = "".join(list(stream.text_stream))

    assert text == "hello world"
    assert len(collector.spans) == 1
    assert any(event.event_type == "STREAM_FIRST_TOKEN" for event in collector.events)
    assert any(event.event_type == "STREAM_COMPLETED" for event in collector.events)


def test_detect_provider_marks_ollama_from_base_url():
    self_ref = SimpleNamespace(_client=SimpleNamespace(base_url="http://localhost:11434/v1"))
    assert _detect_provider((self_ref,)) == "ollama"
