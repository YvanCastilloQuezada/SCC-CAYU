from __future__ import annotations

import asyncio
from types import SimpleNamespace

from opc_agents.opportunity_digest import opportunity_request_digest
from operations.opportunity_dispatch import submit_opportunity_evaluation
from operations.opportunity_tasks import OPPORTUNITY_EVALUATION_TASK
from cayu.tasks import TaskCreationDefaults, TaskTypeSpec


class FakeDispatchClient:
    def __init__(self, state="PREPARED"):
        self.intent = {
            "intent_id": "intent-1",
            "authorization_id": "auth-1",
            "project_id": "project-1",
            "plan_id": "plan-1",
            "task_id": "scc-task-1",
            "request_digest": None,
            "snapshot_id": "snapshot-c10-1",
            "approved_snapshot_digest": "a" * 64,
            "authorized_workstream_ids": ["new-api", "shared-auth"],
            "state": state,
            "runtime_name": None,
            "runtime_execution_id": None,
        }
        self.calls = []

    async def get_intent(self, intent_id):
        self.calls.append(("get", intent_id))
        return dict(self.intent)

    async def claim_intent(self, intent_id, *, worker_id, lease_seconds):
        self.calls.append(("claim", intent_id, worker_id, lease_seconds))
        return {"fencing_token": 4}

    async def claim_submission_recovery(self, intent_id, *, worker_id, lease_seconds):
        self.calls.append(("recover", intent_id, worker_id, lease_seconds))
        return {"fencing_token": 5}

    async def mark_submission_started(self, intent_id, *, worker_id, fencing_token):
        self.calls.append(("started", intent_id, worker_id, fencing_token))
        return {"state": "SUBMISSION_STARTED"}

    async def record_runtime_submission(
        self, intent_id, *, worker_id, fencing_token, runtime_name, runtime_execution_id, status
    ):
        self.calls.append(("record", intent_id, worker_id, fencing_token, runtime_name, runtime_execution_id, status))
        self.intent.update(
            state="SUBMITTED",
            runtime_name=runtime_name,
            runtime_execution_id=runtime_execution_id,
        )
        return dict(self.intent)


class FakeTaskStore:
    supports_task_creation_operations = True

    def __init__(self):
        self.tasks = {}
        self.receipts = {}

    async def load_task(self, task_id):
        return self.tasks.get(task_id)


class FakeApp:
    def __init__(self):
        self.task_store = FakeTaskStore()
        self.created = []
        self.fail_after_native_commit_once = False

    def get_task_type(self, name):
        assert name == OPPORTUNITY_EVALUATION_TASK
        return TaskTypeSpec(
            name=name,
            description="SCC-governed opportunity evaluation",
            input_schema={"type": "object"},
            creation=TaskCreationDefaults(restartable=True, max_restarts=2),
        )

    async def create_task_operation(self, request, operation):
        self.created.append((request, operation))
        existing = self.task_store.receipts.get(operation.operation_id)
        current = request.model_dump(mode="json", exclude_none=True)
        if existing is not None:
            prior_digest, prior_task = existing
            if prior_digest != current:
                from cayu.tasks import TaskCreationConflict
                raise TaskCreationConflict("operation content conflict")
            return prior_task
        if request.task_id in self.task_store.tasks:
            from cayu.tasks import TaskCreationConflict
            raise TaskCreationConflict("task exists without native operation receipt")
        task = SimpleNamespace(
            id=request.task_id,
            type=request.type,
            input=dict(request.input),
            metadata=dict(request.metadata),
        )
        self.task_store.tasks[task.id] = task
        self.task_store.receipts[operation.operation_id] = (current, task)
        if self.fail_after_native_commit_once:
            self.fail_after_native_commit_once = False
            raise RuntimeError("lost acknowledgement after native commit")
        return task


def valid_request():
    request = {
        "project_id": "project-1",
        "plan_id": "plan-1",
        "scc_task_id": "scc-task-1",
        "request_id": "request-1",
        "authorization_ref": "auth-1",
        "authorization_id": "auth-1",
        "authorization_request_digest": "c" * 64,
        "dispatch_intent_ref": "intent-1",
        "idea": "Evaluate a new service",
        "context": {"sector": "software", "snapshot_id": "snapshot-c10-1", "snapshot_digest": "a" * 64},
        "snapshot_id": "snapshot-c10-1",
        "snapshot_digest_sha256": "a" * 64,
        "authorized_workstream_ids": ["new-api", "shared-auth"],
        "project_context_snapshot": {
            "snapshot_id": "snapshot-c10-1",
            "snapshot_digest": "a" * 64,
            "project_id": "project-1",
        },
    }
    request["request_digest"] = opportunity_request_digest(request)
    return request


