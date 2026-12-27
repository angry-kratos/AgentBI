"""The background worker and shutdown must not write to the database together."""

from __future__ import annotations

import threading
import time
from datetime import datetime

from agent_bi.core.models import SpanData
from agent_bi.telemetry.collector import TelemetryCollector


class _SlowExporter:
    def __init__(self):
        self.busy = threading.Lock()
        self.started = threading.Event()
        self.overlapped = False
        self.calls = []

    def _work(self, name):
        if not self.busy.acquire(blocking=False):
            self.overlapped = True
            return
        self.started.set()
        time.sleep(0.2)
        self.calls.append(name)
        self.busy.release()

    def export_batch(self, **batch):
        self._work("batch")

    def end_session(self, **ids):
        self._work("end")


def test_shutdown_waits_for_the_batch_that_is_being_written(monkeypatch):
    exporter = _SlowExporter()
    monkeypatch.setattr(TelemetryCollector, "_instance", None)
    monkeypatch.setattr("agent_bi.telemetry.collector.build_exporters", lambda api_url: [exporter])
    collector = TelemetryCollector()

    collector.record_span(SpanData(session_id="s", project_id="p", span_type="TOOL_CALL", start_time=datetime.utcnow()))
    assert exporter.started.wait(timeout=5)
    collector.shutdown()

    assert not exporter.overlapped
    assert exporter.calls == ["batch", "end"]
