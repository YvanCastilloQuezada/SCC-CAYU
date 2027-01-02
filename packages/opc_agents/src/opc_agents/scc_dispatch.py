"""Bearer-authenticated async client for SCC's fenced dispatch lifecycle API."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from collections.abc import Mapping
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from opentelemetry import propagate


class SCCDispatchAPIError(RuntimeError):
    """SCC dispatch lifecycle API rejected or could not complete a request."""


class SCCDispatchClient:
    def __init__(
        self,
        *,
        base_url: str,
        bearer_token: str,
        timeout_seconds: float = 5.0,
        allow_insecure_internal_http: bool = False,
        workload_key_id: str = "",
        workload_secret: str = "",
        workload_issuer: str = "",
        workload_principal_id: str = "",
        workload_motor_id: str = "",
        workload_audience: str = "scc-workload-api",
    ) -> None:
        if not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("SCC base_url is required")
        if not isinstance(bearer_token, str) or not bearer_token.strip():
            raise ValueError("SCC bearer_token is required")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        parsed = urlsplit(base_url.rstrip("/"))
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("SCC base_url must be an absolute HTTP(S) URL")
        loopback = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        if parsed.scheme == "http" and not (
            loopback or allow_insecure_internal_http
        ):
            raise ValueError("Plain HTTP to remote SCC requires explicit internal opt-in")
        self.base_url = base_url.rstrip("/")
        self.bearer_token = bearer_token
        self.timeout_seconds = float(timeout_seconds)
        self.workload_key_id = workload_key_id.strip()
        self.workload_secret = workload_secret
        self.workload_issuer = workload_issuer.strip()
        self.workload_principal_id = workload_principal_id.strip()
        self.workload_motor_id = workload_motor_id.strip()
        self.workload_audience = workload_audience.strip() or "scc-workload-api"
        credentials = (
            self.workload_key_id, self.workload_secret, self.workload_issuer,
            self.workload_principal_id, self.workload_motor_id,
        )
        if any(credentials) and not all(credentials):
            raise ValueError("all SCC workload credential settings must be provided together")
        if self.workload_secret and len(self.workload_secret.encode("utf-8")) < 32:
            raise ValueError("SCC workload HMAC secret must contain at least 32 bytes")

    @classmethod
    def from_environment(cls) -> SCCDispatchClient:
        return cls(
            base_url=os.environ.get("SCC_API_BASE_URL", ""),
            bearer_token=os.environ.get("SCC_API_BEARER_TOKEN", ""),
            timeout_seconds=float(os.environ.get("SCC_API_TIMEOUT_SECONDS", "5")),
            allow_insecure_internal_http=(
                os.environ.get("SCC_API_ALLOW_INTERNAL_HTTP", "").strip().lower()
                == "true"
            ),
            workload_key_id=os.environ.get("SCC_WORKLOAD_KEY_ID", ""),
            workload_secret=os.environ.get("SCC_WORKLOAD_HMAC_SECRET", ""),
            workload_issuer=os.environ.get("SCC_WORKLOAD_ISSUER", ""),
            workload_principal_id=os.environ.get("SCC_WORKLOAD_PRINCIPAL_ID", ""),
            workload_motor_id=os.environ.get("SCC_WORKLOAD_MOTOR_ID", ""),
            workload_audience=os.environ.get("SCC_WORKLOAD_TOKEN_AUDIENCE", "scc-workload-api"),
        )

    def _workload_token(self) -> str:
        if not self.workload_secret:
            raise SCCDispatchAPIError("SCC workload identity is not configured")

        def encode(raw: bytes) -> str:
            return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

        header = {"alg": "HS256", "typ": "SCC-WORKLOAD", "kid": self.workload_key_id}
        issued = int(time.time())
        claims = {
            "iss": self.workload_issuer, "sub": self.workload_principal_id,
            "motor_id": self.workload_motor_id, "aud": self.workload_audience,
            "iat": issued, "exp": issued + 60, "jti": secrets.token_urlsafe(24),
        }
        signing = encode(json.dumps(
            header, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")) + "." + encode(json.dumps(
            claims, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8"))
        signature = hmac.new(
            self.workload_secret.encode("utf-8"), signing.encode("ascii"), hashlib.sha256
        ).digest()
        return signing + "." + encode(signature)

    def _request(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        data = None if body is None else json.dumps(
            body, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {self.bearer_token}",
        }
        if (
            path.endswith((
                "/claim", "/claim-submission-recovery", "/submission-started",
                "/runtime-submission", "/v1/design/artifacts",
            ))
            or path.startswith("/v1/design/artifacts/")
            or path == "/v1/specification/context"
            or path == "/v1/specification/verification-receipts"
            or path.startswith("/v1/specification/verification-receipts/")
        ):
            headers["X-SCC-Workload-Token"] = self._workload_token()
        if data is not None:
            headers["Content-Type"] = "application/json"
        # Preserve the active W3C trace context across the SCC HTTP boundary.
        # Propagation is metadata only; SCC workload identity remains the
        # authorization mechanism and is never derived from trace attributes.
        propagate.inject(headers)
        request = Request(
            f"{self.base_url}{path}", data=data, headers=headers, method=method
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                status = getattr(response, "status", 200)
                raw = response.read()
        except HTTPError as exc:
            message = f"SCC dispatch API returned HTTP {exc.code}"
            if os.environ.get("SCC_DISPATCH_DEBUG_ERRORS", "").strip().lower() == "true":
                try:
                    error_body = json.loads(exc.read().decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError, OSError):
                    error_body = None
                if isinstance(error_body, dict):
                    detail = error_body.get("detail") or error_body.get("error")
                    if isinstance(detail, str) and detail.strip():
                        message = f"{message}: {detail[:512]}"
            raise SCCDispatchAPIError(message) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise SCCDispatchAPIError(
                "SCC dispatch API is unavailable; submission state must be reconciled"
            ) from exc
        if status < 200 or status >= 300:
            raise SCCDispatchAPIError(f"SCC dispatch API returned HTTP {status}")
        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise SCCDispatchAPIError("SCC dispatch API returned invalid JSON") from exc
        if not isinstance(result, dict):
            raise SCCDispatchAPIError("SCC dispatch API response must be an object")
        return result

    async def _async_request(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        return await asyncio.to_thread(self._request, method, path, body)

    async def get_intent(self, intent_id: str) -> dict[str, Any]:
        return await self._async_request(
            "GET", f"/v1/execution-dispatch-intents/{quote(intent_id, safe='')}"
        )

    async def claim_intent(
        self, intent_id: str, *, worker_id: str, lease_seconds: int
    ) -> dict[str, Any]:
        return await self._async_request(
            "POST", f"/v1/execution-dispatch-intents/{quote(intent_id, safe='')}/claim",
            {"lease_seconds": lease_seconds},
        )

    async def claim_submission_recovery(
        self, intent_id: str, *, worker_id: str, lease_seconds: int
    ) -> dict[str, Any]:
        return await self._async_request(
            "POST",
            f"/v1/execution-dispatch-intents/{quote(intent_id, safe='')}/claim-submission-recovery",
            {"lease_seconds": lease_seconds},
        )

    async def mark_submission_started(
        self, intent_id: str, *, worker_id: str, fencing_token: int
    ) -> dict[str, Any]:
        return await self._async_request(
            "POST",
            f"/v1/execution-dispatch-intents/{quote(intent_id, safe='')}/submission-started",
            {"fencing_token": fencing_token},
        )

    async def record_runtime_submission(
        self,
        intent_id: str,
        *,
        worker_id: str,
        fencing_token: int,
        runtime_name: str,
        runtime_execution_id: str,
        status: str,
    ) -> dict[str, Any]:
        return await self._async_request(
            "POST",
            f"/v1/execution-dispatch-intents/{quote(intent_id, safe='')}/runtime-submission",
            {
                "fencing_token": fencing_token,
                "runtime_name": runtime_name,
                "runtime_execution_id": runtime_execution_id,
                "status": status,
            },
        )


    async def record_specification_verification_receipt(
        self, receipt: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not isinstance(receipt, Mapping) or receipt.get("contract") != "scc.specification.verification-execution-receipt.v1":
            raise SCCDispatchAPIError("specification verification receipt contract is invalid")
        return await self._async_request(
            "POST",
            "/v1/specification/verification-receipts",
            {"receipt": dict(receipt)},
        )

    async def get_specification_verification_receipt(
        self, receipt_id: str
    ) -> dict[str, Any]:
        if not isinstance(receipt_id, str) or not receipt_id.strip():
            raise SCCDispatchAPIError("receipt_id must be non-empty")
        identifier = receipt_id.strip()
        return await self._async_request(
            "GET",
            f"/v1/specification/verification-receipts/{quote(identifier, safe='')}",
        )

    async def get_specification_context(
        self,
        *,
        project_id: str,
        request_id: str,
        objective_id: str,
        plan_id: str,
        task_id: str,
        target_phase_id: str,
        copilot_session_id: str | None = None,
        memory_query: str | None = None,
        memory_limit: int = 20,
    ) -> dict[str, Any]:
        """Resolve one exact, workload-authorized specification context from SCC."""
        required = {
            "project_id": project_id,
            "request_id": request_id,
            "objective_id": objective_id,
            "plan_id": plan_id,
            "task_id": task_id,
            "target_phase_id": target_phase_id,
        }
        if any(not isinstance(value, str) or not value.strip() or len(value) > 128
               for value in required.values()):
            raise SCCDispatchAPIError("SCC specification context identity fields are invalid")
        if copilot_session_id is not None and (
            not isinstance(copilot_session_id, str) or not copilot_session_id.strip()
            or len(copilot_session_id) > 128
        ):
            raise SCCDispatchAPIError("SCC specification context Copilot session ID is invalid")
        if memory_query is not None and (
            not isinstance(memory_query, str) or len(memory_query) > 500
        ):
            raise SCCDispatchAPIError("SCC specification context memory query is invalid")
        if isinstance(memory_limit, bool) or not isinstance(memory_limit, int) or not 1 <= memory_limit <= 100:
            raise SCCDispatchAPIError("SCC specification context memory limit must be between 1 and 100")
        body = dict(required)
        if copilot_session_id is not None:
            body["copilot_session_id"] = copilot_session_id
        if memory_query is not None:
            body["memory_query"] = memory_query
        body["memory_limit"] = memory_limit
        return await self._async_request("POST", "/v1/specification/context", body)

    async def get_design_artifact(self, artifact_id: str) -> dict[str, Any]:
        """Read back one SCC-persisted design artifact using workload identity."""
        if not isinstance(artifact_id, str) or not artifact_id.strip():
            raise SCCDispatchAPIError("SCC design artifact ID is required")
        return await self._async_request(
            "GET", f"/v1/design/artifacts/{quote(artifact_id.strip(), safe='')}"
        )

    async def record_design_artifact(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Submit one specialist artifact through SCC's existing authenticated Design API."""
        if not isinstance(payload, dict):
            raise SCCDispatchAPIError("SCC design artifact payload must be an object")
        required = {"project_id", "artifact_type", "content", "evidence_refs"}
        if set(payload) != required:
            raise SCCDispatchAPIError("SCC design artifact payload fields do not match the API contract")
        if payload.get("artifact_type") not in {
            "PRODUCT_BRIEF",
            "REQUIREMENTS_SPECIFICATION",
            "UX_UI_DESIGN",
            "ARCHITECTURE_DESIGN",
            "ADR_REGISTER",
            "THREAT_MODEL",
            "INTEGRATION_CONTRACTS",
            "TEST_STRATEGY",
            "OPERATIONAL_DESIGN",
            "DESIGN_REVIEW_RECORD",
            "IMPLEMENTATION_BASELINE",
        }:
            raise SCCDispatchAPIError("Artifact type is outside the SCC eleven-type Design Package allowlist")
        content = payload.get("content")
        if not isinstance(content, dict):
            raise SCCDispatchAPIError("SCC design artifact content must be an object")
        source_digest = content.get("source_bundle_digest_sha256")
        if not isinstance(source_digest, str) or len(source_digest) != 64 or any(
            char not in "0123456789abcdef" for char in source_digest
        ):
            raise SCCDispatchAPIError("SCC design artifact requires a lowercase source bundle SHA-256")
        return await self._async_request("POST", "/v1/design/artifacts", payload)
