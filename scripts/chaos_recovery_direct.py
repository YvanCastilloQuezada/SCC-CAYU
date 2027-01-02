#!/usr/bin/env python3
"""Isolated CAYU SQLite TaskStore lease-recovery smoke test.

This exercises claim_task, lease expiry, reclaim_expired and complete_task
against a disposable SQLite database. It does NOT execute a model, a real
specification worker, an SCC dispatch, an ArtifactStore write, or an E2E
governance flow. Use the pytest multi-process tests for those guarantees.
"""
from __future__ import annotations

import asyncio
import os
import tempfile
import traceback
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cayu-app"))

from cayu.tasks import TaskQuery

REAL_DB_PATH: Path


def _database_for_run() -> tuple[Path, tempfile.TemporaryDirectory | None]:
    configured = os.environ.get("CHAOS_TEST_DB_PATH", "").strip()
    if configured:
        path = Path(configured).expanduser().resolve()
        if path.exists():
            raise SystemExit(
                f"Refusing to overwrite existing CHAOS_TEST_DB_PATH: {path}"
            )
        path.parent.mkdir(parents=True, exist_ok=True)
        return path, None
    temporary = tempfile.TemporaryDirectory(prefix="scc-cayu-chaos-")
    return Path(temporary.name) / "chaos-test.sqlite3", temporary


def setup() -> None:
    print("=" * 70)
    print("CAYU SQLite TaskStore lease-recovery smoke test (isolated)")
    print("=" * 70)
    if REAL_DB_PATH.exists():
        raise RuntimeError(f"Refusing to overwrite existing database: {REAL_DB_PATH}")
    print(f"Disposable SQLite database: {REAL_DB_PATH}")


async def step_1_create():
    from app import build_app
    from operations.specification_tasks import create_specification_contribution_task

    print("Step 1: create a durable task.")
    app = build_app()
    prompt_manifest = {
        "manifest_id": "m-chaos-001",
        "project_id": "chaos-project-001",
        "request_id": "chaos-request-001",
        "agent_id": "sdlc.discovery",
        "catalog_version": "1.0.0",
        "context_version": "1.0.0",
        "overlay_version": "1.0.0",
        "model_profile_ref": "test-only",
        "layers": {"identity": "test-only", "task": "lease-recovery"},
        "prompt_text": "TaskStore lease-recovery smoke test; no model call.",
        "digest_sha256": "a" * 64,
        "created_at": "2026-12-30T00:00:00Z",
        "status": "ACTIVE",
        "test_results": [],
    }
    assignment = {
        "task_id": "t-chaos-direct-001",
        "project_id": "chaos-project-001",
        "request_id": "chaos-request-001",
        "agent_id": "sdlc.discovery",
        "context_digest_sha256": "b" * 64,
        "prompt_manifest_id": "m-chaos-001",
        "prompt_manifest_digest_sha256": "a" * 64,
        "catalog_version": "1.0.0",
        "policy_ref": "test-only",
        "tools_ref": "test-only",
    }
    try:
        task = await create_specification_contribution_task(
            app=app,
            route="A",
            section_id="functional",
            agent_id="sdlc.discovery",
            prompt_manifest=prompt_manifest,
            assignment=assignment,
        )
        print(f"Task created: {task.id} ({task.status})")
        return task
    finally:
        await app.aclose()


async def step_2_claim_and_close():
    from app import build_app

    print("Step 2: worker A claims the task; closing the app simulates abandonment.")
    app = build_app()
    try:
        task = await app.task_store.claim_task(
            worker_id="worker-chaos-001",
            query=TaskQuery(type="scc.specification.contribute"),
            lease_seconds=2,
        )
        if task is None:
            raise RuntimeError("Worker A could not claim the task")
        print(
            f"Worker A claimed {task.id}; generation={task.claim_generation}; "
            f"lease_expires_at={task.lease_expires_at}"
        )
        return task
    finally:
        await app.aclose()


async def step_3_reclaim_and_complete():
    from app import build_app

    print("Step 3: wait for lease expiry, reclaim, then complete the task.")
    app = build_app()
    try:
        await asyncio.sleep(3)
        reclaimed = await app.task_store.reclaim_expired(
            query=TaskQuery(type="scc.specification.contribute"),
            max_reclaims=100,
        )
        if not reclaimed:
            raise RuntimeError("No expired task was reclaimed")
        task = await app.task_store.claim_task(
            worker_id="worker-recovery-002",
            query=TaskQuery(type="scc.specification.contribute"),
            lease_seconds=300,
        )
        if task is None:
            raise RuntimeError("Recovery worker could not claim the reclaimed task")
        contribution = {
            "contract": "scc.specification.contribution.v1",
            "project_id": "chaos-project-001",
            "request_id": "chaos-request-001",
            "route": "A",
            "contributor_agent_id": "sdlc.discovery",
            "contribution_id": "c-chaos-001",
            "scope": "functional",
            "requirements": [{
                "requirement_id": "FR-001",
                "statement": "The service shall persist a request identifier.",
                "requirement_type": "FUNCTIONAL",
                "priority": "MUST",
                "source_refs": ["evidence:chaos-001"],
                "acceptance_criteria": [
                    "A test creates a request and reads its unique identifier."
                ],
                "verification_method": "Automated integration test",
                "component_refs": ["component:request-api"],
                "depends_on": [],
            }],
            "evidence_refs": ["evidence:chaos-001"],
            "dependencies": [],
            "workstream_id": "",
            "workstream_kind": "",
            "existing_asset_id": "",
            "assumptions": [],
            "unknowns": [],
            "version": "1.0.0",
        }
        await app.task_store.complete_task(
            task_id=task.id,
            worker_id="worker-recovery-002",
            claim_generation=task.claim_generation,
            result={"contribution": contribution},
        )
        print(
            f"Recovery worker completed {task.id}; "
            f"generation={task.claim_generation}"
        )
        return task.claim_generation
    finally:
        await app.aclose()


async def step_4_verify() -> bool:
    from app import build_app

    app = build_app()
    try:
        task = await app.task_store.load_task("t-chaos-direct-001")
        if task is None:
            raise RuntimeError("TaskStore readback did not find the task")
        print(
            f"Readback: status={task.status}; "
            f"claim_generation={task.claim_generation}; "
            f"worker_id={getattr(task, 'worker_id', 'N/A')}"
        )
        return task.status.lower() == "completed" and (task.claim_generation or 0) >= 2
    finally:
        await app.aclose()


async def main() -> int:
    global REAL_DB_PATH
    temporary = None
    try:
        REAL_DB_PATH, temporary = _database_for_run()
        os.environ["CAYU_DATABASE_URL"] = f"sqlite:///{REAL_DB_PATH}"
        setup()
        await step_1_create()
        first_claim = await step_2_claim_and_close()
        if first_claim is None:
            return 1
        generation = await step_3_reclaim_and_complete()
        if generation < 2:
            raise RuntimeError("Recovery claim generation did not advance")
        if not await step_4_verify():
            raise RuntimeError("Final TaskStore state did not satisfy the smoke test")
        print("PASS: SQLite task lease recovery and durable readback.")
        print("LIMIT: no model, worker process, ArtifactStore, SCC receipt or A10 gate was exercised.")
        if temporary is not None:
            print("The disposable database will be removed when this process exits.")
        else:
            print(f"Explicit CHAOS_TEST_DB_PATH retained at: {REAL_DB_PATH}")
        return 0
    except Exception:
        traceback.print_exc()
        return 1
    finally:
        if temporary is not None:
            temporary.cleanup()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
