from __future__ import annotations

import tiktoken

from agent_bi.telemetry.counter import count_tokens


def test_counting_tokens_works_without_a_network(monkeypatch):
    # tiktoken downloads its vocabulary on first use.
    def offline(name):
        raise ConnectionError("no network")

    monkeypatch.setattr(tiktoken, "get_encoding", offline)
    assert count_tokens("a" * 40, "gpt-4o") == 10