def test_dispatch_bridge_creates_one_native_cayu_task_and_records_exact_identity():
    async def exercise():
        app = FakeApp()
        client = FakeDispatchClient()
        request = valid_request()
        client.intent["request_digest"] = request["request_digest"]
        task = await submit_opportunity_evaluation(
            app, request=request, scc_dispatch_client=client, worker_id="bridge-1"
        )
        assert task.id == "scc-opportunity-intent-1"
        assert task.type == OPPORTUNITY_EVALUATION_TASK
        assert task.input["dispatch_intent_ref"] == "intent-1"
        assert task.input["authorization_id"] == "auth-1"
        assert task.input["authorization_request_digest"] == "c" * 64
        assert task.input["project_context_snapshot"] == request["project_context_snapshot"]
        assert task.input["snapshot_id"] == "snapshot-c10-1"
        assert task.input["snapshot_digest_sha256"] == "a" * 64
        assert task.input["context"]["snapshot_id"] == "snapshot-c10-1"
        assert task.input["context"]["snapshot_digest"] == "a" * 64
        assert task.input["authorized_workstream_ids"] == ["new-api", "shared-auth"]
        assert len(app.created) == 1
        # The exact TaskCreate request remains ordinary; restart policy is part
        # of the immutable declaration covered by TaskCreationOperation digest.
        assert app.created[0][0].restartable is False
        assert app.created[0][0].max_restarts is None
        assert app.created[0][1].declaration.creation.restartable is True
        assert app.created[0][1].declaration.creation.max_restarts == 2
        assert client.calls == [
            ("get", "intent-1"),
            ("claim", "intent-1", "bridge-1", 90),
            ("started", "intent-1", "bridge-1", 4),
            ("record", "intent-1", "bridge-1", 4, "cayu", "scc-opportunity-intent-1", "QUEUED"),
        ]
    asyncio.run(exercise())


def test_dispatch_bridge_normalizes_prefixed_snapshot_digest_in_context():
    async def exercise():
        app = FakeApp()
        client = FakeDispatchClient()
        request = valid_request()
        digest = request["snapshot_digest_sha256"]
        request["context"]["snapshot_digest"] = f"sha256:{digest}"
        request["request_digest"] = opportunity_request_digest(request)
        client.intent["request_digest"] = request["request_digest"]
        task = await submit_opportunity_evaluation(
            app, request=request, scc_dispatch_client=client, worker_id="bridge-prefixed-digest"
        )
        assert task.input["snapshot_digest_sha256"] == digest
        # context is hashed by opportunity_request_digest, so it must be
        # preserved verbatim from the authorized request (prefix included);
        # only Route C fields normalize to the canonical hex digest.
        assert task.input["context"]["snapshot_digest"] == f"sha256:{digest}"
        assert task.input["project_context_snapshot"]["snapshot_digest"] == digest
    asyncio.run(exercise())

def test_dispatch_bridge_recovers_existing_task_without_creating_a_duplicate():
    async def exercise():
        app = FakeApp()
        client = FakeDispatchClient(state="SUBMISSION_STARTED")
        request = valid_request()
        client.intent["request_digest"] = request["request_digest"]
        task_id = "scc-opportunity-intent-1"
        expected_input = {
            "project_id": request["project_id"],
            "plan_id": request["plan_id"],
            "scc_task_id": request["scc_task_id"],
            "request_id": request["request_id"],
            "authorization_ref": request["authorization_ref"],
            "dispatch_intent_ref": request["dispatch_intent_ref"],
            "authorization_id": request["authorization_id"],
            "authorization_request_digest": request["authorization_request_digest"],
            "request_digest": request["request_digest"],
            "idea": request["idea"],
            "context": request["context"],
            "snapshot_id": request["snapshot_id"],
            "snapshot_digest_sha256": request["snapshot_digest_sha256"],
            "authorized_workstream_ids": request["authorized_workstream_ids"],
            "project_context_snapshot": request["project_context_snapshot"],
        }
        # A legacy task without CAYU's retained native operation receipt
        # must not be adopted as an exact replay.
        existing = SimpleNamespace(
            id=task_id, type=OPPORTUNITY_EVALUATION_TASK, input=expected_input
        )
        app.task_store.tasks[task_id] = existing
        try:
            await submit_opportunity_evaluation(
                app, request=request, scc_dispatch_client=client, worker_id="recovery-1"
            )
        except RuntimeError as exc:
            assert "exact task replay" in str(exc)
        else:
            raise AssertionError("A task without native creation receipt must not be adopted")
        assert len(app.created) == 1
        assert ("recover", "intent-1", "recovery-1", 90) in client.calls
    asyncio.run(exercise())


def test_dispatch_bridge_recovers_after_scc_reserved_identity_before_task_creation():
    async def exercise():
        app = FakeApp()
        client = FakeDispatchClient(state="SUBMITTED")
        request = valid_request()
        task_id = "scc-opportunity-intent-1"
        client.intent.update(
            request_digest=request["request_digest"],
            runtime_name="cayu",
            runtime_execution_id=task_id,
        )
        task = await submit_opportunity_evaluation(
            app, request=request, scc_dispatch_client=client, worker_id="bridge-recovery"
        )
        assert task.id == task_id
        assert len(app.created) == 1
        assert client.calls == [("get", "intent-1")]
    asyncio.run(exercise())


