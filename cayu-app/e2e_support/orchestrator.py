"""Lifecycle and HTTP helpers for the three-process SCC-CAYU E2E harness.

This module owns process startup/health/teardown only. It does not seed or
manufacture governance evidence and does not replace SCC, CAYU HTTP, the native
worker, SQLite task persistence, or ArtifactStore with test doubles.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


class E2EProcessError(RuntimeError):
    """An independent E2E service failed to start or respond."""


def reserve_local_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def wait_for_http(url: str, process: subprocess.Popen[Any], *, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    last_error: BaseException | None = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            stderr = ""
            if process.stderr is not None:
                try:
                    stderr = process.stderr.read()[-4000:]
                except (OSError, ValueError):
                    pass
            raise E2EProcessError(
                f"Process exited before {url} became healthy "
                f"(code={process.returncode}): {stderr}"
            )
        try:
            with urllib.request.urlopen(url, timeout=0.5) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError) as exc:
            last_error = exc
            time.sleep(0.05)
    raise E2EProcessError(f"Service health timeout for {url}: {last_error}")


def wait_for_file(
    path: str | Path,
    process: subprocess.Popen[Any],
    *,
    timeout: float = 20.0,
) -> None:
    """Wait for an explicit child-process readiness marker, not process creation."""
    marker = Path(path)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if marker.is_file():
            return
        if process.poll() is not None:
            stderr = ""
            if process.stderr is not None:
                try:
                    stderr = process.stderr.read()[-4000:]
                except (OSError, ValueError):
                    pass
            raise E2EProcessError(
                f"Process exited before readiness marker {marker} "
                f"(code={process.returncode}): {stderr}"
            )
        time.sleep(0.05)
    raise E2EProcessError(f"Process readiness timeout; marker not created: {marker}")


def http_json(
    method: str,
    url: str,
    *,
    body: dict[str, Any] | None = None,
    bearer_token: str | None = None,
    user_authorization_token: str | None = None,
    traceparent: str | None = None,
    timeout: float = 10.0,
) -> tuple[int, dict[str, Any]]:
    headers = {"Accept": "application/json"}
    payload = None
    if body is not None:
        payload = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if bearer_token is not None:
        headers["Authorization"] = f"Bearer {bearer_token}"
    if user_authorization_token is not None:
        headers["X-SCC-User-Authorization"] = f"Bearer {user_authorization_token}"
    if traceparent is not None:
        headers["traceparent"] = traceparent
    request = urllib.request.Request(url, data=payload, headers=headers, method=method)
    try:
        response_context = urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        response_context = exc
    with response_context as response:
        raw = response.read()
        try:
            value = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise E2EProcessError(f"{method} {url} returned invalid JSON") from exc
        if not isinstance(value, dict):
            raise E2EProcessError(f"{method} {url} returned a non-object JSON response")
        return int(response.status), value


class ThreeProcessHarness:
    """Start/stop SCC, CAYU HTTP and native worker as separate OS processes."""

    def __init__(self, *, environment: dict[str, str], python: str | None = None) -> None:
        self.environment = dict(environment)
        self.python = python or sys.executable
        self.processes: list[subprocess.Popen[Any]] = []
        self.ports = {
            "scc": reserve_local_port(),
            "cayu": reserve_local_port(),
        }

    def _start(self, role: str, *, port: int | None = None) -> subprocess.Popen[Any]:
        command = [self.python, "-m", "e2e_support.process", role]
        if port is not None:
            command.extend(["--host", "127.0.0.1", "--port", str(port)])
        process = subprocess.Popen(
            command,
            env=self.environment,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.processes.append(process)
        return process

    def start_scc(self) -> str:
        process = self._start("scc-http", port=self.ports["scc"])
        url = f"http://127.0.0.1:{self.ports['scc']}"
        wait_for_http(url + "/healthz", process)
        return url

    def start_cayu(self) -> str:
        process = self._start("cayu-http", port=self.ports["cayu"])
        url = f"http://127.0.0.1:{self.ports['cayu']}"
        # CAYU's app router has no liveness endpoint contract of its own.
        # Probe the machine route with an intentionally invalid bearer; 401
        # proves the real router is mounted and fail-closed.
        deadline = time.monotonic() + 20.0
        last_status = None
        while time.monotonic() < deadline:
            if process.poll() is not None:
                wait_for_http(url + "/healthz", process, timeout=0.1)
            try:
                status, _ = http_json(
                    "GET", url + "/app/internal/scc/opportunity-evaluations/e2e-probe",
                    bearer_token="invalid-e2e-probe-token", timeout=0.5,
                )
                last_status = status
                if status == 401:
                    return url
            except (OSError, urllib.error.URLError):
                time.sleep(0.05)
                continue
            if last_status is not None:
                time.sleep(0.05)
        raise E2EProcessError(f"CAYU machine router did not become ready; last status={last_status}")

    def start_worker(self) -> subprocess.Popen[Any]:
        marker = self.environment.get("SCC_CAYU_E2E_WORKER_READY_FILE", "").strip()
        if not marker:
            raise E2EProcessError(
                "SCC_CAYU_E2E_WORKER_READY_FILE must point to a per-run readiness marker"
            )
        marker_path = Path(marker).expanduser().resolve()
        marker_path.parent.mkdir(parents=True, exist_ok=True)
        marker_path.unlink(missing_ok=True)
        process = self._start("cayu-worker")
        try:
            wait_for_file(marker_path, process)
        except Exception:
            self.close()
            raise
        return process

    def start_specification_worker(self) -> subprocess.Popen[Any]:
        """Start the native specification worker as an independent CAYU process."""
        marker = self.environment.get(
            "SCC_CAYU_E2E_SPECIFICATION_WORKER_READY_FILE", ""
        ).strip()
        if not marker:
            raise E2EProcessError(
                "SCC_CAYU_E2E_SPECIFICATION_WORKER_READY_FILE must point to a per-run readiness marker"
            )
        marker_path = Path(marker).expanduser().resolve()
        marker_path.parent.mkdir(parents=True, exist_ok=True)
        marker_path.unlink(missing_ok=True)
        process = self._start("cayu-specification-worker")
        try:
            wait_for_file(marker_path, process)
        except Exception:
            self.close()
            raise
        return process

    def start_specification_verification_worker(self) -> subprocess.Popen[Any]:
        """Start the native verification worker with a per-run readiness marker."""
        marker = self.environment.get(
            "SCC_CAYU_E2E_SPECIFICATION_VERIFICATION_WORKER_READY_FILE", ""
        ).strip()
        if not marker:
            raise E2EProcessError(
                "SCC_CAYU_E2E_SPECIFICATION_VERIFICATION_WORKER_READY_FILE "
                "must point to a per-run readiness marker"
            )
        marker_path = Path(marker).expanduser().resolve()
        marker_path.parent.mkdir(parents=True, exist_ok=True)
        marker_path.unlink(missing_ok=True)
        process = self._start("cayu-specification-verification-worker")
        try:
            wait_for_file(marker_path, process)
        except Exception:
            self.close()
            raise
        return process

    def close(self) -> None:
        for process in reversed(self.processes):
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
        self.processes.clear()

    def __enter__(self) -> "ThreeProcessHarness":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()


def wait_for_json_condition(
    method: str,
    url: str,
    *,
    bearer_token: str,
    predicate,
    timeout: float = 60.0,
    interval: float = 0.2,
) -> dict[str, Any]:
    """Poll a real machine endpoint until its JSON projection satisfies a condition."""
    deadline = time.monotonic() + timeout
    last_status: int | None = None
    last_payload: dict[str, Any] = {}
    last_error: BaseException | None = None
    while time.monotonic() < deadline:
        try:
            last_status, last_payload = http_json(
                method, url, bearer_token=bearer_token, timeout=2.0
            )
            if last_status == 200 and predicate(last_payload):
                return last_payload
            if last_status not in (200, 404, 409, 503):
                raise E2EProcessError(
                    f"Unexpected HTTP {last_status} while polling {url}: {last_payload}"
                )
        except (OSError, urllib.error.URLError) as exc:
            last_error = exc
        time.sleep(interval)
    raise E2EProcessError(
        f"Timed out waiting for {url}; last_status={last_status}, "
        f"last_payload={last_payload}, last_error={last_error}"
    )


def submit_and_replay_cayu_opportunity(
    base_url: str,
    payload: dict[str, Any],
    *,
    bearer_token: str,
) -> dict[str, Any]:
    """Submit one SCC-authorized operation and prove exact HTTP replay identity.

    The caller must supply the already persisted SCC dispatch intent and its
    original authorization. This helper never creates or renews authorization.
    """
    intent_id = payload.get("dispatch_intent_ref")
    if not isinstance(intent_id, str) or not intent_id.strip():
        raise E2EProcessError("E2E dispatch payload has no dispatch_intent_ref")
    url = f"{base_url.rstrip('/')}/app/internal/scc/opportunity-evaluations"
    status, first = http_json(
        "POST", url, body=payload, bearer_token=bearer_token, timeout=15.0
    )
    if status != 200:
        raise E2EProcessError(
            f"CAYU dispatch returned HTTP {status}: {first}"
        )
    task_id = first.get("task_id")
    if (
        first.get("status") != "SUBMITTED"
        or first.get("dispatch_intent_ref") != intent_id
        or not isinstance(task_id, str)
        or not task_id.strip()
    ):
        raise E2EProcessError("CAYU dispatch response does not bind the submitted intent")

    replay_status, replay = http_json(
        "POST", url, body=payload, bearer_token=bearer_token, timeout=15.0
    )
    if replay_status != 200:
        raise E2EProcessError(
            f"CAYU exact dispatch replay returned HTTP {replay_status}: {replay}"
        )
    if (
        replay.get("status") != "SUBMITTED"
        or replay.get("dispatch_intent_ref") != intent_id
        or replay.get("task_id") != task_id
    ):
        raise E2EProcessError(
            "CAYU exact dispatch replay changed the task or intent identity"
        )
    return first



def run_cayu_opportunity_http_cycle(
    base_url: str,
    payload: dict[str, Any],
    *,
    dispatch_token: str,
    readback_token: str,
    expected_snapshot_id: str,
    expected_snapshot_digest: str,
    timeout: float = 120.0,
) -> tuple[dict[str, Any], dict[str, Any], bytes]:
    """Compose native dispatch, exact replay, terminal wait and verified readback.

    SCC must have persisted and approved the payload before this function is
    called. This function does not create governance records or authorizations.
    """
    submission = submit_and_replay_cayu_opportunity(
        base_url, payload, bearer_token=dispatch_token
    )
    task = wait_for_cayu_terminal_task(
        base_url,
        submission["task_id"],
        bearer_token=readback_token,
        timeout=timeout,
    )
    projection, content = read_verified_cayu_artifact(
        base_url,
        task,
        bearer_token=readback_token,
        expected_snapshot_id=expected_snapshot_id,
        expected_snapshot_digest=expected_snapshot_digest,
    )
    if task.get("id") != submission["task_id"]:
        raise E2EProcessError("terminal CAYU task differs from the submitted task")
    if task.get("input", {}).get("dispatch_intent_ref") != payload.get("dispatch_intent_ref"):
        raise E2EProcessError("terminal CAYU task is not bound to the submitted dispatch intent")
    return submission, projection, content


def wait_for_cayu_terminal_task(
    base_url: str,
    task_id: str,
    *,
    bearer_token: str,
    timeout: float = 120.0,
) -> dict[str, Any]:
    """Wait for native CAYU task completion, not merely HTTP submission."""
    result = wait_for_json_condition(
        "GET",
        f"{base_url.rstrip('/')}/app/internal/scc/opportunity-evaluations/{task_id}",
        bearer_token=bearer_token,
        predicate=lambda value: value.get("status") in {"completed", "failed", "cancelled"},
        timeout=timeout,
    )
    if result.get("status") != "completed":
        raise E2EProcessError(
            f"CAYU task did not complete successfully: {result.get('status')}"
        )
    if not isinstance(result.get("result"), dict):
        raise E2EProcessError("Completed CAYU task has no durable result object")
    return result


def read_verified_cayu_artifact(
    base_url: str,
    task: dict[str, Any],
    *,
    bearer_token: str,
    expected_snapshot_id: str,
    expected_snapshot_digest: str,
) -> tuple[dict[str, Any], bytes]:
    """Read artifact bytes over CAYU HTTP and independently verify receipt binding."""
    import base64
    import hashlib

    result = task.get("result")
    receipt = result.get("receipt") if isinstance(result, dict) else None
    if not isinstance(receipt, dict):
        raise E2EProcessError("CAYU task result has no publication receipt")
    artifact_id = receipt.get("artifact_id")
    if not isinstance(artifact_id, str) or not artifact_id:
        raise E2EProcessError("CAYU receipt has no artifact_id")
    task_id = task.get("id")
    if not isinstance(task_id, str) or not task_id:
        raise E2EProcessError("CAYU task projection has no task ID")

    status, projection = http_json(
        "GET",
        f"{base_url.rstrip('/')}/app/internal/scc/opportunity-evaluations/"
        f"{task_id}/artifacts/{artifact_id}",
        bearer_token=bearer_token,
        timeout=10.0,
    )
    if status != 200:
        raise E2EProcessError(f"CAYU artifact readback returned HTTP {status}")
    encoded = projection.get("content_base64")
    if not isinstance(encoded, str):
        raise E2EProcessError("CAYU artifact readback omitted content_base64")
    try:
        content = base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError) as exc:
        raise E2EProcessError("CAYU artifact readback contains invalid base64") from exc

    digest = hashlib.sha256(content).hexdigest()
    expected = {
        "runtime_execution_id": task_id,
        "artifact_id": artifact_id,
        "snapshot_id": expected_snapshot_id,
        "snapshot_digest": expected_snapshot_digest,
        "content_digest_sha256": digest,
        "size_bytes": len(content),
    }
    for field, value in expected.items():
        if projection.get(field) != value:
            raise E2EProcessError(f"CAYU artifact readback mismatch: {field}")
    if receipt.get("content_digest_sha256") != digest:
        raise E2EProcessError("CAYU receipt content digest does not match HTTP readback")
    if (
        receipt.get("task_id") != task_id
        or receipt.get("runtime_execution_id") != task_id
        or receipt.get("snapshot_id") != expected_snapshot_id
        or receipt.get("snapshot_digest_sha256") != expected_snapshot_digest
        or receipt.get("delivery_status") != "PUBLISHED"
        or projection.get("receipt") != receipt
    ):
        raise E2EProcessError("CAYU receipt identity is not bound to the exact task and Snapshot")
    return projection, content


def post_exact_request_with_recovery(
    url: str,
    payload: dict[str, Any],
    *,
    bearer_token: str,
    user_authorization_token: str | None = None,
    traceparent: str | None = None,
    timeout: float = 20.0,
) -> tuple[int, dict[str, Any]]:
    """Retry the identical POST once when the first response is lost.

    The first request may have committed remotely even when the caller sees a
    transport error. Recovery therefore reuses the exact URL, body and token;
    it must never mint a new intent, authorization or idempotency key.
    """
    try:
        return http_json(
            "POST", url, body=payload, bearer_token=bearer_token,
            user_authorization_token=user_authorization_token,
            **({} if traceparent is None else {"traceparent": traceparent}),
            timeout=timeout,
        )
    except (OSError, TimeoutError, urllib.error.URLError):
        return http_json(
            "POST", url, body=payload, bearer_token=bearer_token,
            user_authorization_token=user_authorization_token,
            **({} if traceparent is None else {"traceparent": traceparent}),
            timeout=timeout,
        )


def run_scc_governed_opportunity_http_cycle(
    scc_base_url: str,
    cayu_base_url: str,
    intent_id: str,
    dispatch_payload: dict[str, Any],
    *,
    scc_token: str,
    scc_user_token: str | None = None,
    cayu_readback_token: str,
    expected_snapshot_id: str,
    expected_snapshot_digest: str,
    traceparent: str | None = None,
    timeout: float = 120.0,
) -> dict[str, Any]:
    """Exercise the SCC-governed dispatch boundary through independent HTTP services.

    The caller supplies an already persisted authorization and dispatch intent.
    This function never creates, renews, substitutes, or mutates either record.
    SCC performs the dispatch and reconciliation; CAYU owns execution and
    artifact readback. The exact same SCC dispatch request is replayed once.
    """
    required = {
        "project_id", "plan_id", "scc_task_id", "request_id",
        "authorization_ref", "request_digest", "idea", "context",
        "snapshot_id", "snapshot_digest_sha256", "authorized_workstream_ids",
    }
    if not isinstance(dispatch_payload, dict) or set(dispatch_payload) != required:
        raise E2EProcessError(
            "SCC-governed dispatch payload must contain the exact required fields"
        )
    if (
        dispatch_payload["snapshot_id"] != expected_snapshot_id
        or dispatch_payload["snapshot_digest_sha256"] != expected_snapshot_digest
    ):
        raise E2EProcessError("dispatch payload does not match the expected Snapshot")
    if not isinstance(dispatch_payload["authorized_workstream_ids"], list):
        raise E2EProcessError("authorized_workstream_ids must be an array")
    if not all(
        isinstance(value, str) and value.strip()
        for value in dispatch_payload["authorized_workstream_ids"]
    ):
        raise E2EProcessError("authorized_workstream_ids contains an invalid value")

    if not isinstance(intent_id, str) or not intent_id.strip():
        raise E2EProcessError("intent_id must be a non-empty persisted SCC intent reference")
    if any(field in dispatch_payload for field in ("dispatch_intent_ref", "intent_id")):
        raise E2EProcessError(
            "dispatch intent ID belongs in the SCC URL and must not be duplicated in the payload"
        )

    scc_root = scc_base_url.rstrip("/")
    dispatch_url = f"{scc_root}/v1/execution-dispatch-intents/{intent_id}/dispatch"
    status, submission = post_exact_request_with_recovery(
        dispatch_url, dispatch_payload, bearer_token=scc_token,
        user_authorization_token=scc_user_token,
        traceparent=traceparent, timeout=20.0,
    )
    if status != 202 or submission.get("status") != "SUBMITTED":
        raise E2EProcessError(
            f"SCC governed dispatch returned HTTP {status}: {submission}"
        )
    task_id = submission.get("task_id")
    if not isinstance(task_id, str) or not task_id.strip():
        raise E2EProcessError("SCC dispatch did not return a CAYU task identity")
    if submission.get("dispatch_intent_ref") != intent_id:
        raise E2EProcessError("SCC dispatch response changed the dispatch intent identity")

    replay_status, replay = http_json(
        "POST", dispatch_url, body=dispatch_payload,
        bearer_token=scc_token, user_authorization_token=scc_user_token,
        **({} if traceparent is None else {"traceparent": traceparent}),
        timeout=20.0,
    )
    if replay_status != 202 or replay.get("status") != "SUBMITTED":
        raise E2EProcessError(
            f"SCC exact dispatch replay returned HTTP {replay_status}: {replay}"
        )
    if (
        replay.get("task_id") != task_id
        or replay.get("dispatch_intent_ref") != intent_id
    ):
        raise E2EProcessError("SCC exact replay changed task or intent identity")

    intent_url = f"{scc_root}/v1/execution-dispatch-intents/{intent_id}"
    authorization_id = dispatch_payload["authorization_ref"]
    authorization_url = f"{scc_root}/v1/execution-authorizations/{authorization_id}"
    intent_before, authorization = None, None
    for url, label in ((intent_url, "intent"), (authorization_url, "authorization")):
        read_status, projection = http_json(
            "GET", url, bearer_token=scc_token, user_authorization_token=scc_user_token, timeout=10.0
        )
        if read_status != 200:
            raise E2EProcessError(f"SCC {label} readback returned HTTP {read_status}")
        if label == "intent":
            intent_before = projection
        else:
            authorization = projection

    if not isinstance(intent_before, dict) or not isinstance(authorization, dict):
        raise E2EProcessError("SCC did not return persisted intent and authorization projections")
    if (
        intent_before.get("intent_id") != intent_id
        or intent_before.get("authorization_id") != authorization_id
        or intent_before.get("project_id") != dispatch_payload["project_id"]
        or intent_before.get("plan_id") != dispatch_payload["plan_id"]
        or intent_before.get("task_id") != dispatch_payload["scc_task_id"]
        or intent_before.get("request_digest") != dispatch_payload["request_digest"]
        or intent_before.get("snapshot_id") != expected_snapshot_id
        or intent_before.get("approved_snapshot_digest") != expected_snapshot_digest
        or intent_before.get("authorized_workstream_ids")
        != dispatch_payload["authorized_workstream_ids"]
        or intent_before.get("runtime_execution_id") != task_id
    ):
        raise E2EProcessError(
            "persisted SCC intent does not match the complete dispatch, Snapshot and runtime identity"
        )
    if (
        authorization.get("authorization_id") != authorization_id
        or authorization.get("project_id") != dispatch_payload["project_id"]
        or authorization.get("plan_id") != dispatch_payload["plan_id"]
        or authorization.get("task_id") != dispatch_payload["scc_task_id"]
        or authorization.get("request_digest") != dispatch_payload["request_digest"]
        or authorization.get("decision") != "ALLOW"
        or authorization.get("revoked_at") is not None
        or authorization.get("snapshot_id") != expected_snapshot_id
        or authorization.get("snapshot_digest_sha256") != expected_snapshot_digest
        or authorization.get("authorized_workstream_ids")
        != dispatch_payload["authorized_workstream_ids"]
    ):
        raise E2EProcessError(
            "persisted SCC authorization does not match the complete dispatch scope"
        )

    terminal = wait_for_cayu_terminal_task(
        cayu_base_url, task_id, bearer_token=cayu_readback_token, timeout=timeout,
    )
    artifact_projection, artifact_bytes = read_verified_cayu_artifact(
        cayu_base_url,
        terminal,
        bearer_token=cayu_readback_token,
        expected_snapshot_id=expected_snapshot_id,
        expected_snapshot_digest=expected_snapshot_digest,
    )
    if terminal.get("input", {}).get("dispatch_intent_ref") != intent_id:
        raise E2EProcessError("CAYU terminal task is not bound to the original SCC intent")

    # A process restart after a completed reconciliation is a read/replay
    # recovery path, not a second reconciliation claim. Terminal SUCCEEDED
    # means SCC already persisted the verified evidence digest and closed the
    # fenced claim. Re-claiming it must remain forbidden.
    if intent_before.get("state") == "SUCCEEDED":
        reconciliation = {
            "status": "ALREADY_RECONCILED",
            "intent_id": intent_id,
            "runtime_execution_id": task_id,
        }
        reconcile_status = 200
    else:
        reconcile_url = f"{scc_root}/v1/execution-dispatch-intents/{intent_id}/reconcile"
        import time
        deadline = time.time() + timeout
        reconcile_status, reconciliation = None, None
        while time.time() < deadline:
            reconcile_status, reconciliation = http_json(
                "POST", reconcile_url, body={},
                bearer_token=scc_token, user_authorization_token=scc_user_token, timeout=30.0,
            )
            if reconcile_status == 200:
                break
            # SCC returns 409 while the submission lease is still active; the
            # production reconciler retries on an interval until it expires.
            if reconcile_status == 409 and "lease is still active" in str(reconciliation):
                time.sleep(5.0)
                continue
            raise E2EProcessError(
                f"SCC reconciliation returned HTTP {reconcile_status}: {reconciliation}"
            )
        if reconcile_status != 200:
            raise E2EProcessError(
                f"SCC reconciliation did not complete within {timeout}s: {reconciliation}"
            )

    final_status, final_intent = http_json(
        "GET", intent_url, bearer_token=scc_token, user_authorization_token=scc_user_token, timeout=10.0
    )
    if final_status != 200:
        raise E2EProcessError(f"SCC final intent readback returned HTTP {final_status}")
    if (
        final_intent.get("intent_id") != intent_id
        or final_intent.get("authorization_id") != authorization_id
        or final_intent.get("project_id") != dispatch_payload["project_id"]
        or final_intent.get("plan_id") != dispatch_payload["plan_id"]
        or final_intent.get("task_id") != dispatch_payload["scc_task_id"]
        or final_intent.get("request_digest") != dispatch_payload["request_digest"]
        or final_intent.get("snapshot_id") != expected_snapshot_id
        or final_intent.get("approved_snapshot_digest") != expected_snapshot_digest
        or final_intent.get("authorized_workstream_ids")
        != dispatch_payload["authorized_workstream_ids"]
        or final_intent.get("runtime_execution_id") != task_id
        or final_intent.get("state") != "SUCCEEDED"
    ):
        raise E2EProcessError("SCC final intent readback is not a reconciled exact execution")

    return {
        "dispatch": submission,
        "replay": replay,
        "authorization": authorization,
        "intent_before_reconciliation": intent_before,
        "cayu_task": terminal,
        "artifact_projection": artifact_projection,
        "artifact_bytes": artifact_bytes,
        "reconciliation": reconciliation,
        "intent_after_reconciliation": final_intent,
    }
