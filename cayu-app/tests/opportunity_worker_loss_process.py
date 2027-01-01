"""Subprocess fixture for native CAYU worker-loss recovery of SCC opportunity tasks."""
from __future__ import annotations

import asyncio
import sys
import traceback
from pathlib import Path

# Executed as a file by subprocess; Python otherwise puts only tests/ on sys.path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cayu import CayuApp
from cayu.storage.sqlite import SQLiteTaskStore
from cayu.tasks import TaskQuery, complete_managed_task, run_task_worker
from operations.opportunity_tasks import (
    OPPORTUNITY_EVALUATION_TASK,
    register_opportunity_evaluation_task_type,
)


async def main() -> None:
    database, ready_path, mode = sys.argv[1:4]
    store = SQLiteTaskStore(database)
    app = CayuApp(task_store=store, enable_logging=False)
    register_opportunity_evaluation_task_type(app)

    async def handler(_app, task, worker_id):
        if mode == "block":
            Path(ready_path).write_text(
                f"{task.id}:{task.claim_generation}:{task.restart_count}",
                encoding="utf-8",
            )
            await asyncio.Event().wait()
        if mode == "finish":
            if task.restart_count != 1:
                raise AssertionError(f"unexpected restart_count={task.restart_count}")
            await complete_managed_task(
                store,
                task,
                worker_id,
                {
                    "task_id": task.id,
                    "claim_generation": task.claim_generation,
                    "restart_count": task.restart_count,
                    "restart_history_length": len(task.restart_history),
                },
            )
            return
        raise AssertionError(f"unknown mode: {mode}")

    try:
        await run_task_worker(
            app,
            store,
            handler,
            worker_id=f"p4-{mode}",
            query=TaskQuery(type=OPPORTUNITY_EVALUATION_TASK),
            lease_seconds=2,
            poll_interval_s=0.02,
            reclaim_every_s=0.05,
            reconcile_abandoned_after_s=0.05,
            restart_abandoned=True,
            max_abandoned_restarts=2,
            max_tasks=1,
        )
    finally:
        await app.aclose()
        await store.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except BaseException:
        Path(sys.argv[2] + ".error").write_text(traceback.format_exc(), encoding="utf-8")
        raise
