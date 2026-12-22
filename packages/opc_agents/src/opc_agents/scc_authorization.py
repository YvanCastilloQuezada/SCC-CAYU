"""Read-only, fail-closed client for SCC's canonical execution authorization API.

CAYU never creates, renews, revokes, or stores SCC authorizations. It fetches
one authorization from SCC and verifies its exact scope before model execution.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from .opportunity_digest import opportunity_request_digest


class SCCAuthorizationError(RuntimeError):
    """Raised when SCC authorization is absent, invalid, or unreachable."""


@dataclass(frozen=True, slots=True)
class VerifiedSCCAuthorization:
    authorization_id: str
    dispatch_intent_id: str
    runtime_execution_id: str
    project_id: str
    plan_id: str
    task_id: str
    request_digest: str
    decision: str
    policy_version: str
    expires_at: str
    limits: dict[str, Any]
    execution_principal: str
    approved_by: str


class SCCAuthorizationAdapter:
    """Verify a task against SCC's read-only authorization record."""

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
            raise ValueError(
                "Plain HTTP to non-loopback SCC endpoints requires explicit internal-network opt-in"
            )
        self._base_url = base_url.rstrip("/")
        self._bearer_token = bearer_token
        self._timeout_seconds = float(timeout_seconds)

    @staticmethod
    def _required_text(request: Mapping[str, Any], field: str) -> str:
        value = request.get(field)
        if not isinstance(value, str) or not value.strip():
            raise SCCAuthorizationError(f"Missing required authorization field: {field}")
        return value.strip()

    def verify(self, request: Mapping[str, Any]) -> VerifiedSCCAuthorization:
        if not isinstance(request, Mapping):
            raise SCCAuthorizationError("CAYU task input must be an object")

        authorization_ref = self._required_text(request, "authorization_ref")
        if self._required_text(request, "authorization_id") != authorization_ref:
            raise SCCAuthorizationError("Authorization reference and authorization_id differ")
        execution_principal = self._required_text(request, "execution_principal")
        approved_by = self._required_text(request, "approved_by")
        dispatch_intent_ref = self._required_text(request, "dispatch_intent_ref")
        cayu_task_id = self._required_text(request, "task_id")
        try:
            computed_digest = opportunity_request_digest(request)
        except ValueError as exc:
            raise SCCAuthorizationError(
                f"Opportunity request is invalid: {exc}"
            ) from exc
        supplied_digest = self._required_text(request, "request_digest")
        if computed_digest != supplied_digest:
            raise SCCAuthorizationError(
                "Opportunity request content does not match its authorized SHA-256 digest"
            )
        expected = {
            "project_id": self._required_text(request, "project_id"),
            "plan_id": self._required_text(request, "plan_id"),
            "task_id": self._required_text(request, "scc_task_id"),
            "request_digest": self._required_text(request, "request_digest"),
        }
        url = (
            f"{self._base_url}/v1/execution-authorizations/"
            f"{quote(authorization_ref, safe='')}"
        )
        http_request = Request(
            url,
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {self._bearer_token}",
            },
            method="GET",
        )
        try:
            with urlopen(http_request, timeout=self._timeout_seconds) as response:
                status = getattr(response, "status", 200)
                raw = response.read()
        except HTTPError as exc:
            raise SCCAuthorizationError(
                f"SCC authorization lookup failed with HTTP {exc.code}"
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise SCCAuthorizationError(
                "SCC authorization service is unavailable; execution is blocked"
            ) from exc

        if status != 200:
            raise SCCAuthorizationError(
                f"SCC authorization lookup returned HTTP {status}"
            )
        try:
            record = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise SCCAuthorizationError("SCC returned an invalid authorization document") from exc
        if not isinstance(record, dict):
            raise SCCAuthorizationError("SCC authorization document must be an object")

        if record.get("authorization_id") != authorization_ref:
            raise SCCAuthorizationError("SCC authorization identifier mismatch")
        if record.get("principal_id") != execution_principal:
            raise SCCAuthorizationError("SCC execution principal mismatch")
        if record.get("approved_by") != approved_by:
            raise SCCAuthorizationError("SCC approving principal mismatch")
        for field, expected_value in expected.items():
            if record.get(field) != expected_value:
                raise SCCAuthorizationError(
                    f"SCC authorization scope mismatch: {field}"
                )
        if record.get("decision") != "ALLOW":
            raise SCCAuthorizationError("SCC authorization decision is not ALLOW")
        if record.get("revoked_at") is not None:
            raise SCCAuthorizationError("SCC authorization has been revoked")

        expires_at = record.get("expires_at")
        if not isinstance(expires_at, str) or not expires_at.strip():
            raise SCCAuthorizationError("SCC authorization has no valid expiry")
        try:
            expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise SCCAuthorizationError("SCC authorization expiry is invalid") from exc
        if expiry.tzinfo is None:
            raise SCCAuthorizationError("SCC authorization expiry must include a timezone")
        if expiry.astimezone(timezone.utc) <= datetime.now(timezone.utc):
            raise SCCAuthorizationError("SCC authorization has expired")

        policy_version = record.get("policy_version")
        if not isinstance(policy_version, str) or not policy_version.strip():
            raise SCCAuthorizationError("SCC authorization policy_version is missing")

        limits = record.get("limits")
        if not isinstance(limits, dict):
            raise SCCAuthorizationError("SCC authorization limits must be an object")
        max_tokens = limits.get("max_tokens")
        if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or max_tokens <= 0:
            raise SCCAuthorizationError(
                "SCC authorization must include a positive max_tokens execution limit"
            )

        intent_url = (
            f"{self._base_url}/v1/execution-dispatch-intents/"
            f"{quote(dispatch_intent_ref, safe='')}"
        )
        intent_request = Request(
            intent_url,
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {self._bearer_token}",
            },
            method="GET",
        )
        try:
            with urlopen(intent_request, timeout=self._timeout_seconds) as response:
                intent_status = getattr(response, "status", 200)
                intent_raw = response.read()
        except HTTPError as exc:
            raise SCCAuthorizationError(
                f"SCC dispatch-intent lookup failed with HTTP {exc.code}"
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise SCCAuthorizationError(
                "SCC dispatch-intent service is unavailable; execution is blocked"
            ) from exc
        if intent_status != 200:
            raise SCCAuthorizationError(
                f"SCC dispatch-intent lookup returned HTTP {intent_status}"
            )
        try:
            intent = json.loads(intent_raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise SCCAuthorizationError("SCC returned an invalid dispatch-intent document") from exc
        if not isinstance(intent, dict):
            raise SCCAuthorizationError("SCC dispatch-intent document must be an object")
        if intent.get("intent_id") != dispatch_intent_ref:
            raise SCCAuthorizationError("SCC dispatch-intent identifier mismatch")
        if intent.get("authorization_id") != authorization_ref:
            raise SCCAuthorizationError("SCC dispatch intent references a different authorization")
        for field, expected_value in expected.items():
            if intent.get(field) != expected_value:
                raise SCCAuthorizationError(
                    f"SCC dispatch-intent scope mismatch: {field}"
                )
        if intent.get("request_digest") != expected["request_digest"]:
            raise SCCAuthorizationError("SCC dispatch-intent request digest mismatch")
        if intent.get("state") != "SUBMITTED":
            raise SCCAuthorizationError("SCC dispatch intent has not been submitted")
        if intent.get("runtime_name") != "cayu":
            raise SCCAuthorizationError("SCC dispatch intent targets a different runtime")
        if intent.get("runtime_execution_id") != cayu_task_id:
            raise SCCAuthorizationError("SCC runtime task identity does not match the claimed CAYU task")

        return VerifiedSCCAuthorization(
            authorization_id=authorization_ref,
            dispatch_intent_id=dispatch_intent_ref,
            runtime_execution_id=cayu_task_id,
            project_id=expected["project_id"],
            plan_id=expected["plan_id"],
            task_id=expected["task_id"],
            request_digest=expected["request_digest"],
            decision="ALLOW",
            policy_version=policy_version,
            expires_at=expires_at,
            limits=dict(limits),
            execution_principal=execution_principal,
            approved_by=approved_by,
        )