def test_dispatch_bridge_rejects_changed_payload_before_claiming():
    async def exercise():
        app = FakeApp()
        client = FakeDispatchClient()
        request = valid_request()
        client.intent["request_digest"] = request["request_digest"]
        request["idea"] = "tampered"
        try:
            await submit_opportunity_evaluation(
                app, request=request, scc_dispatch_client=client, worker_id="bridge-1"
            )
        except RuntimeError as exc:
            assert "does not match" in str(exc)
        else:
            raise AssertionError("Modified opportunity payload must be rejected")
        assert client.calls == []
        assert app.created == []
    asyncio.run(exercise())


def test_dispatch_bridge_reclaims_expired_claimed_intent_without_changing_task_identity():
    async def exercise():
        app = FakeApp()
        client = FakeDispatchClient(state="CLAIMED")
        request = valid_request()
        client.intent["request_digest"] = request["request_digest"]
        task = await submit_opportunity_evaluation(
            app, request=request, scc_dispatch_client=client, worker_id="recovery-claimed"
        )
        assert task.id == "scc-opportunity-intent-1"
        assert task.type == OPPORTUNITY_EVALUATION_TASK
        assert ("claim", "intent-1", "recovery-claimed", 90) in client.calls
        assert ("recover", "intent-1", "recovery-claimed", 90) not in client.calls
        assert len(app.created) == 1

    asyncio.run(exercise())


def test_dispatch_bridge_replays_native_creation_after_lost_acknowledgement():
    async def exercise():
        app = FakeApp()
        client = FakeDispatchClient(state="SUBMITTED")
        request = valid_request()
        task_id = "scc-opportunity-intent-1"
        client.intent.update(
            request_digest=request["request_digest"],            runtime_name="cayu",
            runtime_execution_id=task_id,
        )
        app.fail_after_native_commit_once = True
        try:
            await submit_opportunity_evaluation(
                app, request=request, scc_dispatch_client=client, worker_id="bridge-1"
            )
        except RuntimeError as exc:
            assert "lost acknowledgement" in str(exc)
        else:
            raise AssertionError("The first acknowledgement must be lost after native commit")
        second = await submit_opportunity_evaluation(
            app, request=request, scc_dispatch_client=client, worker_id="bridge-retry"
        )
        assert second.id == task_id
        assert len(app.created) == 2
        assert app.created[0][1].operation_id == app.created[1][1].operation_id
        assert app.created[0][0].task_id == app.created[1][0].task_id

    asyncio.run(exercise())


def test_dispatch_bridge_fails_closed_when_native_exact_creation_is_unsupported():
    async def exercise():
        app = FakeApp()
        app.task_store.supports_task_creation_operations = False
        client = FakeDispatchClient(state="SUBMITTED")
        request = valid_request()
        client.intent.update(
            request_digest=request["request_digest"],
            runtime_name="cayu",
            runtime_execution_id="scc-opportunity-intent-1",
        )
        try:
            await submit_opportunity_evaluation(
                app, request=request, scc_dispatch_client=client, worker_id="bridge-1"
            )
        except RuntimeError as exc:
            assert "does not support native exact" in str(exc)
        else:
            raise AssertionError("Unsupported native exact creation must fail closed")
        assert app.created == []

    asyncio.run(exercise())


