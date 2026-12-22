"""SCC-fenced admission adapter for CAYU's native task enqueue API.

This module deliberately injects CAYU's documented enqueue callable. It does not
create a second queue or runtime. SCC intent/permit validation remains authoritative.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Any, Mapping, Protocol

from .scc_dispatch import SCCDispatchClient, SCCDispatchAPIError


def canonical_scc_request_digest(*, project_id: str, plan_id: str, scc_task_id: str,
                                 request_id: str, idea: str,
                                 context: Mapping[str, Any]) -> str:
    """Match SCC opportunity_request_digest canonicalization exactly."""
    values = {
        "project_id": project_id, "plan_id": plan_id,
        "scc_task_id": scc_task_id, "request_id": request_id,
        "idea": idea, "context": dict(context),
    }
    for key in ("project_id", "plan_id", "scc_task_id", "request_id", "idea"):
        if not isinstance(values[key], str) or not values[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    try:
        encoded = json.dumps(values, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("SCC request context must be canonical JSON") from exc
    return hashlib.sha256(encoded).hexdigest()


class GovernedAdmissionError(RuntimeError):
    """Fail-closed error while admitting an SCC-authorized CAYU task."""


class NativeTaskEnqueuer(Protocol):
    async def __call__(
        self, *, task_type: str, payload: Mapping[str, Any], idempotency_key: str
    ) -> Mapping[str, Any]: ...


@dataclass(frozen=True)
class GovernedTaskReceipt:
    intent_id: str
    permit_id: str
    request_digest: str
    worker_id: str
    fencing_token: int
    runtime_name: str
    runtime_execution_id: str
    status: str


class SCCGovernedCayuAdmission:
    """Consumes SCC's exact permit immediately before native CAYU task admission."""

    def __init__(
        self, *, scc: SCCDispatchClient, enqueue_native: NativeTaskEnqueuer,
        worker_id: str, motor_id: str, runtime_name: str = "cayu",
        lease_seconds: int = 60,
    ) -> None:
        if not callable(enqueue_native):
            raise ValueError("CAYU native enqueue callable is required")
        if not all(isinstance(v, str) and v.strip() for v in
                   (worker_id, motor_id, runtime_name)):
            raise ValueError("worker_id, motor_id and runtime_name are required")
        if not isinstance(lease_seconds, int) or lease_seconds < 5:
            raise ValueError("lease_seconds must be at least 5")
        self.scc = scc
        self.enqueue_native = enqueue_native
        self.worker_id = worker_id
        self.motor_id = motor_id
        self.runtime_name = runtime_name
        self.lease_seconds = lease_seconds

    async def admit(
        self, *, intent_id: str, permit_id: str, project_id: str,
        plan_id: str, task_id: str, request_digest: str,
        task_type: str, agent_id: str, manifest_id: str,
        manifest_digest: str, policy_ref: str, tools_ref: str,
        payload: Mapping[str, Any],
    ) -> GovernedTaskReceipt:
        required = (intent_id, permit_id, project_id, plan_id, task_id,
                    request_digest, task_type, agent_id, manifest_id,
                    manifest_digest, policy_ref, tools_ref)
        if any(not isinstance(v, str) or not v.strip() for v in required):
            raise GovernedAdmissionError("all dispatch and manifest references are required")
        if not isinstance(payload, Mapping):
            raise GovernedAdmissionError("payload must be a mapping")
        # The digest must cover the exact manifest and its policy/tool bindings.
        # A post-authorization comparison of unbound manifest fields is insufficient.
        request = payload.get("scc_request")
        if not isinstance(request, Mapping):
            raise GovernedAdmissionError("payload must carry the canonical scc_request envelope")
        context = request.get("context")
        if not isinstance(context, Mapping):
            raise GovernedAdmissionError("scc_request.context must be an object")
        manifest = payload.get("prompt_manifest")
        if not isinstance(manifest, Mapping):
            raise GovernedAdmissionError("payload must carry the exact prompt_manifest")
        manifest_scope = {
            "project_id": project_id,
            "agent_id": agent_id,
            "manifest_id": manifest_id,
            "digest_sha256": manifest_digest,
        }
        for key, value in manifest_scope.items():
            if manifest.get(key) != value:
                raise GovernedAdmissionError(
                    f"prompt manifest mismatch for {key}; refusing task admission"
                )
        if context.get("prompt_manifest") != dict(manifest):
            raise GovernedAdmissionError(
                "top-level prompt_manifest differs from the manifest covered by SCC digest"
            )
        request_scope = {
            "project_id": project_id, "plan_id": plan_id, "scc_task_id": task_id,
        }
        for key, value in request_scope.items():
            if request.get(key) != value:
                raise GovernedAdmissionError(
                    f"canonical SCC request scope mismatch for {key}"
                )

        binding = context.get("agent_execution")
        expected_binding = {
            "agent_id": agent_id, "manifest_id": manifest_id,
            "manifest_digest": manifest_digest, "policy_ref": policy_ref,
            "tools_ref": tools_ref,
        }
        if not isinstance(binding, Mapping) or dict(binding) != expected_binding:
            raise GovernedAdmissionError(
                "canonical SCC request context must bind the exact agent, manifest, policy and tools"
            )
        try:
            digest = canonical_scc_request_digest(
                project_id=str(request.get("project_id", "")),
                plan_id=str(request.get("plan_id", "")),
                scc_task_id=str(request.get("scc_task_id", "")),
                request_id=str(request.get("request_id", "")),
                idea=str(request.get("idea", "")), context=context,
            )
        except (TypeError, ValueError) as exc:
            raise GovernedAdmissionError(f"invalid canonical SCC request: {exc}") from exc
        if digest != request_digest:
            raise GovernedAdmissionError(
                "request_digest does not cover the supplied prompt manifest and execution bindings"
            )

        try:
            intent = await self.scc.get_intent(intent_id)
            expected = {
                "intent_id": intent_id,
                "project_id": project_id,
                "plan_id": plan_id,
                "task_id": task_id,
                "motor_id": self.motor_id,
                "request_digest": digest,
            }
            for key, value in expected.items():
                if value is None or intent.get(key) != value:
                    raise GovernedAdmissionError(
                        f"SCC intent mismatch for {key}; refusing task admission"
                    )
            claim = await self.scc.claim_intent(
                intent_id, worker_id=self.worker_id,
                lease_seconds=self.lease_seconds,
            )
            fencing_token = claim.get("fencing_token")
            if not isinstance(fencing_token, int) or fencing_token < 1:
                raise GovernedAdmissionError("SCC did not return a valid fencing token")

            await self.scc.mark_submission_started(
                intent_id, worker_id=self.worker_id,
                fencing_token=fencing_token,
            )
            permit = await self.scc.consume_dispatch_permit(
                permit_id, intent_id=intent_id, motor_id=self.motor_id,
                request_digest=digest,
            )
            if permit.get("status") != "CONSUMED":
                raise GovernedAdmissionError("SCC did not confirm permit consumption")

            # Idempotency key is the SCC intent, never a newly generated task key.
            runtime = await self.enqueue_native(
                task_type=task_type, payload={
                    **dict(payload),
                    "scc_governance": {
                        "intent_id": intent_id, "permit_id": permit_id,
                        "request_digest": digest, "project_id": project_id,
                        "plan_id": plan_id, "task_id": task_id, "agent_id": agent_id,
                        "prompt_manifest_id": manifest_id,
                        "prompt_manifest_digest": manifest_digest,
                        "policy_ref": policy_ref, "tools_ref": tools_ref,
                        "fencing_token": fencing_token,
                    },
                }, idempotency_key=intent["idempotency_key"],
            )
            if not isinstance(runtime, Mapping):
                raise GovernedAdmissionError("CAYU enqueue must return a receipt mapping")
            execution_id = runtime.get("task_id") or runtime.get("execution_id")
            if not isinstance(execution_id, str) or not execution_id.strip():
                raise GovernedAdmissionError("CAYU receipt lacks task_id/execution_id")

            await self.scc.record_runtime_submission(
                intent_id, worker_id=self.worker_id, fencing_token=fencing_token,
                runtime_name=self.runtime_name, runtime_execution_id=execution_id,
                status="SUBMITTED",
            )
            return GovernedTaskReceipt(
                intent_id, permit_id, digest, self.worker_id, fencing_token,
                self.runtime_name, execution_id, "SUBMITTED",
            )
        except (GovernedAdmissionError, SCCDispatchAPIError):
            # A failure after submission-started is intentionally not retried here.
            # SCC's recovery/reconciliation lifecycle must resolve uncertain outcomes.
            raise
