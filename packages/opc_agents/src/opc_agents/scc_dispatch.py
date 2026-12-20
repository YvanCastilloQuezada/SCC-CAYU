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
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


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
        values = (self.workload_key_id, self.workload_secret, self.workload_issuer,
                  self.workload_principal_id, self.workload_motor_id)
        if any(values) and not all(values):
            raise ValueError("all SCC workload credential settings must be provided together")
        if self.workload_secret and len(self.workload_secret.encode("utf-8")) < 32:
            raise ValueError("SCC workload HMAC secret must contain at least 32 bytes")

    @classmethod
    def from_environment(cls) -> "SCCDispatchClient":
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
        claims = {"iss": self.workload_issuer, "sub": self.workload_principal_id,
                  "motor_id": self.workload_motor_id, "aud": self.workload_audience,
                  "iat": issued, "exp": issued + 60, "jti": secrets.token_urlsafe(24)}
        signing = encode(json.dumps(header, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()) + "." + encode(
            json.dumps(claims, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        )
        signature = hmac.new(self.workload_secret.encode("utf-8"), signing.encode("ascii"), hashlib.sha256).digest()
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
        if path.endswith(("/claim", "/claim-submission-recovery", "/submission-started",
                          "/runtime-submission", "/consume")):
            headers["X-SCC-Workload-Token"] = self._workload_token()
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = Request(
            f"{self.base_url}{path}", data=data, headers=headers, method=method
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                status = getattr(response, "status", 200)
                raw = response.read()
        except HTTPError as exc:
            raise SCCDispatchAPIError(
                f"SCC dispatch API returned HTTP {exc.code}"
            ) from exc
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
            {"worker_id": worker_id, "lease_seconds": lease_seconds},
        )

    async def claim_submission_recovery(
        self, intent_id: str, *, worker_id: str, lease_seconds: int
    ) -> dict[str, Any]:
        return await self._async_request(
            "POST",
            f"/v1/execution-dispatch-intents/{quote(intent_id, safe='')}/claim-submission-recovery",
            {"worker_id": worker_id, "lease_seconds": lease_seconds},
        )

    async def mark_submission_started(
        self, intent_id: str, *, worker_id: str, fencing_token: int
    ) -> dict[str, Any]:
        return await self._async_request(
            "POST",
            f"/v1/execution-dispatch-intents/{quote(intent_id, safe='')}/submission-started",
            {"worker_id": worker_id, "fencing_token": fencing_token},
        )

    async def consume_dispatch_permit(
        self, permit_id: str, *, intent_id: str, motor_id: str, request_digest: str
    ) -> dict[str, Any]:
        """Consume SCC's generation-bound permit immediately before task admission."""
        return await self._async_request(
            "POST",
            f"/v1/motor-dispatch-permits/{quote(permit_id, safe='')}/consume",
            {"intent_id": intent_id, "motor_id": motor_id,
             "request_digest": request_digest},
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
                "worker_id": worker_id,
                "fencing_token": fencing_token,
                "runtime_name": runtime_name,
                "runtime_execution_id": runtime_execution_id,
                "status": status,
            },
        )