def test_dispatch_bridge_replays_real_sqlite_creation_receipt_after_process_restart(tmp_path):
    from cayu import CayuApp
    from cayu.storage.sqlite import SQLiteTaskStore
    from cayu.tasks import TaskQuery
    from operations.opportunity_tasks import register_opportunity_evaluation_task_type

    class LoseFirstAcknowledgementStore(SQLiteTaskStore):
        lose_acknowledgement = True

        async def create_task_operation(self, request, operation):
            task = await super().create_task_operation(request, operation)
            if self.lose_acknowledgement:
                self.lose_acknowledgement = False
                raise RuntimeError("simulated lost acknowledgement after SQLite commit")
            return task

    async def exercise():
        database = tmp_path / "cayu-native-task-store.sqlite"
        client = FakeDispatchClient(state="SUBMITTED")
        request = valid_request()
        task_id = "scc-opportunity-intent-1"
        client.intent.update(
            request_digest=request["request_digest"],
            runtime_name="cayu",
            runtime_execution_id=task_id,
        )

        first_app = CayuApp(
            task_store=LoseFirstAcknowledgementStore(database),
            enable_logging=False,
        )
        register_opportunity_evaluation_task_type(first_app)
        try:
            await submit_opportunity_evaluation(
                first_app,
                request=request,
                scc_dispatch_client=client,
                worker_id="bridge-before-restart",
            )
        except RuntimeError as exc:
            assert "lost acknowledgement" in str(exc)
        else:
            raise AssertionError("Expected acknowledgement loss after native SQLite commit")
        assert len(await first_app.task_store.list_tasks(TaskQuery())) == 1
        await first_app.aclose()

        # A new app and a newly opened SQLite store model a process restart.
        second_app = CayuApp(
            task_store=SQLiteTaskStore(database),
            enable_logging=False,
        )
        register_opportunity_evaluation_task_type(second_app)
        try:
            recovered = await submit_opportunity_evaluation(
                second_app,
                request=request,
                scc_dispatch_client=client,
                worker_id="bridge-after-restart",
            )
            tasks = await second_app.task_store.list_tasks(TaskQuery())
            assert recovered.id == task_id
            assert recovered.input["dispatch_intent_ref"] == "intent-1"
            assert len(tasks) == 1

            # The durable receipt must also reject reuse of the same operation ID
            # with a different immutable payload after the process restart.
            from cayu.tasks import TaskCreate, TaskCreationConflict, TaskCreationOperation
            declaration = second_app.get_task_type(OPPORTUNITY_EVALUATION_TASK)
            conflicting_request = TaskCreate(
                task_id=task_id,
                type=OPPORTUNITY_EVALUATION_TASK,
                title="SCC-governed OPC opportunity evaluation",
                description="Execute only the opportunity evaluation authorized by SCC.",
                input={**recovered.input, "idea": "tampered after restart"},
                metadata=dict(recovered.metadata),
            )
            try:
                await second_app.create_task_operation(
                    conflicting_request,
                    TaskCreationOperation(operation_id="intent-1", declaration=declaration),
                )
            except TaskCreationConflict:
                pass
            else:
                raise AssertionError(
                    "Reusing the durable operation ID with changed content must conflict"
                )
            assert len(await second_app.task_store.list_tasks(TaskQuery())) == 1
        finally:
            await second_app.aclose()

    asyncio.run(exercise())


def test_dispatch_bridge_concurrent_sqlite_connections_replay_one_native_operation(tmp_path):
    """Two independent CAYU stores race on one SCC intent without duplicating it."""
    from cayu import CayuApp
    from cayu.storage.sqlite import SQLiteTaskStore
    from cayu.tasks import TaskQuery
    from operations.opportunity_tasks import register_opportunity_evaluation_task_type

    async def exercise():
        database = tmp_path / "cayu-concurrent-native-task-store.sqlite"
        request = valid_request()
        task_id = "scc-opportunity-intent-1"

        def submitted_client():
            client = FakeDispatchClient(state="SUBMITTED")
            client.intent.update(
                request_digest=request["request_digest"],
                runtime_name="cayu",
                runtime_execution_id=task_id,
            )
            return client

        first_app = CayuApp(
            task_store=SQLiteTaskStore(database),
            enable_logging=False,
        )
        second_app = CayuApp(
            task_store=SQLiteTaskStore(database),
            enable_logging=False,
        )
        register_opportunity_evaluation_task_type(first_app)
        register_opportunity_evaluation_task_type(second_app)
        try:
            results = await asyncio.gather(
                submit_opportunity_evaluation(
                    first_app,
                    request=request,
                    scc_dispatch_client=submitted_client(),
                    worker_id="concurrent-worker-1",
                ),
                submit_opportunity_evaluation(
                    second_app,
                    request=request,
                    scc_dispatch_client=submitted_client(),
                    worker_id="concurrent-worker-2",
                ),
            )
            assert [task.id for task in results] == [task_id, task_id]
            assert results[0].input == results[1].input
            tasks = await first_app.task_store.list_tasks(TaskQuery())
            assert len(tasks) == 1
            assert tasks[0].id == task_id
        finally:
            await first_app.aclose()
            await second_app.aclose()

    asyncio.run(exercise())


def _run_multiprocess_sqlite_dispatch(database, request, start_barrier, result_queue, worker_id):
    """Child-process entrypoint: independently open CAYU and dispatch one intent."""
    from cayu import CayuApp
    from cayu.storage.sqlite import SQLiteTaskStore
    from operations.opportunity_tasks import register_opportunity_evaluation_task_type

    async def exercise():
        app = CayuApp(
            task_store=SQLiteTaskStore(database),
            enable_logging=False,
        )
        register_opportunity_evaluation_task_type(app)
        try:
            client = FakeDispatchClient(state="SUBMITTED")
            client.intent.update(
                request_digest=request["request_digest"],
                runtime_name="cayu",
                runtime_execution_id="scc-opportunity-intent-1",
            )
            start_barrier.wait(timeout=20)
            task = await submit_opportunity_evaluation(
                app,
                request=request,
                scc_dispatch_client=client,
                worker_id=worker_id,
            )
            result_queue.put(("ok", task.id, task.input))
        finally:
            await app.aclose()

    try:
        asyncio.run(exercise())
    except BaseException as exc:
        result_queue.put(("error", worker_id, type(exc).__name__, str(exc)))
        raise


