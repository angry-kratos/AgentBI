"""Runs the real OpenAI client against a small local server and checks what AgentBI records."""

from __future__ import annotations

import asyncio
import json
import threading
import time
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from openai import AsyncOpenAI, OpenAI

import agentbi
from agent_bi.telemetry.providers import openai_provider

SERVER_DELAY_S = 0.3


class _FakeOpenAI(BaseHTTPRequestHandler):
    """Waits SERVER_DELAY_S before sending anything, like a server doing prefill."""

    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        time.sleep(SERVER_DELAY_S)
        self.send_response(200)
        if not body.get("stream"):
            payload = json.dumps(
                {
                    "id": "1",
                    "object": "chat.completion",
                    "created": 1,
                    "model": body["model"],
                    "choices": [
                        {"index": 0, "message": {"role": "assistant", "content": "hello"}, "finish_reason": "stop"}
                    ],
                    "usage": {"prompt_tokens": 7, "completion_tokens": 3, "total_tokens": 10},
                }
            ).encode()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for text in ("hel", "lo"):
            chunk = {
                "id": "1",
                "object": "chat.completion.chunk",
                "created": 1,
                "model": body["model"],
                "choices": [{"index": 0, "delta": {"content": text}, "finish_reason": None}],
            }
            self.wfile.write(b"data: " + json.dumps(chunk).encode() + b"\n\n")
        self.wfile.write(b"data: [DONE]\n\n")


class _Collector:
    session_id = "session-1"
    project_id = "project-1"

    def __init__(self):
        self.spans, self.events, self.metrics = [], [], []

    def record_span(self, span):
        self.spans.append(span)

    def record_event(self, event):
        self.events.append(event)

    def record_metric(self, metric):
        self.metrics.append(metric)

    def llm_span(self):
        return next(span for span in self.spans if span.span_type == "LLM_CALL")

    def workflow_span(self):
        return next(span for span in self.spans if span.span_type == "WORKFLOW")


@pytest.fixture
def base_url():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _FakeOpenAI)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/v1"
    server.shutdown()
    server.server_close()


@pytest.fixture
def collector(monkeypatch):
    from openai.resources.chat.completions import AsyncCompletions, Completions

    fake = _Collector()
    # Put the SDK methods back afterwards so other tests see the unpatched client.
    monkeypatch.setattr(Completions, "create", Completions.create)
    monkeypatch.setattr(AsyncCompletions, "create", AsyncCompletions.create)
    monkeypatch.setattr(openai_provider, "_patched", False)
    monkeypatch.setattr(openai_provider, "get_collector", lambda: fake)
    monkeypatch.setattr("agent_bi.telemetry.hooks.custom.get_collector", lambda: fake)
    openai_provider.patch_openai()
    return fake


REQUEST = {"model": "gpt-4o-mini", "messages": [{"role": "user", "content": "hi"}]}


def test_llm_call_is_a_child_of_the_decorated_function(collector, base_url):
    client = OpenAI(api_key="test", base_url=base_url)

    @agentbi.workflow(name="W")
    def run():
        return client.chat.completions.create(**REQUEST).choices[0].message.content

    assert run() == "hello"
    assert collector.llm_span().parent_span_id == collector.workflow_span().span_id


def test_stream_keeps_the_parent_of_the_function_that_opened_it(collector, base_url):
    client = OpenAI(api_key="test", base_url=base_url)

    @agentbi.workflow(name="W")
    def run():
        return client.chat.completions.create(stream=True, **REQUEST)

    assert "".join(chunk.choices[0].delta.content for chunk in run()) == "hello"
    assert collector.llm_span().parent_span_id == collector.workflow_span().span_id


def test_ttft_includes_the_wait_before_the_response_starts(collector, base_url):
    client = OpenAI(api_key="test", base_url=base_url)
    list(client.chat.completions.create(stream=True, **REQUEST))
    ttft_ms = collector.llm_span().attributes["gen_ai.streaming.time_to_first_token"]
    assert ttft_ms >= SERVER_DELAY_S * 1000


def test_async_ttft_includes_the_wait_before_the_response_starts(collector, base_url):
    async def run():
        async with AsyncOpenAI(api_key="test", base_url=base_url) as client:
            async for _ in await client.chat.completions.create(stream=True, **REQUEST):
                pass

    asyncio.run(run())
    ttft_ms = collector.llm_span().attributes["gen_ai.streaming.time_to_first_token"]
    assert ttft_ms >= SERVER_DELAY_S * 1000


def test_stream_still_works_as_a_context_manager(collector, base_url):
    client = OpenAI(api_key="test", base_url=base_url)
    with client.chat.completions.create(stream=True, **REQUEST) as stream:
        next(stream)
    # Leaving early still records the call.
    assert collector.llm_span().attributes["gen_ai.streaming.chunk_count"] == 1


def test_async_stream_still_works_as_a_context_manager(collector, base_url):
    async def run():
        async with AsyncOpenAI(api_key="test", base_url=base_url) as client:
            async with await client.chat.completions.create(stream=True, **REQUEST) as stream:
                async for _ in stream:
                    break

    asyncio.run(run())
    assert collector.llm_span().attributes["gen_ai.streaming.chunk_count"] == 1


def test_span_times_are_utc_like_every_other_timestamp():
    from agent_bi.core.enums import SpanType
    from agent_bi.telemetry.events import create_span

    now = time.time()
    span = create_span("session-1", SpanType.WORKFLOW, now - 1, now)
    assert abs(span.end_time - datetime.utcnow()) < timedelta(minutes=1)
