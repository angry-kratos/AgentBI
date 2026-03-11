import threading
import queue
import time
import requests
import json
import logging
from typing import List
import atexit

from .models import StrictSpan

logger = logging.getLogger(__name__)

class BackgroundDispatcher:
    """
    A non-blocking telemetry dispatcher that queues spans and sends them to the ingestion API
    in a background thread. This ensures the host application is never blocked by telemetry.
    """
    def __init__(self, endpoint_url: str, batch_size: int = 50, flush_interval: float = 2.0, max_queue_size: int = 10000):
        self.endpoint_url = endpoint_url
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        
        # Buffer queue with backpressure limits
        self._queue = queue.Queue(maxsize=max_queue_size)
        
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._thread.start()
        
        # Ensure queue is flushed when host app exits
        atexit.register(self.shutdown)

    def enqueue(self, span: StrictSpan):
        try:
            # Non-blocking put. If queue is full, we drop the telemetry event to save the host app.
            self._queue.put_nowait(span)
        except queue.Full:
            logger.warning("Telemetry queue is full. Dropping span %s to prevent backpressure.", span.span_id)

    def _worker_loop(self):
        batch: List[StrictSpan] = []
        last_flush_time = time.time()
        
        while not self._stop_event.is_set():
            try:
                # Block for a short time to wait for items
                span = self._queue.get(timeout=0.1)
                batch.append(span)
            except queue.Empty:
                pass
                
            time_since_flush = time.time() - last_flush_time
            if len(batch) >= self.batch_size or (batch and time_since_flush >= self.flush_interval):
                self._flush(batch)
                batch.clear()
                last_flush_time = time.time()
                
        # Final flush on shutdown
        self._flush_remaining()

    def _flush(self, batch: List[StrictSpan]):
        if not batch:
            return
            
        try:
            payload = [span.model_dump(mode='json') for span in batch]
            # Timeout is tight so we don't hang the background thread forever
            response = requests.post(f"{self.endpoint_url}/v1/spans", json=payload, timeout=5.0)
            response.raise_for_status()
        except Exception as e:
            # We fail silently (just log) to ensure we don't crash anything
            logger.error(f"Failed to flush telemetry batch: {e}")
            # Note: For production we would implement retry queues or dead-letter files here

    def _flush_remaining(self):
        batch = []
        while not self._queue.empty():
            try:
                batch.append(self._queue.get_nowait())
            except queue.Empty:
                break
        self._flush(batch)

    def shutdown(self):
        self._stop_event.set()
        self._thread.join(timeout=2.0)