def test_dispatch_bridge_multiprocess_sqlite_replay_creates_one_task(tmp_path):
    """Separate OS processes race on one durable SQLite operation receipt."""
    import multiprocessing

    from cayu import CayuApp
    from cayu.storage.sqlite import SQLiteTaskStore

    database = str(tmp_path / "cayu-multiprocess-native-task-store.sqlite")
    request = valid_request()

    async def initialize_schema():
        app = CayuApp(
            task_store=SQLiteTaskStore(database),
            enable_logging=False,
        )
        await app.aclose()

    asyncio.run(initialize_schema())

    context = multiprocessing.get_context("spawn")
    barrier = context.Barrier(2)
    results = context.Queue()
    workers = [
        context.Process(
            target=_run_multiprocess_sqlite_dispatch,
            args=(database, request, barrier, results, f"process-worker-{index}"),
        )
        for index in range(2)
    ]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(timeout=45)
    try:
        alive = [worker for worker in workers if worker.is_alive()]
        if alive:
            for worker in alive:
                worker.terminate()
                worker.join(timeout=5)
            raise AssertionError("Concurrent SQLite dispatch processes did not finish")
        assert [worker.exitcode for worker in workers] == [0, 0]
        outcomes = [results.get(timeout=5) for _ in workers]
        assert all(outcome[0] == "ok" for outcome in outcomes), outcomes
        assert {outcome[1] for outcome in outcomes} == {"scc-opportunity-intent-1"}
        assert outcomes[0][2] == outcomes[1][2]
    finally:
        results.close()
        results.join_thread()

    async def verify_one_task():
        from cayu import CayuApp
        from cayu.storage.sqlite import SQLiteTaskStore
        from cayu.tasks import TaskQuery

        app = CayuApp(
            task_store=SQLiteTaskStore(database),
            enable_logging=False,
        )
        try:
            tasks = await app.task_store.list_tasks(TaskQuery())
            assert len(tasks) == 1
            assert tasks[0].id == "scc-opportunity-intent-1"
            assert tasks[0].input == outcomes[0][2]
        finally:            await app.aclose()

    asyncio.run(verify_one_task())


    # Inspect SQLite's own integrity and foreign-key invariants after both
    # writer processes have exited and a fresh CAYU store has reopened the DB.
    import sqlite3

    connection = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    try:
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    finally:
        connection.close()



def _run_sqlite_dispatch_then_die_after_commit(database, request, committed_event):
    """Commit a real CAYU task receipt, signal the parent, then kill this process."""
    import os

    from cayu import CayuApp
    from cayu.storage.sqlite import SQLiteTaskStore
    from operations.opportunity_tasks import register_opportunity_evaluation_task_type

    class DieAfterCommitStore(SQLiteTaskStore):
        async def create_task_operation(self, task_request, operation):
            task = await super().create_task_operation(task_request, operation)
            committed_event.set()
            os._exit(73)

    async def exercise():
        app = CayuApp(
            task_store=DieAfterCommitStore(database),
            enable_logging=False,
        )
        register_opportunity_evaluation_task_type(app)
        client = FakeDispatchClient(state="SUBMITTED")
        client.intent.update(
            request_digest=request["request_digest"],
            runtime_name="cayu",
            runtime_execution_id="scc-opportunity-intent-1",
        )
        await submit_opportunity_evaluation(
            app, request=request, scc_dispatch_client=client, worker_id="crash-worker"
        )

    asyncio.run(exercise())


def test_dispatch_bridge_recovers_after_writer_process_dies_post_commit(tmp_path):
    """A real process death after SQLite commit must replay the same native task."""
    import multiprocessing

    from cayu import CayuApp
    from cayu.storage.sqlite import SQLiteTaskStore
    from cayu.tasks import TaskQuery
    from operations.opportunity_tasks import register_opportunity_evaluation_task_type

    database = str(tmp_path / "cayu-post-commit-process-death.sqlite")
    request = valid_request()

    async def initialize_schema():
        app = CayuApp(task_store=SQLiteTaskStore(database), enable_logging=False)
        await app.aclose()

    asyncio.run(initialize_schema())

    context = multiprocessing.get_context("spawn")
    committed = context.Event()
    writer = context.Process(
        target=_run_sqlite_dispatch_then_die_after_commit,
        args=(database, request, committed),
    )
    writer.start()
    writer.join(timeout=45)
    if writer.is_alive():
        writer.terminate()
        writer.join(timeout=5)
        raise AssertionError("Crash-injection writer did not terminate")
    assert writer.exitcode == 73
    assert committed.is_set(), "writer died before the post-commit signal"

    async def recover_and_verify():
        app = CayuApp(task_store=SQLiteTaskStore(database), enable_logging=False)
        register_opportunity_evaluation_task_type(app)
        client = FakeDispatchClient(state="SUBMITTED")
        client.intent.update(
            request_digest=request["request_digest"],
            runtime_name="cayu",
            runtime_execution_id="scc-opportunity-intent-1",
        )
        try:
            recovered = await submit_opportunity_evaluation(
                app, request=request, scc_dispatch_client=client,
                worker_id="post-crash-recovery",
            )
            tasks = await app.task_store.list_tasks(TaskQuery())
            assert recovered.id == "scc-opportunity-intent-1"
            assert len(tasks) == 1
            assert tasks[0].id == recovered.id
            assert tasks[0].input == recovered.input

            from cayu.tasks import TaskCreate, TaskCreationConflict, TaskCreationOperation
            declaration = app.get_task_type(OPPORTUNITY_EVALUATION_TASK)
            conflicting = TaskCreate(
                task_id=recovered.id,
                type=OPPORTUNITY_EVALUATION_TASK,
                title="SCC-governed OPC opportunity evaluation",
                description="Execute only the opportunity evaluation authorized by SCC.",
                input={**recovered.input, "idea": "changed after process death"},
                metadata=dict(recovered.metadata),
            )
            try:
                await app.create_task_operation(
                    conflicting,
                    TaskCreationOperation(operation_id="intent-1", declaration=declaration),
                )
            except TaskCreationConflict:
                pass
            else:
                raise AssertionError("Changed content must conflict after crash recovery")
            assert len(await app.task_store.list_tasks(TaskQuery())) == 1
        finally:
            await app.aclose()

    asyncio.run(recover_and_verify())


