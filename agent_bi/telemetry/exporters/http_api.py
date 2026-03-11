from __future__ import annotations

import requests

from agent_bi.core.models import EventData, MetricData, SpanData


class HttpApiExporter:
    def __init__(self, api_url: str):
        self.api_url = api_url.rstrip("/")

    def export_batch(
        self,
        *,
        session_id: str,
        project_id: str,
        spans: list[SpanData],
        events: list[EventData],
        metrics: list[MetricData],
    ) -> None:
        if not spans and not events and not metrics:
            return

        payload = {
            "session_id": session_id,
            "project_id": project_id,
            "spans": [self._serialize_span(span) for span in spans],
            "events": [self._serialize_event(event) for event in events],
            "metrics": [self._serialize_metric(metric) for metric in metrics],
        }
        response = requests.post(f"{self.api_url}/v1/ingest", json=payload, timeout=5.0)
        response.raise_for_status()

    def end_session(self, *, session_id: str, project_id: str) -> None:
        requests.post(f"{self.api_url}/v1/sessions/{session_id}/end", timeout=2.0)

    @staticmethod
    def _serialize_span(span: SpanData) -> dict:
        payload = span.model_dump()
        for key in ("start_time", "end_time"):
            value = payload.get(key)
            if value and hasattr(value, "isoformat"):
                payload[key] = value.isoformat()
        return payload

    @staticmethod
    def _serialize_event(event: EventData) -> dict:
        payload = event.model_dump()
        timestamp = payload.get("timestamp")
        if timestamp and hasattr(timestamp, "isoformat"):
            payload["timestamp"] = timestamp.isoformat()
        return payload

    @staticmethod
    def _serialize_metric(metric: MetricData) -> dict:
        payload = metric.model_dump()
        timestamp = payload.get("timestamp")
        if timestamp and hasattr(timestamp, "isoformat"):
            payload["timestamp"] = timestamp.isoformat()
        return payload
