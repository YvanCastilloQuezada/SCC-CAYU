"""Local Unix-domain socket IPC gateway for SCC -> CAYU task admission.

One process owns one CayuApp instance. Every connection and request reuses that
instance; the separate CAYU worker process opens the same durable stores. Linux
SO_PEERCRED admits a configured Unix UID, not a specific process. Any process
running under that UID can connect; the SCC side must verify its authorization
receipt before sending a request.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import errno
import json
import os
import socket
import stat
import struct
from datetime import datetime
from pathlib import Path
from typing import Any

from app import build_app
from agents.opportunity_gpu_registration import preflight_opportunity_gpu_targets
from cayu.resource_access import ResourceAccessDenied
from operations.opportunity_tasks import (
    OPPORTUNITY_TASK_TYPE,
    OpportunityTaskConflict,
    enqueue_scc_authorized_opportunity_evaluation,
)

PROTOCOL = "scc-cayu-ipc"
PROTOCOL_VERSION = 1
DEFAULT_MAX_MESSAGE_BYTES = 1_048_576
MIN_MAX_MESSAGE_BYTES = 1_048_576
MAX_MAX_MESSAGE_BYTES = 16_777_216
REQUEST_TIMEOUT_SECONDS = 15.0
MAX_CONCURRENT_REQUESTS = 16
MAX_OPPORTUNITY_ARTIFACT_BYTES = 512 * 1024
_ERROR_CODES = {
    "INVALID_REQUEST",
    "INVALID_PROTOCOL",
    "UNSUPPORTED_VERSION",
    "INVALID_PAYLOAD",
    "OPERATION_NOT_ALLOWED",
    "TASK_NOT_FOUND",
    "TASK_IDENTITY_CONFLICT",
    "RESULT_TOO_LARGE",
    "ARTIFACT_NOT_READY",
    "ARTIFACT_NOT_FOUND",
    "ARTIFACT_TOO_LARGE",
    "ARTIFACT_INTEGRITY_FAILURE",
    "GPU_PREFLIGHT_FAILED",
    "INTERNAL_ERROR",
}


def _success(result: dict[str, Any]) -> dict[str, Any]:
    return {
        "protocol": PROTOCOL,
        "version": PROTOCOL_VERSION,
        "ok": True,
        "result": result,
    }


def _failure(error_code: str) -> dict[str, Any]:
    if error_code not in _ERROR_CODES:
        error_code = "INTERNAL_ERROR"
    return {
        "protocol": PROTOCOL,
        "version": PROTOCOL_VERSION,
        "ok": False,
        "error_code": error_code,
    }


def _required_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def _normalized_text(value: Any) -> Any:
    return value.strip() if isinstance(value, str) else value


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _peer_credentials(connection: Any) -> tuple[int, int, int]:
    if not hasattr(socket, "SO_PEERCRED"):
        raise RuntimeError("Linux SO_PEERCRED is required for SCC IPC authentication")
    if connection is None or not hasattr(connection, "getsockopt"):
        raise RuntimeError("Unix socket peer credentials are unavailable")
    raw = connection.getsockopt(
        socket.SOL_SOCKET,
        socket.SO_PEERCRED,
        struct.calcsize("3i"),
    )
    return struct.unpack("3i", raw)


async def dispatch_request(
    app: Any,
    request: Any,
    *,
    peer_uid: int,
    allowed_uid: int,
) -> dict[str, Any]:
    """Validate and dispatch one protocol-v1 request using CAYU native access."""
    if peer_uid != allowed_uid:
        return _failure("OPERATION_NOT_ALLOWED")
    if not isinstance(request, dict):
        return _failure("INVALID_REQUEST")
    if request.get("protocol") != PROTOCOL:
        return _failure("INVALID_PROTOCOL")
    if request.get("version") != PROTOCOL_VERSION:
        return _failure("UNSUPPORTED_VERSION")

    operation = request.get("operation")
    payload = request.get("payload", {})
    if not isinstance(payload, dict):
        return _failure("INVALID_PAYLOAD")

    if operation == "health":
        if payload:
            return _failure("INVALID_PAYLOAD")
        try:
            gpu_models = preflight_opportunity_gpu_targets()
        except RuntimeError:
            return _failure("GPU_PREFLIGHT_FAILED")
        return _success({
            "status": "ok",
            "task_type": OPPORTUNITY_TASK_TYPE,
            "operations": ["health", "submit_task", "inspect_task", "read_artifact"],
            "gpu_models": gpu_models,
        })

    if operation == "submit_task":
        try:
            project_id = _required_string(payload.get("project_id"), "project_id")
            access = await app.access(f"scc-service:{project_id}")
            task = await enqueue_scc_authorized_opportunity_evaluation(access, payload)
            return _success(
                {
                    "runtime_execution_id": task.id,
                    "task_id": task.id,
                    "operation_id": payload["operation_id"],
                    "project_id": project_id,
                    "status": task.status.value,
                }
            )
        except OpportunityTaskConflict:
            return _failure("TASK_IDENTITY_CONFLICT")
        except ResourceAccessDenied:
            return _failure("OPERATION_NOT_ALLOWED")
        except (TypeError, ValueError, KeyError):
            return _failure("INVALID_PAYLOAD")
        except Exception:
            return _failure("INTERNAL_ERROR")

    if operation == "inspect_task":
        expected_fields = {
            "runtime_execution_id",
            "project_id",
            "operation_id",
            "task_id",
            "actor_id",
        }
        if set(payload) != expected_fields:
            return _failure("INVALID_PAYLOAD")
        try:
            runtime_execution_id = _required_string(
                payload.get("runtime_execution_id"), "runtime_execution_id"
            )
            project_id = _required_string(payload.get("project_id"), "project_id")
            operation_id = _required_string(payload.get("operation_id"), "operation_id")
            scc_task_id = _required_string(payload.get("task_id"), "task_id")
            actor_id = _required_string(payload.get("actor_id"), "actor_id")
            access = await app.access(f"scc-service:{project_id}")
            task = await access.tasks.load(runtime_execution_id)
            if task is None or task.type != OPPORTUNITY_TASK_TYPE:
                return _failure("TASK_NOT_FOUND")
            envelope = task.input
            scc = envelope.get("scc") if isinstance(envelope, dict) else None
            if not isinstance(scc, dict):
                return _failure("TASK_NOT_FOUND")
            if (
                scc.get("project_id") != project_id
                or scc.get("operation_id") != operation_id
                or scc.get("task_id") != scc_task_id
                or scc.get("actor_id") != actor_id
                or task.id != runtime_execution_id
            ):
                return _failure("TASK_NOT_FOUND")
            return _success(
                {
                    "id": task.id,
                    "runtime_execution_id": task.id,
                    "task_type": task.type,
                    "project_id": project_id,
                    "operation_id": operation_id,
                    "task_id": scc_task_id,
                    "actor_id": actor_id,
                    "scc": dict(scc),
                    "status": task.status.value,
                    "result": task.result,
                    "error": task.error,
                    "worker_id": task.worker_id,
                    "claim_generation": task.claim_generation,
                    "restart_count": task.restart_count,
                    "max_restarts": task.max_restarts,
                    "lease_expires_at": _iso(task.lease_expires_at),
                    "created_at": _iso(task.created_at),
                    "updated_at": _iso(task.updated_at),
                    "started_at": _iso(task.started_at),
                    "completed_at": _iso(task.completed_at),
                }
            )
        except ResourceAccessDenied:
            return _failure("TASK_NOT_FOUND")
        except (TypeError, ValueError, KeyError):
            return _failure("INVALID_PAYLOAD")
        except Exception:
            return _failure("INTERNAL_ERROR")

    if operation == "read_artifact":
        expected_fields = {
            "runtime_execution_id",
            "project_id",
            "operation_id",
            "task_id",
            "actor_id",
            "artifact_id",
        }
        if set(payload) != expected_fields:
            return _failure("INVALID_PAYLOAD")
        try:
            runtime_execution_id = _required_string(
                payload.get("runtime_execution_id"), "runtime_execution_id"
            )
            project_id = _required_string(payload.get("project_id"), "project_id")
            operation_id = _required_string(payload.get("operation_id"), "operation_id")
            scc_task_id = _required_string(payload.get("task_id"), "task_id")
            actor_id = _required_string(payload.get("actor_id"), "actor_id")
            artifact_id = _required_string(payload.get("artifact_id"), "artifact_id")
            access = await app.access(f"scc-service:{project_id}")
            task = await access.tasks.load(runtime_execution_id)
            if task is None or task.type != OPPORTUNITY_TASK_TYPE:
                return _failure("TASK_NOT_FOUND")
            envelope = task.input
            scc = envelope.get("scc") if isinstance(envelope, dict) else None
            request_data = envelope.get("request") if isinstance(envelope, dict) else None
            if not isinstance(scc, dict) or not isinstance(request_data, dict):
                return _failure("TASK_NOT_FOUND")
            if (
                scc.get("project_id") != project_id
                or scc.get("operation_id") != operation_id
                or scc.get("task_id") != scc_task_id
                or scc.get("actor_id") != actor_id
                or task.id != runtime_execution_id
            ):
                return _failure("TASK_NOT_FOUND")
            if getattr(task.status, "value", None) != "completed":
                return _failure("ARTIFACT_NOT_READY")
            result = task.result if isinstance(task.result, dict) else {}
            receipt = result.get("receipt")
            if not isinstance(receipt, dict):
                return _failure("ARTIFACT_NOT_READY")
            if (
                result.get("status") != "READY_FOR_SCC_REVIEW"
                or result.get("project_id") != project_id
                or result.get("operation_id") != operation_id
                or result.get("task_id") != scc_task_id
                or result.get("actor_id") != actor_id
                or result.get("payload_digest") != scc.get("payload_digest")
                or receipt.get("receipt_contract") != "scc.opportunity.dossier.receipt.v1"
                or receipt.get("project_id") != project_id
                or receipt.get("scc_task_id") != scc_task_id
                or receipt.get("request_id") != _normalized_text(request_data.get("request_id"))
                or receipt.get("authorization_ref") != _normalized_text(request_data.get("authorization_ref"))
                or receipt.get("task_id") != runtime_execution_id
                or receipt.get("artifact_id") != artifact_id
                or receipt.get("readback_verified") is not True
                or receipt.get("verification_status") != "VERIFIED"
                or receipt.get("delivery_status") != "PUBLISHED"
                or receipt.get("human_decision_required") is not True
                or receipt.get("funding_authorized") is not False
                or receipt.get("external_side_effects_allowed") is not False
            ):
                return _failure("ARTIFACT_NOT_READY")

            environment = app.get_environment("local")
            artifact_store = getattr(
                getattr(environment, "environment", environment),
                "artifact_store",
                None,
            )
            if artifact_store is None or artifact_store.id != receipt.get("artifact_store_id"):
                return _failure("ARTIFACT_NOT_READY")
            readback = await artifact_store.read_bytes(
                artifact_id,
                max_bytes=MAX_OPPORTUNITY_ARTIFACT_BYTES + 1,
            )
            content = readback.content
            if readback.truncated or len(content) > MAX_OPPORTUNITY_ARTIFACT_BYTES:
                return _failure("ARTIFACT_TOO_LARGE")
            actual_content_digest = hashlib.sha256(content).hexdigest()
            metadata = readback.metadata.metadata
            if (
                readback.metadata.id != artifact_id
                or metadata.get("contract") != "scc.opportunity.evaluation.v1"
                or metadata.get("project_id") != project_id
                or metadata.get("plan_id") != _normalized_text(request_data.get("plan_id"))
                or metadata.get("scc_task_id") != scc_task_id
                or metadata.get("request_id") != _normalized_text(request_data.get("request_id"))
                or metadata.get("dossier_digest_sha256") != receipt.get("dossier_digest_sha256")
                or metadata.get("content_digest_sha256") != receipt.get("content_digest_sha256")
                or metadata.get("verification_status") != "VERIFIED"
                or metadata.get("human_decision_required") is not True
                or actual_content_digest != receipt.get("content_digest_sha256")
                or readback.metadata.content_type != "application/json"
            ):
                return _failure("ARTIFACT_INTEGRITY_FAILURE")
            return _success(
                {
                    "runtime_execution_id": runtime_execution_id,
                    "project_id": project_id,
                    "operation_id": operation_id,
                    "task_id": scc_task_id,
                    "actor_id": actor_id,
                    "action": scc["action"],
                    "payload_digest": scc["payload_digest"],
                    "artifact_id": artifact_id,
                    "artifact_store_id": artifact_store.id,
                    "filename": readback.metadata.filename,
                    "content_type": readback.metadata.content_type,
                    "size_bytes": len(content),
                    "content_digest_sha256": actual_content_digest,
                    "dossier_digest_sha256": receipt["dossier_digest_sha256"],
                    "receipt": receipt,
                    "content_base64": base64.b64encode(content).decode("ascii"),
                }
            )
        except ResourceAccessDenied:
            return _failure("TASK_NOT_FOUND")
        except FileNotFoundError:
            return _failure("ARTIFACT_NOT_FOUND")
        except (TypeError, ValueError, KeyError):
            return _failure("INVALID_PAYLOAD")
        except Exception:
            return _failure("INTERNAL_ERROR")

    return _failure("OPERATION_NOT_ALLOWED")


def _encode_response(response: dict[str, Any], max_message_bytes: int) -> bytes:
    try:
        encoded = json.dumps(
            response,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8") + b"\n"
    except (TypeError, ValueError):
        encoded = json.dumps(_failure("INTERNAL_ERROR")).encode("utf-8") + b"\n"
    if len(encoded) > max_message_bytes:
        encoded = json.dumps(_failure("RESULT_TOO_LARGE")).encode("utf-8") + b"\n"
    return encoded


async def _handle_connection(
    app: Any,
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    *,
    allowed_uid: int,
    max_message_bytes: int,
    semaphore: asyncio.Semaphore,
) -> None:
    connection = writer.get_extra_info("socket")
    try:
        _pid, peer_uid, _gid = _peer_credentials(connection)
        if peer_uid != allowed_uid:
            writer.write(_encode_response(_failure("OPERATION_NOT_ALLOWED"), max_message_bytes))
            await asyncio.wait_for(writer.drain(), REQUEST_TIMEOUT_SECONDS)
            return

        while True:
            try:
                raw = await asyncio.wait_for(
                    reader.readline(),
                    timeout=REQUEST_TIMEOUT_SECONDS,
                )
            except (asyncio.TimeoutError, ValueError):
                writer.write(_encode_response(_failure("INVALID_REQUEST"), max_message_bytes))
                await asyncio.wait_for(writer.drain(), REQUEST_TIMEOUT_SECONDS)
                break
            if not raw:
                break
            if len(raw) > max_message_bytes or not raw.endswith(b"\n"):
                writer.write(_encode_response(_failure("INVALID_REQUEST"), max_message_bytes))
                await asyncio.wait_for(writer.drain(), REQUEST_TIMEOUT_SECONDS)
                break
            try:
                request = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                response = _failure("INVALID_REQUEST")
            else:
                async with semaphore:
                    response = await dispatch_request(
                        app,
                        request,
                        peer_uid=peer_uid,
                        allowed_uid=allowed_uid,
                    )
            writer.write(_encode_response(response, max_message_bytes))
            await asyncio.wait_for(writer.drain(), REQUEST_TIMEOUT_SECONDS)
    except (ConnectionError, asyncio.TimeoutError):
        pass
    except Exception:
        try:
            writer.write(_encode_response(_failure("INTERNAL_ERROR"), max_message_bytes))
            await asyncio.wait_for(writer.drain(), REQUEST_TIMEOUT_SECONDS)
        except Exception:
            pass
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass


def _remove_stale_socket(path: Path) -> None:
    if not os.path.lexists(path):
        return
    info = path.lstat()
    if not stat.S_ISSOCK(info.st_mode):
        raise FileExistsError(f"IPC path exists and is not a socket: {path}")
    probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    probe.settimeout(0.5)
    try:
        probe.connect(str(path))
    except OSError as exc:
        if exc.errno in (errno.ECONNREFUSED, errno.ENOENT):
            path.unlink()
            return
        raise RuntimeError(f"cannot verify existing IPC socket at {path}") from exc
    else:
        raise RuntimeError(f"CAYU IPC socket is already active: {path}")
    finally:
        probe.close()


async def start_ipc_server(
    app: Any,
    socket_path: str | Path,
    *,
    allowed_uid: int | None = None,
    max_message_bytes: int = DEFAULT_MAX_MESSAGE_BYTES,
) -> tuple[asyncio.AbstractServer, int]:
    """Start the socket server around an already-built, persistent CayuApp."""
    path = Path(socket_path)
    if not path.is_absolute():
        raise ValueError("CAYU_IPC_SOCKET must be an absolute path")
    if not MIN_MAX_MESSAGE_BYTES <= max_message_bytes <= MAX_MAX_MESSAGE_BYTES:
        raise ValueError("CAYU_IPC_MAX_MESSAGE_BYTES must be between 1 and 16 MiB")
    selected_uid = os.getuid() if allowed_uid is None else allowed_uid
    if selected_uid != os.getuid():
        raise PermissionError("IPC server must run as the configured SCC socket owner")

    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    parent_stat = path.parent.stat()
    if parent_stat.st_uid != os.getuid() or parent_stat.st_mode & 0o022:
        raise PermissionError("IPC socket directory must be owned by the server user and not group/world writable")
    _remove_stale_socket(path)

    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

    async def connected(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        await _handle_connection(
            app,
            reader,
            writer,
            allowed_uid=selected_uid,
            max_message_bytes=max_message_bytes,
            semaphore=semaphore,
        )

    server = await asyncio.start_unix_server(
        connected,
        path=str(path),
        limit=max_message_bytes + 1,
    )
    os.chmod(path, 0o600)
    socket_stat = path.stat()
    if socket_stat.st_uid != selected_uid or stat.S_IMODE(socket_stat.st_mode) != 0o600:
        server.close()
        await server.wait_closed()
        raise PermissionError("IPC socket owner or mode is not the required 0600 SCC boundary")
    return server, socket_stat.st_ino


def _cleanup_socket(path: Path, inode: int) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISSOCK(info.st_mode) and info.st_uid == os.getuid() and info.st_ino == inode:
        path.unlink()


async def _serve() -> None:
    socket_value = os.environ.get("CAYU_IPC_SOCKET", "").strip()
    if not socket_value:
        raise RuntimeError("CAYU_IPC_SOCKET must be configured")
    max_value = os.environ.get("CAYU_IPC_MAX_MESSAGE_BYTES", str(DEFAULT_MAX_MESSAGE_BYTES))
    try:
        max_message_bytes = int(max_value)
        allowed_uid = int(os.environ.get("CAYU_IPC_ALLOWED_UID", str(os.getuid())))
    except ValueError as exc:
        raise RuntimeError("CAYU IPC numeric settings must be integers") from exc

    app = build_app()
    path = Path(socket_value)
    server, inode = await start_ipc_server(
        app,
        path,
        allowed_uid=allowed_uid,
        max_message_bytes=max_message_bytes,
    )
    print(f"CAYU IPC listening on {path} for uid={allowed_uid}")
    try:
        async with server:
            await server.serve_forever()
    finally:
        server.close()
        await server.wait_closed()
        _cleanup_socket(path, inode)
        closer = getattr(app, "aclose", None)
        if callable(closer):
            await closer()


def main() -> None:
    asyncio.run(_serve())


if __name__ == "__main__":
    main()