def test_dispatch_bridge_replays_same_operation_after_sqlite_backup_restore(tmp_path):
    """SQLite online backup restores the durable CAYU receipt and replay identity."""
    import sqlite3

    from cayu import CayuApp
    from cayu.storage.sqlite import SQLiteTaskStore
    from cayu.tasks import TaskQuery
    from operations.opportunity_tasks import register_opportunity_evaluation_task_type

    source = str(tmp_path / "cayu-backup-source.sqlite")
    backup = str(tmp_path / "cayu-logical-backup.sqlite")
    restored = str(tmp_path / "cayu-restored.sqlite")
    request = valid_request()
    task_id = "scc-opportunity-intent-1"

    def submitted_client():
        client = FakeDispatchClient(state="SUBMITTED")
        client.intent.update(
            request_digest=request["request_digest"],
            runtime_name="cayu",
            runtime_execution_id=task_id,
        )
        return client

    async def create_source_receipt():
        app = CayuApp(task_store=SQLiteTaskStore(source), enable_logging=False)
        register_opportunity_evaluation_task_type(app)
        try:
            created = await submit_opportunity_evaluation(
                app, request=request, scc_dispatch_client=submitted_client(),
                worker_id="backup-source-writer",
            )
            assert created.id == task_id
            assert len(await app.task_store.list_tasks(TaskQuery())) == 1
        finally:
            await app.aclose()

    asyncio.run(create_source_receipt())

    # SQLite's backup API produces a consistent database image, including WAL
    # state; do not copy a live database file with ordinary filesystem copying.
    with sqlite3.connect(source) as source_connection:
        with sqlite3.connect(backup) as backup_connection:
            source_connection.backup(backup_connection)

    with sqlite3.connect(backup) as backup_connection:
        with sqlite3.connect(restored) as restored_connection:
            backup_connection.backup(restored_connection)

    async def reopen_restored_store_and_replay():
        app = CayuApp(task_store=SQLiteTaskStore(restored), enable_logging=False)
        register_opportunity_evaluation_task_type(app)
        try:
            replayed = await submit_opportunity_evaluation(
                app, request=request, scc_dispatch_client=submitted_client(),
                worker_id="backup-restore-replay",
            )
            tasks = await app.task_store.list_tasks(TaskQuery())
            assert replayed.id == task_id
            assert len(tasks) == 1
            assert tasks[0].id == task_id
            assert tasks[0].input == replayed.input
        finally:
            await app.aclose()

    asyncio.run(reopen_restored_store_and_replay())

    with sqlite3.connect(f"file:{restored}?mode=ro", uri=True) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []

def test_sqlite_rejects_truncated_backup_before_restore(tmp_path):
    """A truncated backup must fail SQLite integrity validation before restore."""
    import sqlite3

    import pytest

    source = tmp_path / "valid-source.sqlite"
    truncated = tmp_path / "truncated-backup.sqlite"

    with sqlite3.connect(source) as connection:
        connection.execute("CREATE TABLE backup_probe (id INTEGER PRIMARY KEY, value TEXT)")
        connection.execute(
            "INSERT INTO backup_probe (id, value) VALUES (?, ?)",
            (1, "committed"),
        )

    # Produce a real SQLite backup first, then simulate an incomplete transfer.
    with sqlite3.connect(source) as source_connection:
        with sqlite3.connect(truncated) as backup_connection:
            source_connection.backup(backup_connection)

    payload = truncated.read_bytes()
    assert len(payload) > 100
    truncated.write_bytes(payload[:64])

    # Validation is performed read-only. A malformed artifact is rejected;
    # it is never opened as a writable CAYU store or replayed.
    with pytest.raises(sqlite3.DatabaseError):
        with sqlite3.connect(f"file:{truncated}?mode=ro", uri=True) as connection:
            connection.execute("PRAGMA integrity_check").fetchone()

