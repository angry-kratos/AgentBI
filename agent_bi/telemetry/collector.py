"""Thread-safe telemetry collector with pluggable exporters."""

import atexit
import queue
import threading
import time
import uuid
import logging
import json
from datetime import datetime

from agent_bi.core.config import Config
from agent_bi.core.models import SpanData, EventData, MetricData
from agent_bi.telemetry.exporters import build_exporters

logger = logging.getLogger(__name__)

class TelemetryCollector:
    """Singleton background collector for spans and events."""
    
    _instance = None
    _lock = threading.Lock()
    # The worker and shutdown() both export. Taking turns keeps them from inserting the
    # same session twice and lets shutdown() wait for a batch that is being written.
    _export_lock = threading.RLock()
    
    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if not cls._instance:
                cls._instance = super(TelemetryCollector, cls).__new__(cls)
                cls._instance._init_once()
            return cls._instance

    def _init_once(self):
        self.queue = queue.Queue(maxsize=Config.TELEMETRY_BUFFER_SIZE * 5)
        self.session_id: str = str(uuid.uuid4())
        self.project_id: str = Config.project_id()
        self.api_url = Config.api_url()
        self.flush_interval = Config.TELEMETRY_FLUSH_INTERVAL
        self._span_count = 0
        self.exporters = build_exporters(api_url=self.api_url)
        self._circuit_breakers: dict[str, dict[str, float | int]] = {}
        
        self.running = True
        self.thread = threading.Thread(target=self._worker, daemon=True, name="AgentBI-Collector")
        self.thread.start()
        
        # Ensure final flush
        atexit.register(self.shutdown)
        logger.info(
            "Telemetry session started",
            extra={
                "session_id": self.session_id,
                "project_id": self.project_id,
                "exporters": [type(exporter).__name__ for exporter in self.exporters],
            },
        )

    def record_span(self, span: SpanData):
        """Enqueue a span record."""
        # Ensure session ID is set
        if not span.session_id:
            span.session_id = self.session_id
            
        try:
            self.queue.put_nowait(("span", span))
        except queue.Full:
            logger.warning("Telemetry queue full, dropping span.")

    def record_event(self, event: EventData):
        """Enqueue a raw event."""
        if not event.session_id:
            event.session_id = self.session_id
            
        try:
            self.queue.put_nowait(("event", event))
        except queue.Full:
            logger.warning("Telemetry queue full, dropping event.")

    def record_metric(self, metric: MetricData):
        """Enqueue a lightweight metric point."""
        if not metric.session_id:
            metric.session_id = self.session_id
        if not metric.project_id:
            metric.project_id = self.project_id

        try:
            self.queue.put_nowait(("metric", metric))
        except queue.Full:
            logger.warning("Telemetry queue full, dropping metric.")

    def _worker(self):
        """Background thread loop to flush the queue."""
        batch_spans = []
        batch_events = []
        batch_metrics = []
        
        while self.running:
            try:
                # Wait up to flush_interval to collect a batch
                try:
                    item_type, item = self.queue.get(timeout=self.flush_interval)
                    if item_type == "span":
                        batch_spans.append(item)
                    elif item_type == "event":
                        batch_events.append(item)
                    elif item_type == "metric":
                        batch_metrics.append(item)
                except queue.Empty:
                    pass
                
                # Drain the queue if there's more available instantly
                while not self.queue.empty() and len(batch_spans) < Config.TELEMETRY_BUFFER_SIZE:
                    try:
                        item_type, item = self.queue.get_nowait()
                        if item_type == "span":
                            batch_spans.append(item)
                        elif item_type == "event":
                            batch_events.append(item)
                        elif item_type == "metric":
                            batch_metrics.append(item)
                    except queue.Empty:
                        break
                        
                # Flush to API
                self._flush_batch(batch_spans, batch_events, batch_metrics)
                batch_spans.clear()
                batch_events.clear()
                batch_metrics.clear()
                
            except Exception as e:
                logger.exception("Collector worker error: %s", e)
                time.sleep(1)  # Backoff
                
    def _flush_batch(self, spans, events, metrics):
        """Send batched data to configured exporters."""
        if not spans and not events and not metrics:
            return

        with self._export_lock:
            for exporter in self.exporters:
                self._export_with_resilience(exporter, spans, events, metrics)
        self._span_count += len(spans)

    def _export_with_resilience(self, exporter, spans, events, metrics):
        exporter_name = type(exporter).__name__
        if not hasattr(self, "_circuit_breakers"):
            self._circuit_breakers = {}
        breaker = self._circuit_breakers.setdefault(exporter_name, {"failures": 0, "open_until": 0.0})
        now = time.time()
        if breaker["open_until"] > now:
            logger.warning(
                "Exporter circuit breaker open; skipping batch",
                extra={
                    "exporter": exporter_name,
                    "session_id": self.session_id,
                    "open_until": datetime.utcfromtimestamp(breaker["open_until"]).isoformat(),
                },
            )
            return
        attempts = Config.TELEMETRY_EXPORT_RETRY_COUNT + 1
        for attempt in range(1, attempts + 1):
            try:
                exporter.export_batch(
                    session_id=self.session_id,
                    project_id=self.project_id,
                    spans=spans,
                    events=events,
                    metrics=metrics,
                )
                breaker["failures"] = 0
                breaker["open_until"] = 0.0
                return
            except Exception as exc:
                logger.warning(
                    "Exporter batch failed",
                    extra={
                        "exporter": exporter_name,
                        "attempt": attempt,
                        "attempts": attempts,
                        "session_id": self.session_id,
                        "error": str(exc),
                    },
                )
                if attempt == attempts:
                    breaker["failures"] += 1
                    if breaker["failures"] >= Config.TELEMETRY_EXPORT_CIRCUIT_BREAKER_THRESHOLD:
                        breaker["open_until"] = now + Config.TELEMETRY_EXPORT_CIRCUIT_BREAKER_COOLDOWN
                        logger.error(
                            "Exporter circuit breaker opened",
                            extra={
                                "exporter": exporter_name,
                                "session_id": self.session_id,
                                "failures": breaker["failures"],
                                "cooldown_seconds": Config.TELEMETRY_EXPORT_CIRCUIT_BREAKER_COOLDOWN,
                            },
                        )
                    self._write_dead_letter(exporter, spans, events, metrics, exc)
                    return
                time.sleep(min(0.25 * attempt, 1.0))

    def _write_dead_letter(self, exporter, spans, events, metrics, exc):
        path = Config.telemetry_dead_letter_path()
        payload = {
            "exporter": type(exporter).__name__,
            "session_id": self.session_id,
            "project_id": self.project_id,
            "error": str(exc),
            "spans": [span.model_dump(mode="json") for span in spans],
            "events": [event.model_dump(mode="json") for event in events],
            "metrics": [metric.model_dump(mode="json") for metric in metrics],
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, default=str) + "\n")

    def flush(self, force: bool = False):
        """Force a flush of the current queue (useful at shutdown)."""
        spans = []
        events = []
        metrics = []
        while not self.queue.empty():
            try:
                item_type, item = self.queue.get_nowait()
                if item_type == "span":
                    spans.append(item)
                elif item_type == "event":
                    events.append(item)
                elif item_type == "metric":
                    metrics.append(item)
            except queue.Empty:
                break
        self._flush_batch(spans, events, metrics)
        
        if force:
            with self._export_lock:
                for exporter in self.exporters:
                    try:
                        exporter.end_session(session_id=self.session_id, project_id=self.project_id)
                    except Exception as exc:
                        logger.exception("Session end export failed for %s: %s", type(exporter).__name__, exc)

    def shutdown(self):
        """Stop the worker thread gracefully."""
        self.running = False
        self.flush(force=True)
        logger.info(
            "Telemetry session ended",
            extra={
                "session_id": self.session_id,
                "project_id": self.project_id,
                "span_count": self._span_count,
            },
        )


# Global instance getter
def get_collector() -> TelemetryCollector:
    return TelemetryCollector()


def _reset_collector_state_for_tests() -> None:
    instance = TelemetryCollector._instance
    if instance is not None:
        try:
            instance.running = False
            instance.flush(force=True)
            if getattr(instance, "thread", None) and instance.thread.is_alive():
                instance.thread.join(timeout=1.0)
        except Exception:
            logger.exception("Failed to reset telemetry collector state.")
        # Without this the exit handler writes one more session, into whatever
        # database is configured by then.
        atexit.unregister(instance.shutdown)
    TelemetryCollector._instance = None
