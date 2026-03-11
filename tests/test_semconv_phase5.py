from __future__ import annotations

from types import SimpleNamespace

import agent_bi
from agent_bi.telemetry.core.semconv import (
    SpanAttributes,
    normalize_request_attributes,
    normalize_response_attributes,
)
from agent_bi.telemetry.hooks import custom
from agent_bi.telemetry.providers.openai_streaming import OpenAIStreamWrapper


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


def test_request_semconv_normalizes_openai_and_anthropic_shapes():
    openai_attrs = normalize_request_attributes(
        provider="openai",
        model="gpt-4o",
        temperature=0.2,
        top_p=0.9,
        max_tokens=256,
        stop="END",
        stream=True,
    )
    anthropic_attrs = normalize_request_attributes(
        provider="anthropic",
        model="claude-3-5-sonnet",
        max_tokens=512,
        stop=["A", "B"],
        stream=False,
    )

    assert openai_attrs[SpanAttributes.LLM_REQUEST_PROVIDER] == "openai"
    assert openai_attrs[SpanAttributes.LLM_REQUEST_MODEL] == "gpt-4o"
    assert openai_attrs[SpanAttributes.LLM_REQUEST_STOP_SEQUENCES] == ["END"]
    assert openai_attrs[SpanAttributes.LLM_REQUEST_STREAMING] is True
    assert anthropic_attrs[SpanAttributes.LLM_REQUEST_PROVIDER] == "anthropic"
    assert anthropic_attrs[SpanAttributes.LLM_REQUEST_MAX_TOKENS] == 512
    assert anthropic_attrs[SpanAttributes.LLM_REQUEST_STOP_SEQUENCES] == ["A", "B"]


def test_response_semconv_captures_finish_reason_and_system_fingerprint():
    attrs = normalize_response_attributes(
        response_id="resp_123",
        finish_reason="stop",
        stop_reason="end_turn",
        system_fingerprint="fp_abc",
        response_preview="hello world",
        status="success",
    )

    assert attrs[SpanAttributes.LLM_RESPONSE_ID] == "resp_123"
    assert attrs[SpanAttributes.LLM_RESPONSE_FINISH_REASON] == "stop"
    assert attrs[SpanAttributes.LLM_RESPONSE_STOP_REASON] == "end_turn"
    assert attrs[SpanAttributes.LLM_RESPONSE_SYSTEM_FINGERPRINT] == "fp_abc"
    assert attrs["response_preview"] == "hello world"
    assert attrs["status"] == "success"


def test_tool_decorator_records_normalized_tool_semantics(monkeypatch):
    fake_collector = FakeCollector()
    monkeypatch.setattr(custom, "get_collector", lambda: fake_collector)

    @agent_bi.tool(name="calculator")
    def calculator(expression: str):
        return {"result": 42, "expression": expression}

    result = calculator("6*7")

    assert result["result"] == 42
    span = fake_collector.spans[0]
    assert span.attributes[SpanAttributes.TOOL_NAME] == "calculator"
    assert span.attributes[SpanAttributes.TOOL_ARGUMENTS_HASH]
    assert span.attributes[SpanAttributes.TOOL_ARGUMENTS_PREVIEW]
    assert span.attributes[SpanAttributes.TOOL_RESULT_PREVIEW]
    assert span.attributes[SpanAttributes.TOOL_STATUS] == "success"


def test_openai_stream_wrapper_records_phase5_streaming_semconv():
    collector = FakeCollector()
    usage = SimpleNamespace(prompt_tokens=10, completion_tokens=5)
    stream = iter(
        [
            _chat_chunk(tool_calls=[{"id": "tool_1"}]),
            _chat_chunk(content="done"),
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

    list(wrapper)

    span = collector.spans[0]
    assert span.attributes[SpanAttributes.LLM_REQUEST_PROVIDER] == "openai"
    assert span.attributes[SpanAttributes.LLM_REQUEST_MODEL] == "gpt-4o"
    assert span.attributes[SpanAttributes.LLM_REQUEST_STREAMING] is True
    assert span.attributes[SpanAttributes.LLM_STREAMING_CHUNK_COUNT] == 3
    assert span.attributes[SpanAttributes.LLM_STREAMING_TIME_TO_FIRST_TOKEN] is not None
    assert span.attributes[SpanAttributes.LLM_STREAMING_FIRST_TOOL_CALL_TIME] is not None