def test_dispatch_bridge_preserves_explicitly_empty_authorized_workstream_scope():
    from operations.opportunity_dispatch import _task_input

    request = valid_request()
    request["authorized_workstream_ids"] = []
    task_input = _task_input(request, "intent-empty-workstreams")

    assert task_input["authorized_workstream_ids"] == []
    assert task_input["snapshot_id"] == "snapshot-c10-1"
    assert task_input["snapshot_digest_sha256"] == "a" * 64



def test_native_declared_creation_persists_bounded_restart_policy_and_receipt():
    from cayu import CayuApp
    from cayu.tasks import InMemoryTaskStore, TaskCreate, TaskCreationOperation
    from operations.opportunity_tasks import register_opportunity_evaluation_task_type

    async def exercise():
        store = InMemoryTaskStore()
        app = CayuApp(task_store=store, enable_logging=False)
        register_opportunity_evaluation_task_type(app)
        declaration = app.get_task_type(OPPORTUNITY_EVALUATION_TASK)
        request_input = {
            "project_id": "project-1",
            "plan_id": "plan-1",
            "scc_task_id": "scc-task-1",
            "request_id": "request-1",
            "authorization_ref": "auth-1",
            "dispatch_intent_ref": "intent-1",
            "request_digest": "a" * 64,
            "idea": "Native declared restart contract",
        }
        request = TaskCreate(
            task_id="scc-opportunity-intent-1",
            type=OPPORTUNITY_EVALUATION_TASK,
            input=request_input,
        )
        operation = TaskCreationOperation(
            operation_id="intent-1",
            declaration=declaration,
        )

        created = await app.create_task_operation(request, operation)
        replayed = await app.create_task_operation(request, operation)
        assert created.id == replayed.id == "scc-opportunity-intent-1"
        assert created.restartable is True
        assert created.max_restarts == 2
        assert created.restart_count == 0
        assert created.claim_generation == 0
        assert created.input == request_input
        assert replayed.restartable is True and replayed.max_restarts == 2
        await app.aclose()

    asyncio.run(exercise())


