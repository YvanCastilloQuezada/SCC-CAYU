from __future__ import annotations
import hashlib
import unittest
from pathlib import Path
import tempfile
from scc_core.transversal_agents import AGENT_ROLES, TransversalAgentCoordinator, TransversalAgentEventStore, TransversalLifecycleEvent
from scc_core.transversal_agent_worker import TransversalAgentWorker

def make_event(event_id):
    return TransversalLifecycleEvent.build(
        event_id=event_id, project_id="p1", request_id="r1", route_id="A",
        route_phase_id="A3_PREFACTIBILIDAD", enterprise_stage=4,
        lifecycle_stage_id="INVESTIGACION_CLASIFICACION", event_type="PHASE_UPDATED",
        correlation_id="c1", idempotency_key=event_id, actor_id="scc",
        context_digest_sha256=hashlib.sha256(b"ctx").hexdigest(), payload={"id": event_id},
    )

class TransversalAgentWorkerTests(unittest.TestCase):
    def test_worker_consumes_bounded_pending_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = TransversalAgentEventStore(Path(tmp) / "scc.sqlite3")
            calls = []
            handlers = {role: (lambda event, role=role: calls.append((role,event.event_id)) or {"ok":True}) for role in AGENT_ROLES}
            coordinator = TransversalAgentCoordinator(store, handlers)
            coordinator.enqueue(make_event("e1")); coordinator.enqueue(make_event("e2"))
            worker = TransversalAgentWorker(coordinator, worker_id="worker-1", batch_size=1)
            self.assertEqual(worker.run_once().completed, 6)
            self.assertEqual(len(calls), 6)
            self.assertEqual(worker.run_once().completed, 6)
            self.assertEqual(len(calls), 12)
            self.assertEqual(worker.run_once().scanned, 0)

    def test_failed_delivery_is_not_retried_on_each_poll(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = TransversalAgentEventStore(Path(tmp) / "scc.sqlite3")
            calls = []
            handlers = {role: (lambda event, role=role: calls.append(role) or {"ok":True}) for role in AGENT_ROLES}
            handlers["QCID"] = lambda event: (_ for _ in ()).throw(RuntimeError("qcid failure"))
            coordinator = TransversalAgentCoordinator(store, handlers)
            coordinator.enqueue(make_event("e1"))
            worker = TransversalAgentWorker(coordinator, worker_id="worker-1")
            self.assertEqual(worker.run_once().failed, 1)
            self.assertEqual(worker.run_once().scanned, 0)
            self.assertEqual(calls.count("QCID"), 0)

    def test_worker_recovers_only_explicitly_stale_running_deliveries(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = TransversalAgentEventStore(Path(tmp) / "scc.sqlite3")
            coordinator = TransversalAgentCoordinator(
                store, {role: (lambda event: {"ok": True}) for role in AGENT_ROLES},
            )
            coordinator.enqueue(make_event("e1"))
            self.assertTrue(store.claim("e1", "QCID"))
            worker = TransversalAgentWorker(coordinator, worker_id="worker-recovery")
            first_batch = worker.run_once()
            self.assertEqual(first_batch.scanned, 1)
            self.assertEqual(first_batch.completed, 5)
            self.assertEqual(first_batch.pending, 1)
            recovered = worker.recover_interrupted(older_than="2999-01-01T00:00:00+00:00")
            self.assertEqual(recovered, 1)
            batch = worker.run_once()
            self.assertEqual(batch.completed, 6)
            self.assertEqual(next(item for item in store.list_deliveries("e1") if item.agent_role == "QCID").state, "SUCCEEDED")

    def test_two_workers_cannot_execute_the_same_delivery_twice(self):
        import threading
        import time
        with tempfile.TemporaryDirectory() as tmp:
            store = TransversalAgentEventStore(Path(tmp) / "scc.sqlite3")
            calls = []
            lock = threading.Lock()
            def handler(event):
                time.sleep(0.02)
                with lock:
                    calls.append(event.event_id)
                return {"ok": True}
            coordinator = TransversalAgentCoordinator(
                store, {role: handler for role in AGENT_ROLES},
            )
            coordinator.enqueue(make_event("e1"))
            workers = [
                TransversalAgentWorker(coordinator, worker_id=f"worker-{i}")
                for i in range(2)
            ]
            threads = [threading.Thread(target=worker.run_once) for worker in workers]
            for thread in threads: thread.start()
            for thread in threads: thread.join(timeout=5)
            self.assertTrue(all(not thread.is_alive() for thread in threads))
            self.assertEqual(len(calls), 6)
            self.assertEqual(len(set(calls)), 1)
            self.assertTrue(all(item.state == "SUCCEEDED" for item in store.list_deliveries("e1")))

if __name__ == "__main__":
    unittest.main()
