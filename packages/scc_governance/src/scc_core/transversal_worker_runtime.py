"""Executable, fail-closed entry point for the independent transversal worker.

The deployment supplies one trusted composition factory. This module does not
invent handlers or silently substitute no-op implementations.
"""
from __future__ import annotations

import importlib
import os
import signal
from pathlib import Path
from typing import Any, Callable

from .errors import ValidationError
from .transversal_agents import AGENT_ROLES, TransversalAgentCoordinator
from .transversal_agent_worker import TransversalAgentWorker


def _load_factory(spec: str) -> Callable[[str], TransversalAgentCoordinator]:
    if not isinstance(spec, str) or ":" not in spec:
        raise ValidationError(
            "SCC_TRANSVERSAL_COMPOSITION_FACTORY must use package.module:factory"
        )
    module_name, attribute = spec.split(":", 1)
    if not module_name.strip() or not attribute.strip():
        raise ValidationError("transversal composition factory reference is incomplete")
    module = importlib.import_module(module_name)
    factory = getattr(module, attribute, None)
    if not callable(factory):
        raise ValidationError("configured transversal composition factory is not callable")
    return factory


def build_worker_from_env(environ: dict[str, str] | None = None) -> TransversalAgentWorker:
    env = os.environ if environ is None else environ
    database = env.get("SCC_DATABASE_PATH", "").strip()
    if not database or database == ":memory:" or not Path(database).expanduser().is_absolute():
        raise ValidationError("SCC_DATABASE_PATH must be an absolute persistent SQLite path")
    worker_id = env.get("SCC_TRANSVERSAL_WORKER_ID", "").strip()
    if not worker_id:
        raise ValidationError("SCC_TRANSVERSAL_WORKER_ID is required")
    factory_spec = env.get("SCC_TRANSVERSAL_COMPOSITION_FACTORY", "").strip()
    factory = _load_factory(factory_spec)
    coordinator = factory(database)
    if not isinstance(coordinator, TransversalAgentCoordinator):
        raise ValidationError("composition factory must return TransversalAgentCoordinator")
    if set(coordinator.handlers) != set(AGENT_ROLES):
        missing = sorted(set(AGENT_ROLES) - set(coordinator.handlers))
        unknown = sorted(set(coordinator.handlers) - set(AGENT_ROLES))
        raise ValidationError(
            f"worker requires six real handlers; missing={missing}, unknown={unknown}"
        )
    if any(not callable(handler) for handler in coordinator.handlers.values()):
        raise ValidationError("all transversal handlers must be callable")
    actual_database = Path(coordinator.store.database).expanduser().resolve()
    expected_database = Path(database).expanduser().resolve()
    if actual_database != expected_database:
        raise ValidationError("worker coordinator must use the canonical SCC SQLite database")
    batch_size = int(env.get("SCC_TRANSVERSAL_BATCH_SIZE", "20"))
    max_workers = int(env.get("SCC_TRANSVERSAL_MAX_WORKERS", "6"))
    return TransversalAgentWorker(
        coordinator, worker_id=worker_id, batch_size=batch_size, max_workers=max_workers,
    )


def main() -> None:
    worker = build_worker_from_env()
    stop = {"requested": False}

    def request_stop(_signum: int, _frame: Any) -> None:
        stop["requested"] = True

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)

    recovery_cutoff = os.environ.get("SCC_TRANSVERSAL_RECOVER_RUNNING_BEFORE", "").strip()
    if recovery_cutoff:
        recovered = worker.recover_interrupted(older_than=recovery_cutoff)
        worker.logger.warning(
            "Explicit transversal recovery requeued %s deliveries before %s",
            recovered, recovery_cutoff,
        )
    worker.run_forever(
        interval_seconds=float(os.environ.get("SCC_TRANSVERSAL_POLL_SECONDS", "2")),
        stop_requested=lambda: stop["requested"],
    )


if __name__ == "__main__":
    main()
