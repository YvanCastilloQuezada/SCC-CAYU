"""Deployable SCC governance API process.

The first deployment surface deliberately exposes only the worker identity
boundary until a real human/service identity provider is configured.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable

from .errors import RuntimeUnavailableError, ValidationError
from .service import SCCService
from .store import SQLiteStore
from .cayu_integration import build_cayu_scc_integration
from .governed_dispatch import ExecutionPolicy
from .api import create_app


class _UnavailableRuntime:
    """Fail-closed runtime port; SCC service startup never dispatches to CAYU."""

    runtime_name = "unconfigured"

    def submit(self, request: Any) -> Any:
        raise RuntimeUnavailableError("SCC runtime adapter is not configured")

    def inspect(self, runtime_execution_id: str) -> dict[str, Any]:
        raise RuntimeUnavailableError("SCC runtime adapter is not configured")


def _required_secret(name: str, minimum_bytes: int = 32) -> str:
    value = os.environ.get(name, "")
    if not isinstance(value, str) or len(value.encode("utf-8")) < minimum_bytes:
        raise ValidationError(f"{name} must be configured with at least {minimum_bytes} bytes")
    return value


def create_deployment_app(
    *,
    principal_resolver: Callable[[dict[str, Any]], Any] | None = None,
    route_c_application: Any | None = None,
    lifecycle_preparation_adapter: Callable[[Any], Any] | None = None,
    cayu_execution_policy: ExecutionPolicy | None = None,
    cayu_execution_enabled: bool = False,
) -> Callable:
    """Build the SCC API using explicit, fail-closed deployment configuration."""
    database = os.environ.get("SCC_DATABASE_PATH", "").strip()
    if not database or database == ":memory:":
        raise ValidationError("SCC_DATABASE_PATH must name a persistent database file")
    database_path = Path(database).expanduser()
    if not database_path.is_absolute():
        raise ValidationError("SCC_DATABASE_PATH must be absolute")

    bearer_token = _required_secret("SCC_API_BEARER_TOKEN")
    raw_keys = os.environ.get("SCC_WORKLOAD_TOKEN_KEYS", "").strip()
    if not raw_keys:
        raise ValidationError("SCC_WORKLOAD_TOKEN_KEYS is required; worker routes must fail closed")
    try:
        key_config = json.loads(raw_keys)
    except json.JSONDecodeError:
        raise ValidationError("SCC_WORKLOAD_TOKEN_KEYS must be valid JSON") from None
    if not isinstance(key_config, dict) or not key_config:
        raise ValidationError("SCC_WORKLOAD_TOKEN_KEYS must be a non-empty JSON object")

    store = SQLiteStore(database_path)
    runtime: Any = _UnavailableRuntime()
    governed_dispatch = None
    if os.environ.get("CAYU_BASE_URL", "").strip():
        integration = build_cayu_scc_integration(
            store,
            policy=cayu_execution_policy,
            execution_enabled=cayu_execution_enabled,
        )
        runtime = integration.runtime
        governed_dispatch = integration.dispatch
    elif cayu_execution_enabled:
        raise ValidationError(
            "CAYU_BASE_URL is required when CAYU execution is explicitly enabled"
        )
    service = SCCService(
        store,
        runtime,
        governed_dispatch=governed_dispatch,
    )
    if principal_resolver is None and os.environ.get("SCC_DEV_IDP_ENABLED", "").strip().lower() == "true":
        from .dev_identity import build_development_principal_resolver_from_env
        principal_resolver = build_development_principal_resolver_from_env()
    api = create_app(
        service,
        bearer_token,
        principal_resolver=principal_resolver,
        route_c_application=route_c_application,
        lifecycle_preparation_adapter=lifecycle_preparation_adapter,
    )

    def app(environ: dict[str, Any], start_response: Callable):
        # Liveness only: no database details, credentials or readiness claims.
        if environ.get("REQUEST_METHOD", "GET").upper() == "GET" and environ.get("PATH_INFO") == "/healthz":
            body = b'{"status":"ok"}'
            start_response("200 OK", [
                ("Content-Type", "application/json"),
                ("Content-Length", str(len(body))),
                ("Cache-Control", "no-store"),
            ])
            return [body]
        return api(environ, start_response)

    return app


