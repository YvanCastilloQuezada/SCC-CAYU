"""Supervisor-friendly worker for durable transversal-agent deliveries."""
from __future__ import annotations
import logging
import time
from dataclasses import dataclass
from typing import Callable
from .errors import ValidationError
from .transversal_agents import TransversalAgentCoordinator, TransversalAgentError

_LOG = logging.getLogger(__name__)

@dataclass(frozen=True, slots=True)
class TransversalWorkerBatch:
    scanned: int
    completed: int
    pending: int
    failed: int

class TransversalAgentWorker:
    """Consume bounded PENDING event batches outside SCC's HTTP server."""
    def __init__(self, coordinator: TransversalAgentCoordinator, *, worker_id: str,
                 batch_size: int = 20, max_workers: int = 6,
                 logger: logging.Logger | None = None) -> None:
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise ValidationError("worker_id is required")
        if isinstance(batch_size, bool) or not isinstance(batch_size, int) or not 1 <= batch_size <= 500:
            raise ValidationError("batch_size must be between 1 and 500")
        if isinstance(max_workers, bool) or not isinstance(max_workers, int) or not 1 <= max_workers <= 6:
            raise ValidationError("max_workers must be between 1 and 6")
        self.coordinator, self.worker_id = coordinator, worker_id.strip()
        self.batch_size, self.max_workers = batch_size, max_workers
        self.logger = logger or _LOG

    def run_once(self) -> TransversalWorkerBatch:
        event_ids = self.coordinator.store.list_pending_event_ids(limit=self.batch_size)
        completed = pending = failed = 0
        for event_id in event_ids:
            try:
                deliveries = self.coordinator.dispatch_pending(event_id, max_workers=self.max_workers)
                completed += sum(item.state == "SUCCEEDED" for item in deliveries)
                pending += sum(item.state in {"PENDING", "RUNNING"} for item in deliveries)
                failed += sum(item.state == "FAILED" for item in deliveries)
            except TransversalAgentError:
                failed += 1
                self.logger.exception("Transversal event %s failed in worker %s", event_id, self.worker_id)
            except Exception:
                failed += 1
                self.logger.exception("Unexpected worker failure for event %s", event_id)
        return TransversalWorkerBatch(len(event_ids), completed, pending, failed)

    def recover_interrupted(self, *, older_than: str) -> int:
        """Explicit recovery; caller must choose a safe offset-aware cutoff."""
        return self.coordinator.store.recover_interrupted(older_than=older_than)

    def run_forever(self, *, interval_seconds: float = 2.0,
                    stop_requested: Callable[[], bool] = lambda: False,
                    sleep: Callable[[float], None] = time.sleep) -> None:
        if isinstance(interval_seconds, bool) or not isinstance(interval_seconds, (int, float)) or interval_seconds <= 0:
            raise ValidationError("interval_seconds must be positive")
        while not stop_requested():
            try:
                summary = self.run_once()
                if summary.scanned:
                    self.logger.info("Transversal worker %s batch: %s", self.worker_id, summary)
            except Exception:
                self.logger.exception("Transversal worker %s poll failed", self.worker_id)
            if not stop_requested():
                sleep(float(interval_seconds))

__all__ = ["TransversalAgentWorker", "TransversalWorkerBatch"]