def test_sigkill_recovery_reuses_exact_native_task_and_fences_old_claim(tmp_path):
    import subprocess
    import sys
    import time
    from pathlib import Path

    from cayu import CayuApp
    from cayu.storage.sqlite import SQLiteTaskStore
    from cayu.tasks import TaskCreate, TaskCreationOperation, TaskQuery
    from operations.opportunity_tasks import register_opportunity_evaluation_task_type
    database = tmp_path / "opportunity-worker-loss.sqlite"
    ready = tmp_path / "worker-ready"
    worker_error = tmp_path / "worker-ready.error"
    helper = Path(__file__).with_name("opportunity_worker_loss_process.py")
    task_id = "scc-opportunity-intent-worker-loss"

    async def create_native_task():
        store = SQLiteTaskStore(database)
        app = CayuApp(task_store=store, enable_logging=False)
        register_opportunity_evaluation_task_type(app)
        declaration = app.get_task_type(OPPORTUNITY_EVALUATION_TASK)
        task = await app.create_task_operation(
            TaskCreate(
                task_id=task_id,
                type=OPPORTUNITY_EVALUATION_TASK,
                input={
                    "project_id": "project-1",
                    "plan_id": "plan-1",
                    "scc_task_id": "scc-task-1",
                    "request_id": "request-1",
                    "authorization_ref": "auth-1",
                    "dispatch_intent_ref": "intent-worker-loss",
                    "request_digest": "b" * 64,
                    "idea": "Prove worker process-loss recovery",
                },
            ),
            TaskCreationOperation(
                operation_id="intent-worker-loss",
                declaration=declaration,
            ),
        )
        assert task.restartable is True and task.max_restarts == 2
        await app.aclose()
        await store.close()

    asyncio.run(create_native_task())
    first = subprocess.Popen(
        [sys.executable, str(helper), str(database), str(ready), "block"],
        cwd=Path(__file__).resolve().parents[1],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        deadline = time.monotonic() + 15
        while not ready.exists() and not worker_error.exists() and first.poll() is None and time.monotonic() < deadline:
            time.sleep(0.02)
        if worker_error.exists():
            raise AssertionError("first worker failed before claiming the task:\\n" + worker_error.read_text(encoding="utf-8"))
        if not ready.exists():
            if first.poll() is None:
                first.kill()
            stdout, stderr = first.communicate(timeout=10)
            raise AssertionError(f"first worker did not claim task; returncode={first.returncode}\\nstdout={stdout}\\nstderr={stderr}")
        first_claim = ready.read_text(encoding="utf-8")
        assert first_claim.startswith(f"{task_id}:1:0")

        first.kill()
        first.communicate(timeout=10)
        assert first.returncode == -9

        worker_error.unlink(missing_ok=True)
        second = subprocess.run(
            [sys.executable, str(helper), str(database), str(ready), "finish"],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert second.returncode == 0, second.stdout + second.stderr + (worker_error.read_text(encoding="utf-8") if worker_error.exists() else "")

        async def inspect_recovered_task():
            store = SQLiteTaskStore(database)
            try:
                tasks = await store.list_tasks(TaskQuery(type=OPPORTUNITY_EVALUATION_TASK))
                assert len(tasks) == 1
                recovered = tasks[0]
                assert recovered.id == task_id
                assert recovered.status.value == "completed"
                assert recovered.restartable is True
                assert recovered.max_restarts == 2
                assert recovered.restart_count == 1
                # CAYU 0.37.0 may advance the fencing generation while its
                # worker supervisor renews/reclaims leases. The contract is
                # monotonic fencing, not a fixed increment of exactly one.
                first_generation = int(first_claim.split(":")[1])
                assert recovered.claim_generation > first_generation
                assert len(recovered.restart_history) == 1
                assert recovered.result == {
                    "task_id": task_id,
                    "claim_generation": recovered.claim_generation,
                    "restart_count": 1,
                    "restart_history_length": 1,
                }
            finally:
                await store.close()

        asyncio.run(inspect_recovered_task())
    finally:
        if first.poll() is None:
            first.kill()
            first.communicate(timeout=10)


def test_native_opportunity_task_cancels_after_two_worker_loss_restarts(tmp_path):
    """Exercise CAYU's durable restart cap against a real SQLite task store."""
    from datetime import UTC, datetime, timedelta

    from cayu.tasks import (
        AbandonedTaskEvidence,
        TaskCreate,
        TaskQuery,
        TaskStatus,
        cancelled_at_restart_limit,
        reconcile_abandoned_tasks,
    )
    from cayu.storage.sqlite import SQLiteTaskStore

    class Clock:
        def __init__(self):
            self.value = datetime.now(UTC).replace(microsecond=0) - timedelta(hours=1)

        def __call__(self):
            return self.value

    async def exercise():
        clock = Clock()
        store = SQLiteTaskStore(tmp_path / "restart-limit.sqlite", ownership_clock=clock)
        task_id = "scc-opportunity-restart-limit"
        try:
            await store.create_task(
                TaskCreate(
                    task_id=task_id,
                    type=OPPORTUNITY_EVALUATION_TASK,
                    restartable=True,
                    max_restarts=2,
                )
            )

            async def lose_worker(worker_id):
                claimed = await store.claim_task(
                    worker_id,
                    TaskQuery(type=OPPORTUNITY_EVALUATION_TASK),
                    lease_seconds=60,
                )
                assert claimed is not None and claimed.id == task_id
                started = await store.mark_claimed_task_execution_started(
                    task_id,
                    worker_id,
                    claim_generation=claimed.claim_generation,
                )
                assert started.worker_id == worker_id
                assert started.lease_expires_at is not None
                clock.value = started.lease_expires_at + timedelta(seconds=1)
                await store.reclaim_expired(query=TaskQuery(type=OPPORTUNITY_EVALUATION_TASK))
                fenced = await store.load_task(task_id)
                assert fenced is not None
                assert fenced.status is TaskStatus.CLAIMED
                assert fenced.status_reason == "cancellation_requested"
                assert fenced.status_payload["error"]["code"] == "task_worker_lease_expired_after_dispatch"
                return fenced

            async def reconcile_loss():
                return await reconcile_abandoned_tasks(
                    store,
                    live_worker_ids=(),
                    validator_id="scc-cayu.worker-loss-test",
                    validator_version="1",
                    evidence_for=lambda _task: AbandonedTaskEvidence(
                        evidence_id="isolated-process-loss",
                        outcome="quiescent",
                    ),
                    settlement="restart",
                    query=TaskQuery(type=OPPORTUNITY_EVALUATION_TASK),
                )

            for expected_restart in (1, 2):
                await lose_worker(f"lost-worker-{expected_restart}")
                settled = await reconcile_loss()
                assert [task.id for task in settled] == [task_id]
                task = await store.load_task(task_id)
                assert task is not None
                assert task.status is TaskStatus.PENDING
                assert task.restart_count == expected_restart
                assert len(task.restart_history) == expected_restart

            await lose_worker("lost-worker-third-attempt")
            settled = await reconcile_loss()
            assert [task.id for task in settled] == [task_id]
            terminal = await store.load_task(task_id)
            assert terminal is not None
            assert terminal.status is TaskStatus.CANCELLED
            assert terminal.restart_count == 2
            assert len(terminal.restart_history) == 2
            assert cancelled_at_restart_limit(terminal)
            assert terminal.status_payload["cancellation_reconciliation"]["evidence"]["evidence_id"].startswith(
                "restart-limit-reached:"
            )
            assert await store.claim_task(
                "must-not-reclaim",
                TaskQuery(type=OPPORTUNITY_EVALUATION_TASK),
                lease_seconds=60,
            ) is None
        finally:
            await store.close()

    asyncio.run(exercise())
