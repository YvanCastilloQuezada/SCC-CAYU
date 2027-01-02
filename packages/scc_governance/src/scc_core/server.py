"""Deployable SCC governance API process.

The first deployment surface deliberately exposes only the worker identity
boundary until a real human/service identity provider is configured.
"""
from __future__ import annotations

import importlib
import json
import os
from pathlib import Path
from typing import Any, Callable, Mapping

from .errors import RuntimeUnavailableError, ValidationError
from .service import SCCService
from .store import SQLiteStore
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
    transversal_agent_handlers: Mapping[str, Callable] | None = None,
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

    service = SCCService(SQLiteStore(database_path), _UnavailableRuntime())
    if principal_resolver is None and os.environ.get("SCC_DEV_IDP_ENABLED", "").strip().lower() == "true":
        from .dev_identity import build_development_principal_resolver_from_env
        principal_resolver = build_development_principal_resolver_from_env()
    from .lifecycle_context import LifecycleContextAssembler
    transversal_coordinator = None
    if transversal_agent_handlers is not None:
        from .transversal_agents import (
            AGENT_ROLES, TransversalAgentCoordinator, TransversalAgentEventStore,
        )
        if not isinstance(transversal_agent_handlers, Mapping):
            raise ValidationError("transversal_agent_handlers must be a role-to-handler mapping")
        supplied_roles = set(transversal_agent_handlers)
        required_roles = set(AGENT_ROLES)
        if supplied_roles != required_roles:
            missing = sorted(required_roles - supplied_roles)
            unknown = sorted(supplied_roles - required_roles)
            raise ValidationError(
                "transversal runtime requires exactly six real handlers; "
                f"missing={missing}, unknown={unknown}"
            )
        if any(not callable(handler) for handler in transversal_agent_handlers.values()):
            raise ValidationError("every transversal agent handler must be callable")
        transversal_store = TransversalAgentEventStore(database_path)
        transversal_coordinator = TransversalAgentCoordinator(
            transversal_store, transversal_agent_handlers,
        )
    elif lifecycle_preparation_adapter is not None:
        from .transversal_agents import AGENT_ROLES, TransversalAgentCoordinator
        factory_spec = os.environ.get(
            "SCC_TRANSVERSAL_COMPOSITION_FACTORY",
            "opc_agents.transversal_runtime:build_transversal_coordinator",
        ).strip()
        if ":" not in factory_spec:
            raise ValidationError(
                "SCC_TRANSVERSAL_COMPOSITION_FACTORY must use package.module:factory"
            )
        module_name, factory_name = factory_spec.split(":", 1)
        try:
            module = importlib.import_module(module_name)
            factory = getattr(module, factory_name)
        except (ImportError, AttributeError) as exc:
            raise ValidationError(
                "complete six-agent runtime composition factory could not be loaded"
            ) from exc
        if not callable(factory):
            raise ValidationError("transversal composition factory must be callable")
        transversal_coordinator = factory(str(database_path))
        if not isinstance(transversal_coordinator, TransversalAgentCoordinator):
            raise ValidationError(
                "transversal composition factory must return TransversalAgentCoordinator"
            )
        if set(transversal_coordinator.handlers) != set(AGENT_ROLES):
            raise ValidationError("transversal composition factory must register exactly six handlers")
        if any(not callable(handler) for handler in transversal_coordinator.handlers.values()):
            raise ValidationError("transversal composition factory returned a non-callable handler")
        actual_database = Path(transversal_coordinator.store.database).expanduser().resolve()
        if actual_database != database_path.resolve():
            raise ValidationError("transversal coordinator must use the canonical SCC SQLite database")
    route_resolver = (
        lambda project_id, request_id: LifecycleContextAssembler.resolve_preparation_route(
            database_path, project_id=project_id, request_id=request_id,
        )
    ) if lifecycle_preparation_adapter is not None else None
    route_progress_resolver = (
        lambda project_id, request_id, route: LifecycleContextAssembler.resolve_route_progress(
            database_path, project_id=project_id, request_id=request_id, route=route,
        )
    ) if lifecycle_preparation_adapter is not None else None
    api = create_app(
        service,
        bearer_token,
        principal_resolver=principal_resolver,
        route_c_application=route_c_application,
        lifecycle_preparation_adapter=lifecycle_preparation_adapter,
        lifecycle_route_resolver=route_resolver,
        lifecycle_route_progress_resolver=route_progress_resolver,
        transversal_event_coordinator=transversal_coordinator,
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


