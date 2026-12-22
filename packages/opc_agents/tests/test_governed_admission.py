from __future__ import annotations

import unittest

from opc_agents.governed_admission import (
    GovernedAdmissionError,
    SCCGovernedCayuAdmission,
    canonical_scc_request_digest,
)


class FakeSCC:
    def __init__(self, *, permit_status="CONSUMED", digest):
        self.calls = []
        self.intent = {
            "intent_id": "intent-1", "project_id": "project-1",
            "plan_id": "plan-1", "task_id": "task-1",
            "motor_id": "motor-1", "request_digest": digest,
            "idempotency_key": "idempotency-1",
        }
        self.permit_status = permit_status

    async def get_intent(self, intent_id):
        self.calls.append(("get_intent", intent_id))
        return dict(self.intent)

    async def claim_intent(self, intent_id, *, worker_id, lease_seconds):
        self.calls.append(("claim_intent", intent_id, worker_id, lease_seconds))
        return {"fencing_token": 7}

    async def mark_submission_started(self, intent_id, *, worker_id, fencing_token):
        self.calls.append(("submission_started", intent_id, fencing_token))
        return {"state": "SUBMISSION_STARTED"}

    async def consume_dispatch_permit(self, permit_id, *, intent_id, motor_id, request_digest):
        self.calls.append(("consume", permit_id, intent_id, motor_id, request_digest))
        return {"status": self.permit_status}

    async def record_runtime_submission(self, intent_id, **kwargs):
        self.calls.append(("record_submission", intent_id, kwargs))
        return {"state": "SUBMITTED"}


class GovernedAdmissionTests(unittest.IsolatedAsyncioTestCase):
    @staticmethod
    def payload():
        context = {
            "prompt_manifest": {
                "project_id": "project-1", "agent_id": "sdlc.software_engineer",
                "manifest_id": "manifest-1", "digest_sha256": "manifest-digest",
            },
            "agent_execution": {
                "agent_id": "sdlc.software_engineer", "manifest_id": "manifest-1",
                "manifest_digest": "manifest-digest", "policy_ref": "policy-1",
                "tools_ref": "tools-1",
            },
        }
        request = {
            "project_id": "project-1", "plan_id": "plan-1", "scc_task_id": "task-1",
            "request_id": "request-1", "idea": "build module", "context": context,
        }
        request["digest"] = canonical_scc_request_digest(**{
            "project_id": request["project_id"], "plan_id": request["plan_id"],
            "scc_task_id": request["scc_task_id"], "request_id": request["request_id"],
            "idea": request["idea"], "context": context,
        })
        return {"request": "build module", "prompt_manifest": context["prompt_manifest"],
                "scc_request": request}

    async def test_exact_scc_intent_and_consumed_permit_precede_native_enqueue(self):
        payload = self.payload()
        scc = FakeSCC(digest=payload["scc_request"]["digest"])
        enqueued = []

        async def enqueue(**kwargs):
            enqueued.append(kwargs)
            return {"task_id": "cayu-task-88"}

        adapter = SCCGovernedCayuAdmission(
            scc=scc, enqueue_native=enqueue, worker_id="worker-1",
            motor_id="motor-1",
        )
        receipt = await adapter.admit(
            intent_id="intent-1", permit_id="permit-1",
            project_id="project-1", plan_id="plan-1", task_id="task-1",
            request_digest=payload["scc_request"]["digest"], task_type="scc.execute",
            agent_id="sdlc.software_engineer", manifest_id="manifest-1",
            manifest_digest="manifest-digest", policy_ref="policy-1",
            tools_ref="tools-1", payload=payload,
        )
        self.assertEqual(receipt.runtime_execution_id, "cayu-task-88")
        self.assertEqual(enqueued[0]["idempotency_key"], "idempotency-1")
        self.assertEqual(enqueued[0]["payload"]["scc_governance"]["fencing_token"], 7)
        names = [call[0] for call in scc.calls]
        self.assertLess(names.index("consume"), len(names))
        self.assertLess(names.index("consume"), names.index("record_submission"))

    async def test_intent_digest_mismatch_fails_before_claim_or_enqueue(self):
        payload = self.payload()
        scc = FakeSCC(digest=payload["scc_request"]["digest"])
        called = []

        async def enqueue(**kwargs):
            called.append(kwargs)
            return {"task_id": "must-not-run"}

        adapter = SCCGovernedCayuAdmission(
            scc=scc, enqueue_native=enqueue, worker_id="worker-1",
            motor_id="motor-1",
        )
        with self.assertRaisesRegex(GovernedAdmissionError, "request_digest"):
            await adapter.admit(
                intent_id="intent-1", permit_id="permit-1",
                project_id="project-1", plan_id="plan-1", task_id="task-1",
                request_digest="wrong-digest", task_type="scc.execute",
                agent_id="sdlc.software_engineer", manifest_id="manifest-1",
                manifest_digest="manifest-digest", policy_ref="policy-1",
                tools_ref="tools-1", payload=payload,
            )
        self.assertEqual([call[0] for call in scc.calls], ["get_intent"])
        self.assertEqual(called, [])

    async def test_manifest_binding_tamper_fails_before_scc_claim(self):
        payload = self.payload()
        approved_digest = payload["scc_request"]["digest"]
        payload["scc_request"]["context"]["agent_execution"]["tools_ref"] = "tampered-tools"
        scc = FakeSCC(digest=approved_digest)
        enqueued = []

        async def enqueue(**kwargs):
            enqueued.append(kwargs)
            return {"task_id": "must-not-run"}

        adapter = SCCGovernedCayuAdmission(
            scc=scc, enqueue_native=enqueue, worker_id="worker-1",
            motor_id="motor-1",
        )
        with self.assertRaisesRegex(GovernedAdmissionError, "request_digest"):
            await adapter.admit(
                intent_id="intent-1", permit_id="permit-1",
                project_id="project-1", plan_id="plan-1", task_id="task-1",
                request_digest=approved_digest, task_type="scc.execute",
                agent_id="sdlc.software_engineer", manifest_id="manifest-1",
                manifest_digest="manifest-digest", policy_ref="policy-1",
                tools_ref="tampered-tools", payload=payload,
            )
        self.assertEqual(scc.calls, [])
        self.assertEqual(enqueued, [])

    async def test_unconsumed_permit_never_admits_task(self):
        payload = self.payload()
        scc = FakeSCC(permit_status="ISSUED", digest=payload["scc_request"]["digest"])
        called = []

        async def enqueue(**kwargs):
            called.append(kwargs)
            return {"task_id": "must-not-run"}

        adapter = SCCGovernedCayuAdmission(
            scc=scc, enqueue_native=enqueue, worker_id="worker-1",
            motor_id="motor-1",
        )
        with self.assertRaisesRegex(GovernedAdmissionError, "permit consumption"):
            await adapter.admit(
                intent_id="intent-1", permit_id="permit-1",
                project_id="project-1", plan_id="plan-1", task_id="task-1",
                request_digest=payload["scc_request"]["digest"], task_type="scc.execute",
                agent_id="sdlc.software_engineer", manifest_id="manifest-1",
                manifest_digest="manifest-digest", policy_ref="policy-1",
                tools_ref="tools-1", payload=payload,
            )
        self.assertEqual(called, [])


if __name__ == "__main__":
    unittest.main()
