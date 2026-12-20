"""Bearer-authenticated async client for SCC's fenced dispatch lifecycle API."""
from __future__ import annotations

import asyncio
import json
import os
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
        )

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
