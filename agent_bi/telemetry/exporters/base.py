from __future__ import annotations

from typing import Protocol

from agent_bi.core.models import EventData, MetricData, SpanData


class TelemetryExporter(Protocol):
    def export_batch(
        self,
        *,
        session_id: str,
        project_id: str,
        spans: list[SpanData],
        events: list[EventData],
        metrics: list[MetricData],
    ) -> None:
        ...

    def end_session(self, *, session_id: str, project_id: str) -> None:
        ...
