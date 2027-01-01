"""Read-only, fail-closed client for SCC's canonical execution authorization API.

CAYU never creates, renews, revokes, or stores SCC authorizations. It fetches
one authorization from SCC and verifies its exact scope before model execution.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import time
from dataclasses import dataclass
from datetime import datetime, UTC
from typing import Any
from collections.abc import Mapping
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
    workload_identity_ref: str
    runtime_execution_id: str
    project_id: str
    plan_id: str
    task_id: str
    request_digest: str
    snapshot_id: str
    snapshot_digest_sha256: str
    authorized_workstream_ids: tuple[str, ...]
    decision: str
    policy_version: str
    expires_at: str
    limits: dict[str, Any]


class SCCAuthorizationAdapter:
    """Verify a task against SCC's read-only authorization record."""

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
            raise ValueError(
                "Plain HTTP to non-loopback SCC endpoints requires explicit internal-network opt-in"
            )
        self._base_url = base_url.rstrip("/")
        self._bearer_token = bearer_token
        self._timeout_seconds = float(timeout_seconds)
        self._workload_key_id = workload_key_id.strip()
        self._workload_secret = workload_secret
        self._workload_issuer = workload_issuer.strip()
        self._workload_principal_id = workload_principal_id.strip()
        self._workload_motor_id = workload_motor_id.strip()
        self._workload_audience = workload_audience.strip() or "scc-workload-api"
        credentials = (
            self._workload_key_id, self._workload_secret, self._workload_issuer,
            self._workload_principal_id, self._workload_motor_id,
        )
        if any(credentials) and not all(credentials):
            raise ValueError("all SCC workload credential settings must be provided together")
        if self._workload_secret and len(self._workload_secret.encode("utf-8")) < 32:
            raise ValueError("SCC workload HMAC secret must contain at least 32 bytes")

    def _workload_token(self) -> str:
        if not self._workload_secret:
            raise SCCAuthorizationError("SCC workload identity is not configured")

        def encode(raw: bytes) -> str:
            return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

        header = {"alg": "HS256", "typ": "SCC-WORKLOAD", "kid": self._workload_key_id}
        issued = int(time.time())
        claims = {
            "iss": self._workload_issuer,
            "sub": self._workload_principal_id,
            "motor_id": self._workload_motor_id,
            "aud": self._workload_audience,
            "iat": issued,
            "exp": issued + 60,
            "jti": secrets.token_urlsafe(24),
        }
        signing = encode(json.dumps(
            header, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")) + "." + encode(json.dumps(
            claims, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8"))
        signature = hmac.new(
            self._workload_secret.encode("utf-8"),
            signing.encode("ascii"),
            hashlib.sha256,
        ).digest()
        return signing + "." + encode(signature)

    @staticmethod
    def _required_text(request: Mapping[str, Any], field: str) -> str:
        value = request.get(field)
        if not isinstance(value, str) or not value.strip():
            raise SCCAuthorizationError(f"Missing required authorization field: {field}")
        return value.strip()

    def get_trace_context(self, dispatch_intent_id: str) -> str | None:
        """Read the durable W3C parent for an already verified dispatch intent."""
        if not isinstance(dispatch_intent_id, str) or not dispatch_intent_id.strip():
            raise SCCAuthorizationError("dispatch_intent_id is required")
        url = (
            f"{self._base_url}/v1/execution-dispatch-intents/"
            f"{quote(dispatch_intent_id.strip(), safe='')}/trace-context"
        )
        http_request = Request(
            url,
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {self._bearer_token}",
                "X-SCC-Workload-Token": self._workload_token(),
            },
            method="GET",
        )
        try:
            with urlopen(http_request, timeout=self._timeout_seconds) as response:
                status = getattr(response, "status", 200)
                raw = response.read()
        except HTTPError as exc:
            raise SCCAuthorizationError(
                f"SCC trace-context lookup failed with HTTP {exc.code}"
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise SCCAuthorizationError(
                "SCC trace-context service is unavailable; execution is blocked"
            ) from exc
        if status != 200:
            raise SCCAuthorizationError(
                f"SCC trace-context lookup returned HTTP {status}"
            )
        try:
            record = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise SCCAuthorizationError("SCC returned an invalid trace-context document") from exc
        if not isinstance(record, dict) or record.get("intent_id") != dispatch_intent_id:
            raise SCCAuthorizationError("SCC trace-context intent identity mismatch")
        traceparent = record.get("traceparent")
        if traceparent is None:
            return None
        if not isinstance(traceparent, str):
            raise SCCAuthorizationError("SCC traceparent must be a string or null")
        from scc_core.trace_context import validated_traceparent
        normalized = validated_traceparent(traceparent)
        if normalized is None:
            raise SCCAuthorizationError("SCC returned malformed W3C trace context")
        return normalized

    def verify(self, request: Mapping[str, Any]) -> VerifiedSCCAuthorization:
        if not isinstance(request, Mapping):
            raise SCCAuthorizationError("CAYU task input must be an object")

        authorization_ref = self._required_text(request, "authorization_ref")
        dispatch_intent_ref = self._required_text(request, "dispatch_intent_ref")
        cayu_task_id = self._required_text(request, "task_id")
        expected = {
            "project_id": self._required_text(request, "project_id"),
            "plan_id": self._required_text(request, "plan_id"),
            "task_id": self._required_text(request, "scc_task_id"),
            "request_digest": self._required_text(request, "request_digest"),
        }
        try:
            computed_digest = opportunity_request_digest(request)
        except (TypeError, ValueError) as exc:
            raise SCCAuthorizationError(
                f"Invalid authorized opportunity request: {exc}"
            ) from exc
        if computed_digest != expected["request_digest"]:
            raise SCCAuthorizationError(
                "Opportunity request content does not match its authorized SHA-256 digest"
            )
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
        for field, expected_value in expected.items():
            if record.get(field) != expected_value:
                raise SCCAuthorizationError(
                    f"SCC authorization scope mismatch: {field}"
                )
        route_c_snapshot_id = request.get("snapshot_id")
        route_c_snapshot_digest = request.get("snapshot_digest_sha256")
        route_c_workstreams = request.get("authorized_workstream_ids")
        if route_c_snapshot_id is not None or route_c_snapshot_digest is not None or route_c_workstreams is not None:
            if not isinstance(route_c_snapshot_id, str) or not route_c_snapshot_id.strip():
                raise SCCAuthorizationError("Route C requires an exact Snapshot ID")
            if not isinstance(route_c_snapshot_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", route_c_snapshot_digest):
                raise SCCAuthorizationError("Route C Snapshot digest must be lowercase SHA-256")
            # An explicitly authorized empty workstream scope is valid: SCC
            # authorized the dispatch with no workstream. Only a non-list/non-tuple
            # scope is rejected here; item validation follows below.
            if not isinstance(route_c_workstreams, (list, tuple)):
                raise SCCAuthorizationError("Route C authorized workstream scope must be a list or tuple")
            if any(not isinstance(item, str) or not item.strip() for item in route_c_workstreams):
                raise SCCAuthorizationError("Route C workstream scope contains invalid IDs")
            normalized_workstreams = tuple(sorted(set(item.strip() for item in route_c_workstreams)))
            if len(normalized_workstreams) != len(route_c_workstreams):
                raise SCCAuthorizationError("Route C workstream scope contains invalid or duplicate IDs")
            record_workstreams = record.get("authorized_workstream_ids")
            if not isinstance(record_workstreams, list) or any(
                not isinstance(item, str) or not item.strip() for item in record_workstreams
            ):
                raise SCCAuthorizationError("SCC authorization workstream scope is malformed")
            if (
                record.get("snapshot_id") != route_c_snapshot_id
                or record.get("snapshot_digest_sha256") != route_c_snapshot_digest
                or tuple(sorted(set(item.strip() for item in record_workstreams))) != normalized_workstreams
                or len(record_workstreams) != len(normalized_workstreams)
            ):
                raise SCCAuthorizationError("SCC authorization Snapshot or workstream scope mismatch")
        else:
            legacy_workstreams = record.get("authorized_workstream_ids", [])
            if not isinstance(legacy_workstreams, list) or any(
                not isinstance(item, str) or not item.strip() for item in legacy_workstreams
            ):
                raise SCCAuthorizationError("SCC authorization workstream scope is malformed")
            normalized_workstreams = tuple(legacy_workstreams)
            route_c_snapshot_id = record.get("snapshot_id", "")
            route_c_snapshot_digest = record.get("snapshot_digest_sha256", "")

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
        if expiry.astimezone(UTC) <= datetime.now(UTC):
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
        intent_workstreams = intent.get("authorized_workstream_ids", [])
        if not isinstance(intent_workstreams, list) or any(
            not isinstance(item, str) or not item.strip() for item in intent_workstreams
        ):
            raise SCCAuthorizationError("SCC dispatch-intent workstream scope is malformed")
        if (
            intent.get("snapshot_id", "") != route_c_snapshot_id
            or intent.get("approved_snapshot_digest", intent.get("request_digest")) != (
                route_c_snapshot_digest if route_c_snapshot_id else intent.get("request_digest")
            )
            or tuple(sorted(set(item.strip() for item in intent_workstreams))) != normalized_workstreams
            or len(intent_workstreams) != len(normalized_workstreams)
        ):
            raise SCCAuthorizationError("SCC dispatch-intent Snapshot or workstream scope mismatch")
        if intent.get("state") != "SUBMITTED":
            raise SCCAuthorizationError("SCC dispatch intent has not been submitted")
        if intent.get("runtime_name") != "cayu":
            raise SCCAuthorizationError("SCC dispatch intent targets a different runtime")
        if intent.get("runtime_execution_id") != cayu_task_id:
            raise SCCAuthorizationError("SCC runtime task identity does not match the claimed CAYU task")
        workload_identity_ref = intent.get("submission_worker_id")
        if not isinstance(workload_identity_ref, str) or not re.fullmatch(r"workload:[0-9a-f]{64}", workload_identity_ref):
            raise SCCAuthorizationError("SCC dispatch intent has no authenticated workload claim owner")

        return VerifiedSCCAuthorization(
            authorization_id=authorization_ref,
            dispatch_intent_id=dispatch_intent_ref,
            workload_identity_ref=workload_identity_ref,
            runtime_execution_id=cayu_task_id,
            project_id=expected["project_id"],
            plan_id=expected["plan_id"],
            task_id=expected["task_id"],
            request_digest=expected["request_digest"],
            snapshot_id=route_c_snapshot_id,
            snapshot_digest_sha256=route_c_snapshot_digest,
            authorized_workstream_ids=normalized_workstreams,
            decision="ALLOW",
            policy_version=policy_version,
            expires_at=expires_at,
            limits=dict(limits),
        )
