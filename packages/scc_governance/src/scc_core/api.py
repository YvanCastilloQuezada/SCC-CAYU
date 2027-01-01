"""Minimal authenticated WSGI API for SCC's canonical project/task/operation surface.

This module uses only the Python standard library. It deliberately exposes SCC,
not Cayu's API. Production deployment still requires TLS termination, secret
management, network restrictions, and a real identity/authorization provider.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import asdict, is_dataclass
from enum import Enum
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.parse import parse_qs

from .errors import (
    AuthorizationError, ConflictError, InvalidTransitionError, NotFoundError,
    RuntimeUnavailableError, ValidationError,
)
from .identity import AuthenticatedPrincipal
from .models import OperationRequest, OperationStatus, TaskStatus, new_id
from .planning import PlannedTask
from .project_director import ProjectDirectorStore
from .service import SCCService
from .trace_context import traceparent_from_wsgi

_MAX_BODY_BYTES = 1_048_576
_COPILOT_USE_PERMISSION = "copilot:use"
_EXECUTION_DISPATCH_PERMISSION = "execution:dispatch"
_EXECUTION_RECONCILE_PERMISSION = "execution:reconcile"
_EXECUTION_WORKER_PERMISSION = "execution:worker"
_ROUTE_C_AUTHORIZE_PERMISSION = "route-c:authorize-execution"
_LIFECYCLE_PREPARE_PERMISSION = "lifecycle:prepare"



def _enqueue_lifecycle_preparation_event(
    coordinator: Any,
    *,
    principal_id: str,
    request_id: str,
    assembled: Any,
    evidence: dict[str, Any],
) -> str:
    """Idempotently enqueue preparation evidence after durable SCC read-back."""
    from .transversal_agents import TransversalLifecycleEvent

    preparation_id = evidence.get("preparation_id")
    evidence_digest = evidence.get("evidence_digest")
    if not isinstance(preparation_id, str) or not preparation_id.strip():
        raise ValidationError("verified preparation evidence has no preparation_id")
    if not isinstance(evidence_digest, str) or len(evidence_digest) != 64:
        raise ValidationError("verified preparation evidence has no SHA-256 evidence_digest")
    if not assembled.route_id or not assembled.route_phase_id or assembled.enterprise_stage != 8:
        raise ValidationError("verified route and stage-8 phase are required before transversal enqueue")

    idempotency_key = f"lifecycle-preparation:{preparation_id}"
    stable_id = hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()
    event = TransversalLifecycleEvent.build(
        event_id=f"lifecycle-preparation-{stable_id[:32]}",
        project_id=assembled.project["project_id"],
        request_id=request_id,
        route_id=assembled.route_id,
        route_phase_id=assembled.route_phase_id,
        enterprise_stage=8,
        lifecycle_stage_id="PREPARACION_ENCARGO",
        event_type="LIFECYCLE_PREPARATION_READY",
        correlation_id=request_id,
        idempotency_key=idempotency_key,
        actor_id=principal_id,
        context_digest_sha256=assembled.context_digest,
        snapshot_digest_sha256=None,
        authorization_id=None,
        artifact_refs=(),
        evidence_refs=(f"lifecycle-preparation:{preparation_id}",),
        payload={
            "preparation_id": preparation_id,
            "evidence_digest": evidence_digest,
            "readiness": evidence["readiness"],
            "requires_scc_approval": evidence["requires_scc_approval"],
        },
    )
    coordinator.enqueue(event)
    return event.event_id


def _json_default(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return asdict(value)
    raise TypeError(f"Cannot JSON encode {type(value).__name__}")


def create_app(
    service: SCCService,
    bearer_token: str,
    *,
    copilot_sessions=None,
    principal_resolver: Callable[[dict[str, Any]], AuthenticatedPrincipal | None] | None = None,
    workload_principal_resolver: Callable[[dict[str, Any]], AuthenticatedPrincipal | None] | None = None,
    route_c_application: Any | None = None,
    lifecycle_preparation_adapter: Callable[[Any], Any] | None = None,
    lifecycle_route_resolver: Callable[[str, str], dict[str, Any]] | None = None,
    lifecycle_route_progress_resolver: Callable[[str, str, str], dict[str, Any]] | None = None,
    transversal_event_coordinator: Any | None = None,
    design_standard_store: Any | None = None,
) -> Callable:
    """Create a WSGI app protected by one constant-time checked bearer token.

    The token is an initial service boundary, not a multi-user identity system.
    Actor IDs in request bodies are correlation labels and MUST NOT be trusted
    as authenticated identity in a public deployment.
    """
    if design_standard_store is None:
        database = getattr(service.store, "database", None)
        if isinstance(database, (str, Path)) and str(database) != ":memory:":
            from .design_standard import DesignStandardStore
            design_standard_store = DesignStandardStore(database)

    if not bearer_token or not bearer_token.strip():
        raise ValidationError("SCC API bearer token cannot be empty")

    director = ProjectDirectorStore(service.store.database)
    lifecycle_project_memory = None
    lifecycle_copilot_memory = None
    database = getattr(service.store, "database", None)
    file_backed_database = (
        isinstance(database, (str, Path)) and str(database) != ":memory:"
    )
    if lifecycle_preparation_adapter is not None and not file_backed_database:
        raise ValidationError(
            "Lifecycle preparation requires a file-backed canonical SCC SQLite database"
        )
    if file_backed_database:
        canonical_database = Path(database).expanduser().resolve()
        from .copilot_memory import CopilotMemoryStore
        from .project_memory import ProjectMemoryStore
        lifecycle_project_memory = ProjectMemoryStore(canonical_database)
        configured_copilot_memory = getattr(copilot_sessions, "memory", None)
        if configured_copilot_memory is None:
            lifecycle_copilot_memory = CopilotMemoryStore(canonical_database)
        else:
            configured_database = Path(configured_copilot_memory.database).expanduser().resolve()
            if configured_database != canonical_database:
                raise ValidationError(
                    "Lifecycle Copilot memory must use the canonical SCC SQLite database"
                )
            lifecycle_copilot_memory = configured_copilot_memory
    if principal_resolver is not None and not callable(principal_resolver):
        raise ValidationError("principal_resolver must be callable")
    if workload_principal_resolver is not None and not callable(workload_principal_resolver):
        raise ValidationError("workload_principal_resolver must be callable")
    if lifecycle_preparation_adapter is not None and not callable(lifecycle_preparation_adapter):
        raise ValidationError("lifecycle_preparation_adapter must be callable")
    if lifecycle_route_resolver is not None and not callable(lifecycle_route_resolver):
        raise ValidationError("lifecycle_route_resolver must be callable")
    if transversal_event_coordinator is not None:
        if lifecycle_route_resolver is None:
            raise ValidationError("transversal event production requires an authoritative lifecycle route resolver")
        coordinator_store = getattr(transversal_event_coordinator, "store", None)
        coordinator_database = getattr(coordinator_store, "database", None)
        service_database = getattr(service.store, "database", None)
        if not isinstance(coordinator_database, (str, Path)) or not isinstance(service_database, (str, Path)):
            raise ValidationError("transversal event store must use the canonical file-backed SCC database")
        if Path(coordinator_database).expanduser().resolve() != Path(service_database).expanduser().resolve():
            raise ValidationError("transversal event store must share the canonical SCC SQLite database")

    # Use the canonical SCC HMAC verifier when the deployment provides keys.
    # An explicitly injected resolver remains available for isolated tests.
    if workload_principal_resolver is None and os.environ.get("SCC_WORKLOAD_TOKEN_KEYS", "").strip():
        from .workload_auth import WorkloadTokenVerifier
        workload_principal_resolver = WorkloadTokenVerifier.from_environment(
            service.store.database
        ).resolve

    def app(environ: dict[str, Any], start_response: Callable):
        method = environ.get("REQUEST_METHOD", "GET").upper()
        path = environ.get("PATH_INFO", "/")
        supplied = environ.get("HTTP_AUTHORIZATION", "")
        expected = f"Bearer {bearer_token}"
        if not hmac.compare_digest(supplied, expected):
            return _respond(start_response, "401 Unauthorized", {"error": "unauthorized"})

        try:
            body = _read_json_body(environ) if method in {"POST", "PUT", "PATCH"} else {}
            query = parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=False)
            if path.startswith("/v1/cockpit/projects/") and method == "GET":
                if principal_resolver is None:
                    raise AuthorizationError("trusted principal resolver is required for cockpit reads")
                principal = principal_resolver(environ)
                if not isinstance(principal, AuthenticatedPrincipal):
                    raise AuthorizationError("verified cockpit principal is missing")
                project_id = path.removeprefix("/v1/cockpit/projects/").strip("/")
                if not project_id or "/" in project_id:
                    raise NotFoundError("Cockpit project route not found")
                if f"cockpit:project:{project_id}:read" not in principal.permissions:
                    raise AuthorizationError("principal lacks read permission for this project")
                if any(len(values) != 1 for values in query.values()):
                    raise ValidationError("duplicate cockpit query parameter")
                if query and set(query) - {"task_limit", "operation_limit"}:
                    raise ValidationError("unsupported cockpit query parameter")
                raw_limit = query.get("task_limit", ["50"])[0]
                try:
                    task_limit = int(raw_limit)
                except (TypeError, ValueError):
                    raise ValidationError("task_limit must be an integer") from None
                if task_limit < 1 or task_limit > 100:
                    raise ValidationError("task_limit must be between 1 and 100")
                raw_operation_limit = query.get("operation_limit", ["50"])[0]
                try:
                    operation_limit = int(raw_operation_limit)
                except (TypeError, ValueError):
                    raise ValidationError("operation_limit must be an integer") from None
                if operation_limit < 1 or operation_limit > 100:
                    raise ValidationError("operation_limit must be between 1 and 100")
                project = service.store.get_project(project_id)
                tasks = service.store.list_tasks(project_id=project_id, limit=task_limit)
                operations = service.store.list_operations(
                    project_id=project_id, limit=operation_limit
                )
                observed_at = datetime.now(timezone.utc).isoformat()
                result = {
                    "contract_version": "scc.cockpit.project-read.v1",
                    "source_system": "SCC",
                    "resource_type": "project_workspace",
                    "resource_id": project_id,
                    "observed_at": observed_at,
                    "freshness": "FRESH",
                    "data": {
                        "project": asdict(project),
                        "tasks": [asdict(item) for item in tasks],
                        "operations": [asdict(item) for item in operations],
                    },
                    "evidence_refs": [],
                }
                status = "200 OK"
            elif path == "/v1/qcid/reconciled-assessments":
                if method != "POST":
                    raise NotFoundError("QCID reconciled assessment route not found")
                if principal_resolver is None:
                    raise AuthorizationError("trusted principal resolver is required for QCID")
                principal = principal_resolver(environ)
                if not isinstance(principal, AuthenticatedPrincipal):
                    raise AuthorizationError("verified QCID principal is missing")
                if "qcid:assess" not in principal.permissions:
                    raise AuthorizationError("principal lacks qcid:assess permission")
                required = {"intent_id", "lifecycle_stage"}
                optional = {"lifecycle_stage_id"}
                missing = required - set(body)
                unsupported = set(body) - required - optional
                if missing or unsupported:
                    raise ValidationError(
                        f"QCID request fields invalid; missing={sorted(missing)}, unsupported={sorted(unsupported)}"
                    )
                from .quality_director import QualityDirectorStore
                qcid_store = QualityDirectorStore(service.store.database)
                assessment = qcid_store.record_reconciled_execution_assessment(
                    intent_id=body["intent_id"],
                    lifecycle_stage=body["lifecycle_stage"],
                    lifecycle_stage_id=body.get("lifecycle_stage_id"),
                    assessor_id=principal.principal_id,
                )
                result = asdict(assessment)
                status = "201 Created"
            elif path.startswith("/v1/design/artifacts/") and method == "GET":
                if design_standard_store is None:
                    raise RuntimeUnavailableError("Design standard service is not configured for artifact readback")
                workload_token = environ.get("HTTP_X_SCC_WORKLOAD_TOKEN", "")
                if workload_token:
                    if workload_principal_resolver is None:
                        raise AuthorizationError("trusted workload identity resolver is required for design artifact readback")
                    principal = workload_principal_resolver(environ)
                    if not isinstance(principal, AuthenticatedPrincipal):
                        raise AuthorizationError("verified design artifact workload is missing")
                    from .motor_registry import MotorRegistry
                    MotorRegistry(service.store.database).assert_principal_binding(principal)
                else:
                    if principal_resolver is None:
                        raise AuthorizationError("trusted principal resolver is required for design artifact readback")
                    principal = principal_resolver(environ)
                    if not isinstance(principal, AuthenticatedPrincipal):
                        raise AuthorizationError("verified design artifact reader is missing")
                if "design:read" not in principal.permissions:
                    raise AuthorizationError("principal lacks design:read permission")
                artifact_id = path.removeprefix("/v1/design/artifacts/").strip("/")
                if not artifact_id or "/" in artifact_id:
                    raise NotFoundError("Design artifact route not found")
                result = design_standard_store.get_artifact(artifact_id=artifact_id)
                status = "200 OK"
            elif (
                path == "/v1/design/artifacts"
                and method == "POST"
                and bool(environ.get("HTTP_X_SCC_WORKLOAD_TOKEN", ""))
            ):
                if design_standard_store is None:
                    raise RuntimeUnavailableError("Design standard service is not configured for artifact submission")
                if workload_principal_resolver is None:
                    raise AuthorizationError("trusted workload identity resolver is required for design artifact submission")
                principal = workload_principal_resolver(environ)
                if not isinstance(principal, AuthenticatedPrincipal):
                    raise AuthorizationError("verified design artifact contributor is missing")
                from .motor_registry import MotorRegistry
                MotorRegistry(service.store.database).assert_principal_binding(principal)
                if "design:submit" not in principal.permissions:
                    raise AuthorizationError("principal lacks design:submit permission")
                required_fields = {"project_id", "artifact_type", "content", "evidence_refs"}
                missing = required_fields - set(body)
                unsupported = set(body) - required_fields
                if missing or unsupported:
                    raise ValidationError(
                        f"workload design artifact fields invalid; missing={sorted(missing)}, unsupported={sorted(unsupported)}"
                    )
                workload_artifact_types = {
                    "PRODUCT_BRIEF", "REQUIREMENTS_SPECIFICATION", "UX_UI_DESIGN",
                    "ARCHITECTURE_DESIGN", "ADR_REGISTER", "THREAT_MODEL",
                    "INTEGRATION_CONTRACTS", "TEST_STRATEGY", "OPERATIONAL_DESIGN",
                    "DESIGN_REVIEW_RECORD", "IMPLEMENTATION_BASELINE",
                }
                if body["artifact_type"] not in workload_artifact_types:
                    raise AuthorizationError(
                        "workload contributor artifact type is outside the specification allowlist"
                    )
                content = body["content"]
                evidence_refs = body["evidence_refs"]
                if not isinstance(content, dict) or not content:
                    raise ValidationError("workload design artifact content must be a non-empty object")
                if (
                    not isinstance(evidence_refs, list)
                    or not evidence_refs
                    or not all(isinstance(ref, str) and ref.strip() for ref in evidence_refs)
                ):
                    raise ValidationError("workload design artifact requires non-empty evidence references")
                typed_fields = {
                    "PRODUCT_BRIEF": {"mandate", "sponsor", "problem_statement"},
                    "REQUIREMENTS_SPECIFICATION": {"contract", "project_id", "request_id", "route", "source_bundle_digest_sha256", "analysis", "contributions", "planned_verification_cases", "verification_status"},
                    "UX_UI_DESIGN": {"ux", "ui", "accessibility", "usability_validation", "design_system_refs"},
                    "ARCHITECTURE_DESIGN": {"architecture", "architecture_quality_attributes"},
                    "ADR_REGISTER": {"adr_refs"},
                    "THREAT_MODEL": {"threat_model", "data_classification", "security_controls", "privacy_assessment", "failure_modes", "observability"},
                    "INTEGRATION_CONTRACTS": {"integration_contracts"},
                    "TEST_STRATEGY": {"test_strategy"},
                    "OPERATIONAL_DESIGN": {"operational_model", "observability", "backup_restore", "continuity_recovery", "support_runbooks"},
                    "DESIGN_REVIEW_RECORD": {"review_id", "review_scope", "findings", "conditions", "review_status"},
                    "IMPLEMENTATION_BASELINE": {"technical_specification", "implementation_plan", "baseline_acceptance_criteria", "release_strategy", "rollback_strategy", "resource_baseline", "change_control"},
                }
                missing_content = typed_fields[body["artifact_type"]] - set(content)
                if body["artifact_type"] == "PRODUCT_BRIEF":
                    route_case_field = {"A": "new_product_case", "B": "existing_product_assessment", "C": "hybrid_workstreams"}.get(content.get("route"))
                    if route_case_field is None or content.get(route_case_field) in (None, "", [], {}):
                        raise ValidationError("PRODUCT_BRIEF requires route-specific product case evidence")
                if missing_content:
                    raise ValidationError(
                        f"workload {body['artifact_type']} content missing typed fields: "
                        f"{sorted(missing_content)}"
                    )
                source_digest = content.get("source_bundle_digest_sha256")
                if (
                    not isinstance(source_digest, str)
                    or len(source_digest) != 64
                    or any(char not in "0123456789abcdef" for char in source_digest)
                ):
                    raise ValidationError(
                        "workload design artifact requires a lowercase source bundle SHA-256"
                    )
                artifact_id = design_standard_store.record_artifact(
                    project_id=body["project_id"],
                    artifact_type=body["artifact_type"],
                    content=body["content"],
                    owner_id=principal.principal_id,
                    evidence_refs=body["evidence_refs"],
                    review_status="DRAFT",
                )
                artifact = design_standard_store.get_artifact(artifact_id=artifact_id)
                result = {
                    "artifact_id": artifact_id,
                    "content_digest_sha256": artifact["content_digest_sha256"],
                }
                status = "201 Created"
            elif path.startswith("/v1/design/"):
                if method != "POST" or design_standard_store is None:
                    raise RuntimeUnavailableError("Design standard service is not configured for POST")
                if principal_resolver is None:
                    raise AuthorizationError("trusted principal resolver is required for design governance")
                principal = principal_resolver(environ)
                if not isinstance(principal, AuthenticatedPrincipal):
                    raise AuthorizationError("verified design governance principal is missing")
                design_schemas = {
                    "/v1/design/phases": ({"project_id", "route", "phase", "status", "evidence"}, set()),
                    "/v1/design/artifacts": ({"project_id", "artifact_type", "content", "evidence_refs"}, {"review_status"}),
                    "/v1/design/artifact-reviews": ({"artifact_id", "decision", "rationale"}, set()),
                    "/v1/design/controls": ({"project_id", "control_key", "status", "rationale", "evidence_refs"}, set()),
                    "/v1/design/reviews": ({"project_id", "route", "decision"}, {"findings", "conditions"}),
                    "/v1/design/baselines": ({"project_id", "route"}, set()),
                    "/v1/design/authorizations": ({"snapshot_id", "snapshot_digest", "authorization_id"}, set()),
                    "/v1/design/verifications": ({"snapshot_id", "snapshot_digest", "authorization_id", "intent_id", "evidence"}, set()),
                    "/v1/design/acceptance": ({"snapshot_id", "snapshot_digest", "result", "evidence"}, set()),
                    "/v1/design/continuity": ({"project_id", "request_id", "continuity_decision", "evidence_refs"}, set()),
                    "/v1/design/route-a-authorization": ({"project_id", "request_id", "snapshot_id", "plan_id", "task_id", "idea", "policy_version", "max_tokens", "max_cost_microunits", "allowed_actions", "allowed_motor_ids", "authorization_idempotency_key"}, {"expires_in_seconds"}),
                    "/v1/design/route-a-dispatch": ({"project_id", "request_id", "evidence"}, set()),
                    "/v1/design/route-a-results": ({"project_id", "request_id", "evidence"}, set()),
                }
                schema = design_schemas.get(path)
                if schema is None:
                    raise NotFoundError("Design standard route not found")
                required_fields, optional_fields = schema
                missing = required_fields - set(body)
                unsupported = set(body) - required_fields - optional_fields
                if missing or unsupported:
                    raise ValidationError(
                        f"design request fields invalid; missing={sorted(missing)}, unsupported={sorted(unsupported)}"
                    )
                if path == "/v1/design/phases":
                    if "design:manage" not in principal.permissions: raise AuthorizationError("principal lacks design:manage permission")
                    result = {"evidence_id": design_standard_store.record_phase(project_id=body["project_id"], route=body["route"], phase=body["phase"], status=body["status"], evidence=body["evidence"], recorded_by=principal.principal_id)}
                elif path == "/v1/design/artifacts":
                    if "design:manage" not in principal.permissions: raise AuthorizationError("principal lacks design:manage permission")
                    result = {"artifact_id": design_standard_store.record_artifact(project_id=body["project_id"], artifact_type=body["artifact_type"], content=body["content"], owner_id=principal.principal_id, evidence_refs=body["evidence_refs"], review_status=body.get("review_status", "DRAFT"))}
                elif path == "/v1/design/artifact-reviews":
                    if "design:review" not in principal.permissions: raise AuthorizationError("principal lacks design:review permission")
                    result = {"artifact_review_id": design_standard_store.review_artifact(
                        artifact_id=body["artifact_id"], reviewer_id=principal.principal_id,
                        decision=body["decision"], rationale=body["rationale"])}
                elif path == "/v1/design/controls":
                    if "design:review" not in principal.permissions: raise AuthorizationError("principal lacks design:review permission")
                    result = {"control_id": design_standard_store.record_control(project_id=body["project_id"], control_key=body["control_key"], status=body["status"], rationale=body["rationale"], evidence_refs=body["evidence_refs"], reviewer_id=principal.principal_id)}
                elif path == "/v1/design/reviews":
                    if "design:review" not in principal.permissions: raise AuthorizationError("principal lacks design:review permission")
                    result = {"review_id": design_standard_store.record_formal_review(project_id=body["project_id"], route=body["route"], decision=body["decision"], reviewer_id=principal.principal_id, findings=body.get("findings", []), conditions=body.get("conditions", []))}
                elif path == "/v1/design/baselines":
                    if "design:manage" not in principal.permissions: raise AuthorizationError("principal lacks design:manage permission")
                    result = asdict(design_standard_store.freeze_baseline(project_id=body["project_id"], route=body["route"], created_by=principal.principal_id))
                elif path == "/v1/design/authorizations":
                    if "design:authorize-execution" not in principal.permissions: raise AuthorizationError("principal lacks design:authorize-execution permission")
                    result = {"authorization_id": design_standard_store.authorize_execution(
                        snapshot_id=body["snapshot_id"], snapshot_digest=body["snapshot_digest"],
                        authorization_id=body["authorization_id"])}
                elif path == "/v1/design/verifications":
                    if "design:verify" not in principal.permissions: raise AuthorizationError("principal lacks design:verify permission")
                    result = {"verification_id": design_standard_store.verify_execution(
                        snapshot_id=body["snapshot_id"], snapshot_digest=body["snapshot_digest"],
                        authorization_id=body["authorization_id"], intent_id=body["intent_id"],
                        evidence=body["evidence"], verified_by=principal.principal_id)}
                elif path == "/v1/design/acceptance":
                    if "design:accept" not in principal.permissions: raise AuthorizationError("principal lacks design:accept permission")
                    database = getattr(design_standard_store, "database", None)
                    persistent_database = (
                        isinstance(database, (str, Path)) and str(database) != ":memory:"
                    )
                    if body["result"] == "ACCEPTED" and persistent_database:
                        from .route_a_a12 import preflight_route_a_acceptance, finalize_route_a_acceptance
                        preflight_route_a_acceptance(
                            database=str(database),
                            snapshot_id=body["snapshot_id"],
                            snapshot_digest=body["snapshot_digest"],
                            evidence=body["evidence"],
                            acceptor_principal=principal,
                        )
                    acceptance_id = design_standard_store.accept(
                        snapshot_id=body["snapshot_id"],
                        snapshot_digest=body["snapshot_digest"],
                        result=body["result"],
                        evidence=body["evidence"],
                        accepted_by=principal.principal_id,
                    )
                    result = {"acceptance_id": acceptance_id}
                    if body["result"] == "ACCEPTED" and persistent_database:
                        finalized = finalize_route_a_acceptance(
                            database=str(database),
                            snapshot_id=body["snapshot_id"],
                            snapshot_digest=body["snapshot_digest"],
                            acceptance_id=acceptance_id,
                            acceptor_principal=principal,
                        )
                        if finalized is not None:
                            result["route_a_a11"] = {
                                "verification_id": finalized.verification_id,
                                "acceptance_id": finalized.acceptance_id,
                                "phase_evidence_id": finalized.phase_evidence_id,
                                "phase_digest_sha256": finalized.phase_digest_sha256,
                            }
                elif path == "/v1/design/route-a-authorization":
                    if "design:authorize-execution" not in principal.permissions:
                        raise AuthorizationError("principal lacks design:authorize-execution permission")
                    database = getattr(design_standard_store, "database", None)
                    if not isinstance(database, (str, Path)) or str(database) == ":memory:":
                        raise RuntimeUnavailableError("A8 authorization requires the canonical persistent SCC database")
                    from .route_a_a11 import authorize_route_a_execution
                    result = asdict(authorize_route_a_execution(
                        database=str(database), project_id=body["project_id"], request_id=body["request_id"],
                        snapshot_id=body["snapshot_id"], plan_id=body["plan_id"], task_id=body["task_id"],
                        principal_id=principal.principal_id, idea=body["idea"], policy_version=body["policy_version"],
                        max_tokens=body["max_tokens"], max_cost_microunits=body["max_cost_microunits"],
                        allowed_actions=tuple(body["allowed_actions"]), allowed_motor_ids=tuple(body["allowed_motor_ids"]),
                        authorization_idempotency_key=body["authorization_idempotency_key"],
                        expires_in_seconds=body.get("expires_in_seconds", 600),
                    ))
                elif path == "/v1/design/route-a-dispatch":
                    if "design:verify" not in principal.permissions:
                        raise AuthorizationError("principal lacks design:verify permission")
                    database = getattr(design_standard_store, "database", None)
                    if not isinstance(database, (str, Path)) or str(database) == ":memory:":
                        raise RuntimeUnavailableError("A9 dispatch evidence requires the canonical persistent SCC database")
                    from .route_a_ledger import SQLiteRouteALedger
                    record = SQLiteRouteALedger(str(database)).accept_dispatch_phase(
                        project_id=body["project_id"], request_id=body["request_id"],
                        evidence=body["evidence"], decided_by=principal.principal_id,
                    )
                    result = {"phase_id": record.phase_id, "digest_sha256": record.digest_sha256, "state": record.state}
                elif path == "/v1/design/route-a-results":
                    if "design:verify" not in principal.permissions:
                        raise AuthorizationError("principal lacks design:verify permission")
                    database = getattr(design_standard_store, "database", None)
                    if not isinstance(database, (str, Path)) or str(database) == ":memory:":
                        raise RuntimeUnavailableError("A10 results evidence requires the canonical persistent SCC database")
                    from .route_a_ledger import SQLiteRouteALedger
                    record = SQLiteRouteALedger(str(database)).accept_results_phase(
                        project_id=body["project_id"], request_id=body["request_id"],
                        evidence=body["evidence"], decided_by=principal.principal_id,
                    )
                    result = {"phase_id": record.phase_id, "digest_sha256": record.digest_sha256, "state": record.state}
                elif path == "/v1/design/continuity":
                    if not ({"lifecycle:continue", "lifecycle:replan"} & set(principal.permissions)):
                        raise AuthorizationError("principal lacks lifecycle:continue or lifecycle:replan permission")
                    database = getattr(design_standard_store, "database", None)
                    if not isinstance(database, (str, Path)) or str(database) == ":memory:":
                        raise RuntimeUnavailableError("A12 continuity requires the canonical persistent SCC database")
                    from .route_a_a12 import finalize_route_a_continuity
                    finalized = finalize_route_a_continuity(
                        database=str(database),
                        project_id=body["project_id"],
                        request_id=body["request_id"],
                        continuity_decision=body["continuity_decision"],
                        evidence_refs=body["evidence_refs"],
                        actor_principal=principal,
                    )
                    result = {
                        "route_a_a12": {
                            "continuity_decision": finalized.continuity_decision,
                            "phase_evidence_id": finalized.phase_evidence_id,
                            "phase_digest_sha256": finalized.phase_digest_sha256,
                        }
                    }
                else:
                    raise NotFoundError("Design standard route not found")
                status = "201 Created"
            if (
                path == "/v1/qcid/reconciled-assessments"
                or path.startswith("/v1/design/")
                or path.startswith("/v1/cockpit/projects/")
            ):
                return _respond(start_response, status, result)
            if method == "POST" and path == "/v1/route-c/c11/authorize":
                if route_c_application is None:
                    raise RuntimeUnavailableError("Route C application service is not configured")
                if principal_resolver is None:
                    raise AuthorizationError("trusted principal resolver is required for Route C")
                principal = principal_resolver(environ)
                if not isinstance(principal, AuthenticatedPrincipal):
                    raise AuthorizationError("verified Route C principal is missing")
                if _ROUTE_C_AUTHORIZE_PERMISSION not in principal.permissions:
                    raise AuthorizationError("principal lacks Route C authorization permission")
                result = route_c_application.authorize_stage_11(
                    principal=principal, payload=body
                )
                status = "201 Created" if result.get("created_or_reused") == "CREATED" else "200 OK"
            elif path == "/v1/specification/context":
                if method != "POST":
                    raise NotFoundError("Specification context route not found")
                if lifecycle_project_memory is None or lifecycle_copilot_memory is None:
                    raise RuntimeUnavailableError(
                        "Specification context requires the canonical file-backed SCC memory stores"
                    )
                if not environ.get("HTTP_X_SCC_WORKLOAD_TOKEN", ""):
                    raise AuthorizationError("verified SCC workload identity is required")
                if workload_principal_resolver is None:
                    raise AuthorizationError("trusted workload identity resolver is required")
                principal = workload_principal_resolver(environ)
                if not isinstance(principal, AuthenticatedPrincipal):
                    raise AuthorizationError("verified specification workload is missing")
                from .motor_registry import MotorRegistry
                MotorRegistry(service.store.database).assert_principal_binding(principal)
                if "specification:context:read" not in principal.permissions:
                    raise AuthorizationError("workload lacks specification:context:read permission")
                required = {
                    "project_id", "request_id", "objective_id", "plan_id",
                    "task_id", "target_phase_id",
                }
                optional = {"copilot_session_id", "memory_query", "memory_limit"}
                if required - set(body) or set(body) - required - optional:
                    raise ValidationError(
                        "specification context request has missing or unsupported fields"
                    )
                for field in required:
                    value = body.get(field)
                    if not isinstance(value, str) or not value.strip() or len(value) > 128:
                        raise ValidationError(f"{field} must contain 1..128 characters")
                if "copilot_session_id" in body and (
                    not isinstance(body["copilot_session_id"], str)
                    or not body["copilot_session_id"].strip()
                    or len(body["copilot_session_id"]) > 128
                ):
                    raise ValidationError("copilot_session_id must contain 1..128 characters")
                if "memory_query" in body and (
                    not isinstance(body["memory_query"], str) or len(body["memory_query"]) > 500
                ):
                    raise ValidationError("memory_query must be a string of at most 500 characters")
                if "memory_limit" in body and (
                    isinstance(body["memory_limit"], bool)
                    or not isinstance(body["memory_limit"], int)
                    or not 1 <= body["memory_limit"] <= 100
                ):
                    raise ValidationError("memory_limit must be between 1 and 100")
                from .lifecycle_context import LifecycleContextAssembler
                assembler = LifecycleContextAssembler(
                    core=service.store,
                    director=director,
                    project_memory=lifecycle_project_memory,
                    copilot_memory=lifecycle_copilot_memory,
                )
                envelope = assembler.assemble_specification_context(
                    principal_id=principal.principal_id,
                    **body,
                )
                result = envelope.to_dict()
                status = "200 OK"
            elif path == "/v1/specification/verification-receipts" or path.startswith("/v1/specification/verification-receipts/"):
                if not environ.get("HTTP_X_SCC_WORKLOAD_TOKEN", ""):
                    raise AuthorizationError("verified SCC workload identity is required")
                if workload_principal_resolver is None:
                    raise AuthorizationError("trusted workload identity resolver is required")
                principal = workload_principal_resolver(environ)
                if not isinstance(principal, AuthenticatedPrincipal):
                    raise AuthorizationError("verified specification workload is missing")
                from .motor_registry import MotorRegistry
                MotorRegistry(service.store.database).assert_principal_binding(principal)
                if design_standard_store is None:
                    raise RuntimeUnavailableError("DesignStandardStore is not configured")
                if path == "/v1/specification/verification-receipts":
                    if method != "POST":
                        raise NotFoundError("Specification verification receipt route not found")
                    if "design:submit" not in principal.permissions:
                        raise AuthorizationError("workload lacks design:submit permission")
                    if set(body) != {"receipt"}:
                        raise ValidationError("verification receipt request must contain only the receipt field")
                    persisted = design_standard_store.record_specification_verification_receipt(
                        receipt=body["receipt"], submitted_by=principal.principal_id,
                    )
                    result = {
                        "receipt_id": persisted["receipt_id"],
                        "receipt_digest_sha256": persisted["receipt_digest_sha256"],
                        "idempotent_replay": persisted["idempotent_replay"],
                        "receipt": persisted["receipt"],
                    }
                    status = "200 OK" if persisted["idempotent_replay"] else "201 Created"
                else:
                    if method != "GET":
                        raise NotFoundError("Specification verification receipt route not found")
                    if body:
                        raise ValidationError("verification receipt readback does not accept a request body")
                    if "design:read" not in principal.permissions:
                        raise AuthorizationError("workload lacks design:read permission")
                    receipt_id = path[len("/v1/specification/verification-receipts/"):]
                    if not receipt_id or "/" in receipt_id:
                        raise NotFoundError("Specification verification receipt not found")
                    persisted = design_standard_store.get_specification_verification_receipt(
                        receipt_id=receipt_id,
                    )
                    if (
                        principal.principal_id != persisted["submitted_by"]
                        and not ({"design:review", "design:manage"} & set(principal.permissions))
                    ):
                        raise AuthorizationError("workload cannot read another principal's verification receipt")
                    result = {
                        "receipt": persisted,
                        "receipt_digest_sha256": persisted["receipt_digest_sha256"],
                    }
                    status = "200 OK"
            elif path.startswith("/v1/lifecycle/preparations"):
                if method != "POST" or path != "/v1/lifecycle/preparations":
                    raise NotFoundError("Lifecycle preparation route not found")
                if lifecycle_preparation_adapter is None:
                    raise RuntimeUnavailableError("Lifecycle preparation adapter is not configured")
                if principal_resolver is None:
                    raise AuthorizationError("trusted principal resolver is required")
                principal = principal_resolver(environ)
                if not isinstance(principal, AuthenticatedPrincipal):
                    raise AuthorizationError("verified lifecycle principal is missing")
                if _LIFECYCLE_PREPARE_PERMISSION not in principal.permissions:
                    raise AuthorizationError("principal lacks lifecycle preparation permission")
                required = {
                    "request_id", "stage_id", "project_id", "objective_id",
                    "plan_id", "task_id",
                }
                optional = {"copilot_session_id", "memory_query", "memory_limit"}
                if required - set(body) or set(body) - required - optional:
                    raise ValidationError("lifecycle preparation request has missing or unsupported fields")
                request_id = body.get("request_id")
                if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 128:
                    raise ValidationError("request_id must contain 1..128 characters")
                for field in ("stage_id", "project_id", "objective_id", "plan_id", "task_id"):
                    value = body.get(field)
                    if not isinstance(value, str) or not value.strip() or len(value) > 128:
                        raise ValidationError(f"{field} must contain 1..128 characters")
                if body["stage_id"] != "PREPARACION_ENCARGO":
                    raise ValidationError(
                        "agent preparation endpoint is restricted to PREPARACION_ENCARGO"
                    )
                from .lifecycle_context import LifecycleContextAssembler
                assembler = LifecycleContextAssembler(
                    core=service.store,
                    director=director,
                    project_memory=lifecycle_project_memory,
                    copilot_memory=lifecycle_copilot_memory,
                )
                route_context = None
                route_progress = None
                if lifecycle_route_resolver is not None:
                    route_context = lifecycle_route_resolver(body["project_id"], request_id)
                if route_context is not None and lifecycle_route_progress_resolver is not None:
                    route_progress = lifecycle_route_progress_resolver(
                        body["project_id"], request_id, route_context["route_id"],
                    )
                assembled = assembler.assemble(
                    principal_id=principal.principal_id,
                    request_id=request_id,
                    stage_id=body["stage_id"],
                    project_id=body["project_id"],
                    objective_id=body["objective_id"],
                    plan_id=body["plan_id"],
                    task_id=body["task_id"],
                    copilot_session_id=body.get("copilot_session_id"),
                    memory_query=body.get("memory_query"),
                    memory_limit=body.get("memory_limit", 20),
                    route_context=route_context,
                    route_progress=route_progress,
                )
                existing = service.store.find_lifecycle_preparation_request(
                    principal_id=principal.principal_id, request_id=request_id,
                )
                if existing is not None:
                    prior = existing["evidence"]
                    expected_scope = {
                        "principal_id": principal.principal_id,
                        "request_id": request_id,
                        "stage_id": "PREPARACION_ENCARGO",
                        "project_id": body["project_id"],
                        "objective_id": body["objective_id"],
                        "plan_id": body["plan_id"],
                        "plan_revision": assembled.plan_revision["revision"],
                        "task_id": body["task_id"],
                        "context_digest": assembled.context_digest,
                        "readiness": "PREPARED_PENDING_SCC_APPROVAL",
                        "requires_scc_approval": True,
                    }
                    if any(prior.get(key) != value for key, value in expected_scope.items()):
                        raise ConflictError(
                            "request_id already exists for a different lifecycle context; use a new request_id"
                        )
                    transversal_event_id = None
                    if transversal_event_coordinator is not None:
                        transversal_event_id = _enqueue_lifecycle_preparation_event(
                            transversal_event_coordinator,
                            principal_id=principal.principal_id,
                            request_id=request_id,
                            assembled=assembled,
                            evidence=prior,
                        )
                    return _respond(start_response, "200 OK", {
                        "preparation_id": prior["preparation_id"],
                        "event_id": existing["event_id"],
                        "transversal_event_id": transversal_event_id,
                        "context_digest": prior["context_digest"],
                        "route_id": assembled.route_id,
                        "route_phase_id": assembled.route_phase_id,
                        "enterprise_stage": assembled.enterprise_stage,
                        "evidence_digest": prior["evidence_digest"],
                        "readiness": prior["readiness"],
                        "requires_scc_approval": prior["requires_scc_approval"],
                        "created": False,
                    })
                prepared = lifecycle_preparation_adapter(assembled)
                # The frozen context DTO contains nested mappings. Recompute its
                # digest after the adapter returns to detect accidental or hostile
                # mutation across the trusted extension boundary.
                assembled_payload = assembled.to_dict()
                claimed_context_digest = assembled_payload.pop("context_digest", None)
                recomputed_context_digest = hashlib.sha256(json.dumps(
                    assembled_payload, ensure_ascii=False, sort_keys=True,
                    separators=(",", ":"), allow_nan=False,
                ).encode("utf-8")).hexdigest()
                if recomputed_context_digest != claimed_context_digest:
                    raise ConflictError("lifecycle context was mutated by the preparation adapter")
                evidence_object = getattr(prepared, "evidence", None)
                if evidence_object is None or not callable(getattr(evidence_object, "to_dict", None)):
                    raise ValidationError("lifecycle adapter must return evidence with to_dict()")
                evidence = evidence_object.to_dict()
                if not isinstance(evidence, dict):
                    raise ValidationError("lifecycle preparation evidence must be an object")
                # Dataclass tuples are serialized as JSON arrays by the audit store.
                # Normalize once so the persisted read-back comparison is structural.
                evidence = json.loads(json.dumps(
                    evidence, ensure_ascii=False, sort_keys=True, allow_nan=False,
                ))
                expected_scope = {
                    "principal_id": principal.principal_id,
                    "request_id": request_id,
                    "stage_id": "PREPARACION_ENCARGO",
                    "project_id": body["project_id"],
                    "objective_id": body["objective_id"],
                    "plan_id": body["plan_id"],
                    "plan_revision": assembled.plan_revision["revision"],
                    "task_id": body["task_id"],
                    "context_digest": assembled.context_digest,
                    "readiness": "PREPARED_PENDING_SCC_APPROVAL",
                    "requires_scc_approval": True,
                }
                if any(evidence.get(key) != value for key, value in expected_scope.items()):
                    raise AuthorizationError("prepared evidence does not match authenticated lifecycle scope")
                stored = service.store.record_lifecycle_preparation(evidence)
                verified = service.store.get_lifecycle_preparation(stored["preparation_id"])
                if verified != evidence:
                    raise ConflictError("persisted lifecycle evidence read-back differs from preparation result")
                transversal_event_id = None
                if transversal_event_coordinator is not None:
                    transversal_event_id = _enqueue_lifecycle_preparation_event(
                        transversal_event_coordinator,
                        principal_id=principal.principal_id,
                        request_id=request_id,
                        assembled=assembled,
                        evidence=verified,
                    )
                result = {
                    "preparation_id": stored["preparation_id"],
                    "event_id": stored["event_id"],
                    "transversal_event_id": transversal_event_id,
                    "context_digest": assembled.context_digest,
                    "route_id": assembled.route_id,
                    "route_phase_id": assembled.route_phase_id,
                    "enterprise_stage": assembled.enterprise_stage,
                    "evidence_digest": stored["evidence_digest"],
                    "readiness": verified["readiness"],
                    "requires_scc_approval": verified["requires_scc_approval"],
                    "created": stored["created"],
                }
                return _respond(start_response, "201 Created" if stored["created"] else "200 OK", result)
            elif path.startswith("/v1/copilot/"):
                if copilot_sessions is None:
                    raise RuntimeUnavailableError("Copilot session service is not configured")
                if principal_resolver is None:
                    raise AuthorizationError("trusted principal resolver is not configured")
                principal = principal_resolver(environ)
                if not isinstance(principal, AuthenticatedPrincipal):
                    raise AuthorizationError("verified principal is missing")
                if _COPILOT_USE_PERMISSION not in principal.permissions:
                    raise AuthorizationError("principal lacks Copilot permission")
                result, status = _copilot_route(
                    copilot_sessions, principal.principal_id, method, path, query, body
                )
            elif (
                (
                    method == "GET"
                    and path.startswith("/v1/execution-dispatch-intents/")
                    and path.endswith("/trace-context")
                )
                or (
                method == "POST"
                and (
                    path == "/v1/operations/dispatch"
                    or (
                        path.startswith("/v1/execution-dispatch-intents/")
                        and path.endswith(("/dispatch", "/reconcile"))
                    )
                    or (
                        path.startswith("/v1/execution-dispatch-intents/")
                        and path.endswith(("/claim", "/claim-submission-recovery", "/submission-started", "/runtime-submission"))
                    )
                )
                )
            ):
                is_worker_transition = (
                    method == "GET" and path.endswith("/trace-context")
                ) or path.endswith(("/claim", "/claim-submission-recovery", "/submission-started", "/runtime-submission"))
                resolver = workload_principal_resolver if is_worker_transition else principal_resolver
                if resolver is None:
                    raise AuthorizationError("trusted workload identity resolver is required" if is_worker_transition else "trusted principal resolver is required for execution")
                principal = resolver(environ)
                if not isinstance(principal, AuthenticatedPrincipal):
                    raise AuthorizationError("verified execution principal is missing")
                if is_worker_transition:
                    from .motor_registry import MotorRegistry
                    MotorRegistry(service.store.database).assert_principal_binding(principal)
                required_permission = (
                    _EXECUTION_WORKER_PERMISSION if is_worker_transition
                    else _EXECUTION_RECONCILE_PERMISSION if path.endswith("/reconcile")
                    else _EXECUTION_DISPATCH_PERMISSION
                )
                if required_permission not in principal.permissions:
                    raise AuthorizationError("principal lacks required execution permission")
                result, status = _route(
                    service, director, method, path, query, body,
                    principal=principal,
                    traceparent=traceparent_from_wsgi(environ),
                )
            else:
                result, status = _route(service, director, method, path, query, body)
            return _respond(start_response, status, result)
        except NotFoundError as exc:
            return _respond(start_response, "404 Not Found", {"error": str(exc)})
        except (ValidationError, ValueError, json.JSONDecodeError) as exc:
            return _respond(start_response, "400 Bad Request", {"error": str(exc)})
        except ConflictError as exc:
            return _respond(start_response, "409 Conflict", {"error": str(exc)})
        except (AuthorizationError, PermissionError):
            return _respond(start_response, "403 Forbidden", {"error": "forbidden"})
        except InvalidTransitionError as exc:
            return _respond(start_response, "409 Conflict", {"error": str(exc)})
        except RuntimeUnavailableError as exc:
            payload = {"error": "runtime_unavailable"}
            # Isolated E2E diagnostics may reveal the upstream failure category.
            # Production responses remain deliberately non-disclosing.
            if os.environ.get("SCC_CAYU_DEBUG_DISPATCH_ERRORS", "").strip().lower() == "true":
                payload["detail"] = str(exc)[:512]
            return _respond(start_response, "503 Service Unavailable", payload)
        except Exception:
            # Do not leak stack traces, request payloads, tokens, or provider data.
            return _respond(start_response, "500 Internal Server Error",
                            {"error": "internal_error"})

    return app


def _read_json_body(environ: dict[str, Any]) -> dict[str, Any]:
    raw_length = environ.get("CONTENT_LENGTH") or "0"
    try:
        length = int(raw_length)
    except ValueError:
        raise ValidationError("Invalid Content-Length") from None
    if length < 0 or length > _MAX_BODY_BYTES:
        raise ValidationError("Request body exceeds the 1 MiB limit")
    stream = environ["wsgi.input"]
    raw = stream.read(length)
    if len(raw) != length:
        raise ValidationError("Request body ended before Content-Length")
    if not raw:
        return {}
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValidationError("Request body must be valid UTF-8 JSON") from None
    if not isinstance(value, dict):
        raise ValidationError("Request JSON body must be an object")
    return value


def _int_query(query: dict[str, list[str]], name: str, default: int) -> int:
    values = query.get(name)
    return default if not values else int(values[0])


def _copilot_route(copilot_sessions, principal_id: str, method: str, path: str,
                   query: dict[str, list[str]], body: dict[str, Any]):
    """Principal-scoped Copilot transport; identity comes only from trusted middleware."""
    if method == "POST" and path == "/v1/copilot/sessions":
        if set(body) - {"title", "project_id", "request_id"}:
            raise ValidationError("unsupported Copilot session fields")
        title = body.get("title")
        if not isinstance(title, str):
            raise ValidationError("title must be a string")
        project_id = body.get("project_id")
        if project_id is not None and (
            not isinstance(project_id, str) or not project_id.strip()
            or len(project_id) > 128
        ):
            raise ValidationError("project_id must be a non-empty string")
        request_id = body.get("request_id")
        if request_id is not None and (
            not isinstance(request_id, str) or not request_id.strip()
            or len(request_id) > 128
        ):
            raise ValidationError("request_id must be a non-empty string")
        return copilot_sessions.create_session(
            principal_id=principal_id, title=title, project_id=project_id,
            request_id=request_id,
        ), "201 Created"

    if method == "GET" and path == "/v1/copilot/sessions":
        project_values = query.get("project_id")
        project_id = project_values[0] if project_values else None
        if project_id is not None and (not project_id.strip() or len(project_id) > 128):
            raise ValidationError("project_id query parameter is invalid")
        return copilot_sessions.list_sessions(
            principal_id=principal_id, project_id=project_id,
            limit=_int_query(query, "limit", 50),
            offset=_int_query(query, "offset", 0),
        ), "200 OK"

    parts = path.strip("/").split("/")
    if len(parts) == 5 and parts[:3] == ["v1", "copilot", "sessions"]:
        session_id, action = parts[3], parts[4]
        if not session_id or len(session_id) > 128:
            raise ValidationError("session_id is invalid")
        if method == "POST" and action == "turn":
            if set(body) - {"message", "idempotency_key"}:
                raise ValidationError("unsupported Copilot turn fields")
            message = body.get("message")
            if not isinstance(message, str) or not message.strip():
                raise ValidationError("message must be a non-empty string")
            idempotency_key = body.get("idempotency_key")
            if idempotency_key is not None and (
                not isinstance(idempotency_key, str) or not idempotency_key.strip()
                or len(idempotency_key) > 128
            ):
                raise ValidationError("idempotency_key must contain 1..128 characters")
            return copilot_sessions.respond(
                session_id=session_id, principal_id=principal_id,
                user_message=message, idempotency_key=idempotency_key,
            ), "200 OK"
        if method == "POST" and action == "archive":
            if body:
                raise ValidationError("archive request body must be empty")
            return copilot_sessions.archive_session(
                session_id=session_id, principal_id=principal_id,
            ), "200 OK"

    return {"error": "not_found"}, "404 Not Found"


def _submit_to_cayu(
    payload: dict[str, Any], *, traceparent: str | None = None
) -> dict[str, Any]:
    """Submit one already-authorized SCC dispatch intent to the trusted CAYU route."""
    endpoint = os.environ.get("CAYU_SCC_DISPATCH_URL", "").strip()
    token = os.environ.get("CAYU_SCC_DISPATCH_TOKEN", "").strip()
    if not endpoint or not token:
        raise RuntimeUnavailableError("CAYU dispatch adapter is not configured")
    parsed = urlsplit(endpoint)
    loopback = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    allow_http = (
        os.environ.get("CAYU_SCC_DISPATCH_ALLOW_HTTP_INTERNAL", "").strip().lower()
        == "true"
    )
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValidationError("CAYU dispatch URL must be an absolute HTTP(S) URL")
    if parsed.scheme == "http" and not (loopback or allow_http):
        raise ValidationError(
            "Remote CAYU dispatch requires HTTPS or explicit internal HTTP opt-in"
        )
    try:
        timeout = float(os.environ.get("CAYU_SCC_DISPATCH_TIMEOUT_SECONDS", "10"))
    except ValueError:
        raise ValidationError("CAYU dispatch timeout must be numeric") from None
    if timeout <= 0:
        raise ValidationError("CAYU dispatch timeout must be positive")
    request = Request(
        endpoint,
        data=json.dumps(
            payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode("utf-8"),
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
            **({"traceparent": traceparent} if traceparent is not None else {}),
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            status = getattr(response, "status", 200)
            raw = response.read()
    except HTTPError as exc:
        # Detailed upstream responses are exposed only in isolated development
        # E2E runs. Production retains non-disclosing errors.
        detail = ""
        if os.environ.get("SCC_CAYU_DEBUG_DISPATCH_ERRORS", "").strip().lower() == "true":
            try:
                upstream = json.loads(exc.read().decode("utf-8"))
                if isinstance(upstream, dict):
                    value = upstream.get("detail")
                    if isinstance(value, str):
                        detail = f": {value[:512]}"
                    elif isinstance(upstream.get("error"), str):
                        detail = f": {upstream['error'][:512]}"
            except (UnicodeDecodeError, json.JSONDecodeError, OSError):
                pass
        if exc.code == 409:
            raise ConflictError(
                "CAYU rejected dispatch due to an intent conflict" + detail
            ) from None
        raise RuntimeUnavailableError(
            f"CAYU dispatch adapter returned HTTP {exc.code}" + detail
        ) from None
    except (URLError, TimeoutError, OSError):
        raise RuntimeUnavailableError(
            "CAYU dispatch adapter is unavailable; intent must be reconciled"
        ) from None
    if status < 200 or status >= 300:
        raise RuntimeUnavailableError(f"CAYU dispatch adapter returned HTTP {status}")
    try:
        result = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeUnavailableError("CAYU dispatch adapter returned invalid JSON") from None
    if not isinstance(result, dict):
        raise RuntimeUnavailableError("CAYU dispatch adapter response must be an object")
    return result


def _route(service: SCCService, director: ProjectDirectorStore, method: str, path: str,
           query: dict[str, list[str]], body: dict[str, Any],
           *, principal: AuthenticatedPrincipal | None = None,
           traceparent: str | None = None):
    if method == "POST" and path.startswith("/v1/execution-dispatch-intents/") and path.endswith("/dispatch"):
        if not isinstance(principal, AuthenticatedPrincipal):
            raise AuthorizationError("trusted execution principal is required")
        if _EXECUTION_DISPATCH_PERMISSION not in principal.permissions:
            raise AuthorizationError("principal lacks execution dispatch permission")
        parts = path.strip("/").split("/")
        if len(parts) != 4 or parts[0:2] != ["v1", "execution-dispatch-intents"]:
            raise NotFoundError("Dispatch intent not found")
        intent_id = parts[2]
        required_fields = {
            "project_id", "plan_id", "scc_task_id", "request_id",
            "authorization_ref", "request_digest", "idea", "context",
        }
        optional_fields = {
            "snapshot_id", "snapshot_digest_sha256", "authorized_workstream_ids",
        }
        if (
            not intent_id
            or not required_fields.issubset(body)
            or set(body) - required_fields - optional_fields
        ):
            raise ValidationError("dispatch payload has missing or unsupported fields")

        from .execution_governance import ExecutionGovernanceStore, opportunity_request_digest
        governance = ExecutionGovernanceStore(service.store.database)
        intent = governance.get_intent(intent_id)
        authorization = governance.get_authorization(intent.authorization_id)

        if (
            body.get("authorization_ref") != authorization.authorization_id
            or body.get("project_id") != intent.project_id
            or body.get("plan_id") != intent.plan_id
            or body.get("scc_task_id") != intent.task_id
            or body.get("request_digest") != intent.request_digest
        ):
            raise AuthorizationError("Dispatch payload does not match the authorized intent")
        if intent.snapshot_id:
            expected_workstreams = list(intent.authorized_workstream_ids)
            if (
                body.get("snapshot_id") != intent.snapshot_id
                or body.get("snapshot_digest_sha256") != intent.approved_snapshot_digest
                or body.get("authorized_workstream_ids") != expected_workstreams
                or authorization.snapshot_id != intent.snapshot_id
                or authorization.snapshot_digest_sha256 != intent.approved_snapshot_digest
                or authorization.authorized_workstream_ids != intent.authorized_workstream_ids
            ):
                raise AuthorizationError("Dispatch Snapshot or workstream scope does not match SCC authorization")
        elif set(body) & optional_fields:
            raise AuthorizationError("Dispatch supplied a Snapshot scope absent from its SCC authorization")

        if authorization.decision != "ALLOW" or authorization.revoked_at is not None:
            raise AuthorizationError("Execution authorization is not active")
        try:
            expiry = datetime.fromisoformat(
                authorization.expires_at.replace("Z", "+00:00")
            )
        except (AttributeError, TypeError, ValueError):
            raise AuthorizationError("Execution authorization expiry is invalid") from None
        if expiry.tzinfo is None or expiry.astimezone(timezone.utc) <= datetime.now(timezone.utc):
            raise AuthorizationError("Execution authorization has expired")

        try:
            computed_digest = opportunity_request_digest(
                project_id=body["project_id"],
                plan_id=body["plan_id"],
                scc_task_id=body["scc_task_id"],
                request_id=body["request_id"],
                idea=body["idea"],
                context=body.get("context"),
            )
        except (TypeError, ValueError, ValidationError):
            raise ValidationError("Opportunity dispatch payload is invalid") from None
        if computed_digest != intent.request_digest:
            raise AuthorizationError("Opportunity request digest does not match authorization")

        from .budget_ledger import BudgetLedger
        budget = BudgetLedger(service.store.database)
        reserved_tokens = authorization.limits.get("max_tokens")
        reserved_cost = authorization.limits.get("max_cost_microunits")
        if reserved_tokens is None and reserved_cost is None:
            raise AuthorizationError(
                "SCC authorization must include a token or cost ceiling before dispatch"
            )
        budget.reserve(
            intent_id,
            reserved_tokens=reserved_tokens,
            reserved_cost_microunits=reserved_cost,
        )

        # CAYU owns the fenced submission lifecycle. SCC atomically persists
        # the operation and its existing dispatch link in one SQLite transaction.
        payload = dict(body)
        payload["dispatch_intent_ref"] = intent_id
        payload["authorization_id"] = authorization.authorization_id
        payload["authorization_request_digest"] = authorization.request_digest
        if intent.snapshot_id:
            from .project_context_snapshot_store import ProjectContextSnapshotStore
            payload["project_context_snapshot"] = ProjectContextSnapshotStore(
                service.store.database
            ).get(
                snapshot_id=intent.snapshot_id,
                project_id=intent.project_id,
                principal_id=authorization.principal_id,
            )
        operation_request = OperationRequest(
            operation_id=new_id("op"),
            idempotency_key=intent.idempotency_key,
            project_id=intent.project_id,
            task_id=intent.task_id,
            actor_id=principal.principal_id,
            action="opportunity.evaluate",
            payload=payload,
            payload_digest=service.store.digest_payload({
                "project_id": intent.project_id,
                "task_id": intent.task_id,
                "actor_id": principal.principal_id,
                "action": "opportunity.evaluate",
                "payload": payload,
            }),
            created_at="",
        )
        operation, _created = service.store.create_governed_operation(
            operation_request,
            intent_id=intent_id,
            request_digest=intent.request_digest,
        )
        if traceparent is not None:
            governance.capture_trace_context(intent_id, traceparent)

        try:
            # CAYU's native operation_id is the dispatch intent ID. Replaying this
            # exact request is safe only because CAYU verifies its durable creation
            # receipt and rejects a payload conflict.
            # Preserve the legacy adapter call when no inbound trace context exists.
            # This keeps injected transports/adapters compatible and avoids emitting
            # an empty propagation field; validated W3C context is forwarded only
            # when present at the authenticated SCC boundary.
            result = (
                _submit_to_cayu(payload)
                if traceparent is None
                else _submit_to_cayu(payload, traceparent=traceparent)
            )
            if result.get("dispatch_intent_ref") != intent_id:
                raise RuntimeUnavailableError("CAYU returned a mismatched dispatch intent")
            if not isinstance(result.get("task_id"), str) or not result["task_id"].strip():
                raise RuntimeUnavailableError("CAYU returned no runtime task identity")
            if result.get("status") != "SUBMITTED":
                raise RuntimeUnavailableError("CAYU did not confirm task submission")
            persisted = governance.get_intent(intent_id)
            if (
                persisted.runtime_name != "cayu"
                or persisted.runtime_execution_id != result["task_id"]
                or persisted.state not in {"SUBMITTED", "SUCCEEDED"}
            ):
                raise RuntimeUnavailableError(
                    "CAYU response is not backed by the exact SCC runtime submission record"
                )
        except Exception:
            current = service.store.get_operation(operation.operation_id)
            if current.status != OperationStatus.UNKNOWN:
                service.store.transition_operation(
                    operation.operation_id,
                    OperationStatus.UNKNOWN,
                    error_code="CAYU_SUBMISSION_OUTCOME_UNCERTAIN",
                )
            raise

        service.store.transition_operation(
            operation.operation_id,
            OperationStatus.QUEUED,
            runtime_name="cayu",
            runtime_execution_id=result["task_id"],
        )
        return result, "202 Accepted"

    if method == "GET" and path.startswith("/v1/execution-authorizations/"):
        parts = path.strip("/").split("/")
        if len(parts) == 3 and parts[2]:
            from .execution_governance import ExecutionGovernanceStore
            governance = ExecutionGovernanceStore(service.store.database)
            authorization = governance.get_authorization(parts[2])
            # Minimal verification projection; do not expose principal or revocation text.
            return {
                "authorization_id": authorization.authorization_id,
                "project_id": authorization.project_id,
                "plan_id": authorization.plan_id,
                "task_id": authorization.task_id,
                "decision": authorization.decision,
                "policy_version": authorization.policy_version,
                "limits": authorization.limits,
                "request_digest": authorization.request_digest,
                "snapshot_id": authorization.snapshot_id,
                "snapshot_digest_sha256": authorization.snapshot_digest_sha256,
                "authorized_workstream_ids": list(authorization.authorized_workstream_ids),
                "decided_at": authorization.decided_at,
                "expires_at": authorization.expires_at,
                "revoked_at": authorization.revoked_at,
            }, "200 OK"

    if method == "GET" and path.startswith("/v1/execution-dispatch-intents/") and path.endswith("/trace-context"):
        if not isinstance(principal, AuthenticatedPrincipal):
            raise AuthorizationError("trusted workload principal is required")
        if _EXECUTION_WORKER_PERMISSION not in principal.permissions:
            raise AuthorizationError("principal lacks execution worker permission")
        parts = path.strip("/").split("/")
        if len(parts) != 4 or parts[3] != "trace-context" or not parts[2]:
            raise NotFoundError("Dispatch intent trace context not found")
        from .execution_governance import ExecutionGovernanceStore
        traceparent_value = ExecutionGovernanceStore(
            service.store.database
        ).get_trace_context(parts[2])
        return {"intent_id": parts[2], "traceparent": traceparent_value}, "200 OK"

    if method == "GET" and path.startswith("/v1/execution-dispatch-intents/"):
        parts = path.strip("/").split("/")
        if len(parts) == 3 and parts[2]:
            from .execution_governance import ExecutionGovernanceStore
            governance = ExecutionGovernanceStore(service.store.database)
            intent = governance.get_intent(parts[2])
            return {
                "intent_id": intent.intent_id,
                "authorization_id": intent.authorization_id,
                "project_id": intent.project_id,
                "plan_id": intent.plan_id,
                "task_id": intent.task_id,
                "idempotency_key": intent.idempotency_key,
                "request_digest": intent.request_digest,
                "approved_snapshot_digest": intent.approved_snapshot_digest,
                "snapshot_id": intent.snapshot_id,
                "authorized_workstream_ids": list(intent.authorized_workstream_ids),
                "state": intent.state,
                "fencing_token": intent.fencing_token,
                "attempt_number": intent.attempt_number,
                "runtime_name": intent.runtime_name,
                "runtime_execution_id": intent.runtime_execution_id,
                "submission_worker_id": intent.submission_worker_id,
                "updated_at": intent.updated_at,
            }, "200 OK"

    if path.startswith("/v1/execution-dispatch-intents/"):
        parts = path.strip("/").split("/")
        if len(parts) == 4 and parts[0:2] == ["v1", "execution-dispatch-intents"]:
            from .execution_governance import ExecutionGovernanceStore
            governance = ExecutionGovernanceStore(service.store.database)
            intent_id, action = parts[2], parts[3]
            if not intent_id:
                raise ValidationError("intent_id is required")
            if method == "POST" and action == "reconcile":
                if not isinstance(principal, AuthenticatedPrincipal):
                    raise AuthorizationError("trusted execution principal is required")
                if set(body):
                    raise ValidationError("reconcile accepts no request body fields")
                from .budget_ledger import BudgetLedger
                from .opportunity_reconciliation import (
                    PersistedSnapshotResolver,
                    SCCOpportunityReconciliationAdapter,
                )
                from .runtime import CayuOpportunityHTTPTransport

                base_url = os.environ.get("CAYU_SCC_READBACK_BASE_URL", "").strip()
                token = os.environ.get("CAYU_SCC_DISPATCH_TOKEN", "").strip()
                if not base_url or not token:
                    raise RuntimeUnavailableError("CAYU opportunity readback is not configured")
                try:
                    timeout = float(os.environ.get("CAYU_SCC_READBACK_TIMEOUT_SECONDS", "15"))
                except ValueError:
                    raise ValidationError("CAYU readback timeout must be numeric") from None
                transport = CayuOpportunityHTTPTransport(
                    base_url=base_url,
                    bearer_token=token,
                    timeout_seconds=timeout,
                    allow_insecure_internal_http=(
                        os.environ.get("CAYU_SCC_READBACK_ALLOW_HTTP_INTERNAL", "").strip().lower()
                        == "true"
                    ),
                )
                adapter = SCCOpportunityReconciliationAdapter(
                    runtime=transport,
                    governance=governance,
                    budget=BudgetLedger(service.store.database),
                    worker_id=f"scc-reconciler:{principal.principal_id}",
                    snapshot_resolver=PersistedSnapshotResolver(service.store.database),
                )
                return adapter.reconcile(intent_id), "200 OK"
            worker_id = None
            if method == "POST" and action in {"claim", "claim-submission-recovery", "submission-started", "runtime-submission"}:
                if not isinstance(principal, AuthenticatedPrincipal):
                    raise AuthorizationError("trusted workload principal is required")
                if _EXECUTION_WORKER_PERMISSION not in principal.permissions:
                    raise AuthorizationError("principal lacks execution worker permission")
                # Worker identity is derived only from the verified workload token.
                # It is never accepted from request JSON.
                worker_id = "workload:" + hashlib.sha256(
                    (principal.issuer + chr(0) + principal.principal_id).encode("utf-8")
                ).hexdigest()
            if method == "POST" and action in {"claim", "claim-submission-recovery"}:
                if set(body) != {"lease_seconds"}:
                    raise ValidationError(f"{action} requires lease_seconds only")
                if action == "claim":
                    intent = governance.claim_intent(
                        intent_id, worker_id=worker_id,
                        lease_seconds=body["lease_seconds"],
                    )
                else:
                    intent = governance.claim_submission_recovery(
                        intent_id, worker_id=worker_id,
                        lease_seconds=body["lease_seconds"],
                    )
            elif method == "POST" and action == "submission-started":
                if set(body) != {"fencing_token"}:
                    raise ValidationError("submission-started requires fencing_token only")
                intent = governance.mark_submission_started(
                    intent_id, worker_id=worker_id,
                    fencing_token=body["fencing_token"],
                )
            elif method == "POST" and action == "runtime-submission":
                required = {"fencing_token", "runtime_name", "runtime_execution_id", "status"}
                if set(body) != required:
                    raise ValidationError(
                        "runtime-submission requires fencing_token, runtime_name, "
                        "runtime_execution_id and status only"
                    )
                intent = governance.record_runtime_submission(
                    intent_id,
                    worker_id=worker_id,
                    fencing_token=body["fencing_token"],
                    runtime_name=body["runtime_name"],
                    runtime_execution_id=body["runtime_execution_id"],
                    status=body["status"],
                )
            else:
                intent = None
            if intent is not None:
                return {
                    "intent_id": intent.intent_id,
                    "authorization_id": intent.authorization_id,
                    "project_id": intent.project_id,
                    "plan_id": intent.plan_id,
                    "task_id": intent.task_id,
                    "idempotency_key": intent.idempotency_key,
                    "request_digest": intent.request_digest,
                    "state": intent.state,
                    "claim_owner": intent.claim_owner,
                    "claim_expires_at": intent.claim_expires_at,
                    "fencing_token": intent.fencing_token,
                    "attempt_number": intent.attempt_number,
                    "runtime_name": intent.runtime_name,
                    "runtime_execution_id": intent.runtime_execution_id,
                    "updated_at": intent.updated_at,
                }, "200 OK"

    # Project Director read models: WBS, Kanban, dependency network, resources and risks.
    if path.startswith("/v1/plan-revisions/"):
        from .project_control_views import ProjectControlViewService
        views = ProjectControlViewService(service.store.database)
        parts = path.strip("/").split("/")
        if len(parts) == 4 and parts[0:2] == ["v1", "plan-revisions"]:
            plan_id, view_name = parts[2], parts[3]
            if method == "GET" and view_name == "wbs":
                return views.wbs(plan_id), "200 OK"
            if method == "POST" and view_name == "wbs":
                raw_entries = body.get("entries")
                if not isinstance(raw_entries, list):
                    raise ValidationError("entries must be a JSON array")
                return views.define_wbs(plan_id, tuple(raw_entries)), "201 Created"
            if method == "GET" and view_name == "kanban":
                return views.kanban(plan_id), "200 OK"
            if method == "GET" and view_name in {"dependencies", "dependency-network"}:
                return views.dependency_network(plan_id), "200 OK"

    if path.startswith("/v1/projects/"):
        from .project_control_views import ProjectControlViewService
        parts = path.strip("/").split("/")
        if len(parts) == 4 and parts[0:2] == ["v1", "projects"]:
            project_id, view_name = parts[2], parts[3]
            views = ProjectControlViewService(service.store.database)
            if method == "GET" and view_name == "resources":
                return views.resource_capacity(project_id, query.get("plan_id", [None])[0]), "200 OK"
            if method == "GET" and view_name == "risks":
                return views.risk_register(project_id, query.get("plan_id", [None])[0]), "200 OK"
            if method == "GET" and view_name in {"dashboard", "executive-dashboard"}:
                return views.executive_dashboard(project_id), "200 OK"

    if method == "GET" and path.startswith("/v1/plan-revisions/"):
        parts = path.strip("/").split("/")
        if len(parts) == 4 and parts[0:2] == ["v1", "plan-revisions"] and parts[3] == "engines":
            from .project_director_engines import ProjectDirectorEngines
            engines = ProjectDirectorEngines(service.store.database, store=service.store)
            return engines.inspect_plan(
                parts[2],
                token_warning_threshold=_int_query(query, "token_warning_threshold", 100000),
            ), "200 OK"

    if method == "GET" and path.startswith("/v1/plan-revisions/"):
        from .project_recommendations import ProjectRecommendationEngine
        parts = path.strip("/").split("/")
        if len(parts) == 4 and parts[0:2] == ["v1", "plan-revisions"] and parts[3] == "recommendations":
            from .project_director import ProjectDirectorStore
            from .project_director_records import ProjectDirectorRecordStore
            from .project_schedule import ProjectScheduleStore
            from .specialist_assignments import SpecialistAssignmentStore
            engine = ProjectRecommendationEngine(
                director=ProjectDirectorStore(service.store.database),
                store=service.store,
                assignments=SpecialistAssignmentStore(service.store.database),
                schedules=ProjectScheduleStore(service.store.database),
                records=ProjectDirectorRecordStore(service.store.database),
            )
            return engine.analyze(
                parts[2],
                token_warning_threshold=_int_query(query, "token_warning_threshold", 100000),
            ), "200 OK"


    # Route evaluation and governance decisions (SQLite-backed SCC records).
    if method == "POST" and path == "/v1/route-decisions":
        from .route_evaluation import RouteEvaluationStore
        store = RouteEvaluationStore(service.store.database)
        decision = store.record_route_decision(
            project_id=str(body.get("project_id", "")),
            route=str(body.get("route", "")),
            justification=str(body.get("justification", "")),
            evidence_ref=body.get("evidence_ref"),
        )
        return {"decision_id": decision.decision_id, "route": decision.route}, "201 Created"

    if method == "GET" and path.startswith("/v1/route-decisions/"):
        parts = path.strip("/").split("/")
        if len(parts) == 3:
            from .route_evaluation import RouteEvaluationStore
            decision = RouteEvaluationStore(service.store.database).latest_route_decision(parts[2])
            if decision is None:
                return {"error": "not_found"}, "404 Not Found"
            return {
                "decision_id": decision.decision_id, "project_id": decision.project_id,
                "route": decision.route, "justification": decision.justification,
                "evidence_ref": decision.evidence_ref, "created_at": decision.created_at,
            }, "200 OK"

    if method == "POST" and path == "/v1/discovery-reports":
        from .route_evaluation import RouteEvaluationStore
        report = RouteEvaluationStore(service.store.database).record_discovery(
            project_id=str(body.get("project_id", "")),
            problem=str(body.get("problem", "")), users=str(body.get("users", "")),
            market=str(body.get("market", "")), sources=str(body.get("sources", "")),
            alternatives=str(body.get("alternatives", "")),
        )
        return {"report_id": report.report_id}, "201 Created"

    if method == "GET" and path.startswith("/v1/discovery-reports/"):
        parts = path.strip("/").split("/")
        if len(parts) == 3:
            from .route_evaluation import RouteEvaluationStore
            report = RouteEvaluationStore(service.store.database).latest_discovery(parts[2])
            if report is None:
                return {"error": "not_found"}, "404 Not Found"
            return {
                "report_id": report.report_id, "project_id": report.project_id,
                "problem": report.problem, "users": report.users, "market": report.market,
                "sources": report.sources, "alternatives": report.alternatives,
                "created_at": report.created_at,
            }, "200 OK"

    if method == "POST" and path == "/v1/prefactibility-reports":
        from .route_evaluation import RouteEvaluationStore
        report = RouteEvaluationStore(service.store.database).record_prefactibility(
            project_id=str(body.get("project_id", "")),
            commercial=str(body.get("commercial", "")), technical=str(body.get("technical", "")),
            financial=str(body.get("financial", "")), legal=str(body.get("legal", "")),
            operational=str(body.get("operational", "")), verdict=str(body.get("verdict", "")),
        )
        return {"report_id": report.report_id, "verdict": report.verdict}, "201 Created"

    if method == "GET" and path.startswith("/v1/prefactibility-reports/"):
        parts = path.strip("/").split("/")
        if len(parts) == 3:
            from .route_evaluation import RouteEvaluationStore
            report = RouteEvaluationStore(service.store.database).latest_prefactibility(parts[2])
            if report is None:
                return {"error": "not_found"}, "404 Not Found"
            return {
                "report_id": report.report_id, "project_id": report.project_id,
                "commercial": report.commercial, "technical": report.technical,
                "financial": report.financial, "legal": report.legal,
                "operational": report.operational, "verdict": report.verdict,
                "created_at": report.created_at,
            }, "200 OK"

    if method == "POST" and path == "/v1/feasibility-reports":
        from .route_evaluation import RouteEvaluationStore
        report = RouteEvaluationStore(service.store.database).record_feasibility(
            project_id=str(body.get("project_id", "")),
            scenarios=str(body.get("scenarios", "")), costs=str(body.get("costs", "")),
            resources=str(body.get("resources", "")), risks=str(body.get("risks", "")),
            sensitivity=str(body.get("sensitivity", "")), verdict=str(body.get("verdict", "")),
        )
        return {"report_id": report.report_id, "verdict": report.verdict}, "201 Created"

    if method == "GET" and path.startswith("/v1/feasibility-reports/"):
        parts = path.strip("/").split("/")
        if len(parts) == 3:
            from .route_evaluation import RouteEvaluationStore
            report = RouteEvaluationStore(service.store.database).latest_feasibility(parts[2])
            if report is None:
                return {"error": "not_found"}, "404 Not Found"
            return {
                "report_id": report.report_id, "project_id": report.project_id,
                "scenarios": report.scenarios, "costs": report.costs,
                "resources": report.resources, "risks": report.risks,
                "sensitivity": report.sensitivity, "verdict": report.verdict,
                "created_at": report.created_at,
            }, "200 OK"

    if method == "POST" and path == "/v1/qcid-verdicts":
        from .governance_decisions import GovernanceDecisionsStore
        verdict = GovernanceDecisionsStore(service.store.database).record_qcid_verdict(
            project_id=str(body.get("project_id", "")),
            quality_score=body.get("quality_score", 0),
            compliance_score=body.get("compliance_score", 0),
            evidence_score=body.get("evidence_score", 0),
            verdict=str(body.get("verdict", "")), issues=str(body.get("issues", "")),
        )
        return {"verdict_id": verdict.verdict_id, "verdict": verdict.verdict}, "201 Created"

    if method == "GET" and path.startswith("/v1/qcid-verdicts/"):
        parts = path.strip("/").split("/")
        if len(parts) == 3:
            from .governance_decisions import GovernanceDecisionsStore
            verdict = GovernanceDecisionsStore(service.store.database).latest_qcid_verdict(parts[2])
            if verdict is None:
                return {"error": "not_found"}, "404 Not Found"
            return {
                "verdict_id": verdict.verdict_id, "project_id": verdict.project_id,
                "quality_score": verdict.quality_score, "compliance_score": verdict.compliance_score,
                "evidence_score": verdict.evidence_score, "verdict": verdict.verdict,
                "issues": verdict.issues, "created_at": verdict.created_at,
            }, "200 OK"

    if method == "POST" and path == "/v1/human-decisions":
        from .governance_decisions import GovernanceDecisionsStore
        decision = GovernanceDecisionsStore(service.store.database).record_human_decision(
            project_id=str(body.get("project_id", "")),
            decision=str(body.get("decision", "")), rationale=str(body.get("rationale", "")),
            signed_by=str(body.get("signed_by", "")),
        )
        return {"decision_id": decision.decision_id, "decision": decision.decision}, "201 Created"

    if method == "GET" and path.startswith("/v1/human-decisions/"):
        parts = path.strip("/").split("/")
        if len(parts) == 3:
            from .governance_decisions import GovernanceDecisionsStore
            decision = GovernanceDecisionsStore(service.store.database).latest_human_decision(parts[2])
            if decision is None:
                return {"error": "not_found"}, "404 Not Found"
            return {
                "decision_id": decision.decision_id, "project_id": decision.project_id,
                "decision": decision.decision, "rationale": decision.rationale,
                "signed_by": decision.signed_by, "signed_at": decision.signed_at,
                "created_at": decision.created_at,
            }, "200 OK"

    if method == "POST" and path == "/v1/replanifications":
        from .governance_decisions import GovernanceDecisionsStore
        replan = GovernanceDecisionsStore(service.store.database).record_replanification(
            project_id=str(body.get("project_id", "")),
            previous_decision_id=body.get("previous_decision_id"),
            reason=str(body.get("reason", "")), new_route=str(body.get("new_route", "")),
        )
        return {"replanification_id": replan.replanification_id, "new_route": replan.new_route}, "201 Created"

    if method == "GET" and path.startswith("/v1/replanifications/"):
        parts = path.strip("/").split("/")
        if len(parts) == 3:
            from .governance_decisions import GovernanceDecisionsStore
            replan = GovernanceDecisionsStore(service.store.database).latest_replanification(parts[2])
            if replan is None:
                return {"error": "not_found"}, "404 Not Found"
            return {
                "replanification_id": replan.replanification_id, "project_id": replan.project_id,
                "previous_decision_id": replan.previous_decision_id, "reason": replan.reason,
                "new_route": replan.new_route, "created_at": replan.created_at,
            }, "200 OK"

    if method == "GET" and path == "/health":
        return {"status": "ok", "service": "scc"}, "200 OK"

    if method == "GET" and path.startswith("/v1/projects/"):
        parts = path.strip("/").split("/")
        if (
            len(parts) == 4
            and parts[0] == "v1"
            and parts[1] == "projects"
            and parts[3] == "contradictions"
        ):
            from .project_memory_contradiction_review import (
                ProjectMemoryContradictionReviewQueue,
            )
            project_id = parts[2]
            status_values = query.get("status")
            status = status_values[0] if status_values else None
            queue = ProjectMemoryContradictionReviewQueue(service.store.database)
            total = queue.count_cases(project_id=project_id, status=status)
            limit = _int_query(query, "limit", 50)
            offset = _int_query(query, "offset", 0)
            items = queue.list_cases(
                project_id=project_id, status=status, limit=limit, offset=offset,
            )
            return {
                "project_id": project_id,
                "items": items,
                "pagination": {
                    "limit": limit, "offset": offset, "total": total,
                    "has_more": offset + len(items) < total,
                },
            }, "200 OK"
        if (
            len(parts) == 6
            and parts[0] == "v1"
            and parts[1] == "projects"
            and parts[3] == "contradictions"
            and parts[5] == "dossier"
        ):
            from .project_memory_contradiction_dossier import (
                ProjectMemoryContradictionDossier,
            )
            dossier = ProjectMemoryContradictionDossier(
                service.store.database
            ).get_dossier(project_id=parts[2], case_id=parts[4])
            return dossier, "200 OK"

    if method == "POST" and path == "/v1/projects":
        project = service.create_project(
            str(body.get("name", "")), str(body.get("description", ""))
        )
        return project, "201 Created"

    if method == "GET" and path == "/v1/projects":
        return service.store.list_projects(
            limit=_int_query(query, "limit", 100),
            offset=_int_query(query, "offset", 0),
        ), "200 OK"


    if method == "POST" and path == "/v1/objectives":
        return director.create_objective(
            str(body.get("project_id", "")), str(body.get("title", "")),
            str(body.get("description", "")),
        ), "201 Created"

    if method == "GET" and path == "/v1/objectives":
        project_id = query.get("project_id", [None])[0]
        if not project_id:
            raise ValidationError("project_id query parameter is required")
        return director.list_objectives(
            project_id, limit=_int_query(query, "limit", 100),
            offset=_int_query(query, "offset", 0),
        ), "200 OK"

    if method == "GET" and path.startswith("/v1/objectives/") and path.endswith("/plans"):
        parts = path.strip("/").split("/")
        if len(parts) == 4:
            return director.list_plan_revisions(
                parts[2], limit=_int_query(query, "limit", 100),
                offset=_int_query(query, "offset", 0),
            ), "200 OK"

    if method == "POST" and path.startswith("/v1/objectives/") and path.endswith("/plans"):
        parts = path.strip("/").split("/")
        if len(parts) == 4:
            raw_tasks = body.get("tasks")
            if not isinstance(raw_tasks, list):
                raise ValidationError("tasks must be a JSON array")
            planned = []
            for item in raw_tasks:
                if not isinstance(item, dict):
                    raise ValidationError("each task entry must be an object")
                dependencies = item.get("depends_on", [])
                if not isinstance(dependencies, list) or not all(
                    isinstance(value, str) for value in dependencies
                ):
                    raise ValidationError("depends_on must be an array of task IDs")
                planned.append(PlannedTask(
                    task_id=str(item.get("task_id", "")),
                    depends_on=tuple(dependencies),
                    priority=int(item.get("priority", 50)),
                ))
            request_id = body.get("request_id")
            if request_id is not None and (
                not isinstance(request_id, str) or not request_id.strip()
                or len(request_id) > 128
            ):
                raise ValidationError("request_id must contain 1..128 characters when supplied")
            return director.create_plan_revision(
                parts[2], planned, request_id=request_id,
            ), "201 Created"

    if method == "GET" and path.startswith("/v1/plan-revisions/"):
        parts = path.strip("/").split("/")
        if len(parts) == 4 and parts[3] == "tasks":
            return director.get_plan_tasks(parts[2]), "200 OK"
        if len(parts) == 2:
            return director.get_plan_revision(parts[1]), "200 OK"

    if method == "POST" and path.startswith("/v1/plan-revisions/") and path.endswith("/publish"):
        parts = path.strip("/").split("/")
        if len(parts) == 4 and parts[1] == "plan-revisions" and parts[3] == "publish":
            return director.publish_plan_revision(parts[2]), "200 OK"

    if method == "POST" and path == "/v1/tasks":
        task = service.create_task(
            project_id=str(body.get("project_id", "")),
            title=str(body.get("title", "")),
            description=str(body.get("description", "")),
            priority=int(body.get("priority", 50)),
        )
        return task, "201 Created"

    if method == "GET" and path == "/v1/tasks":
        raw_status = query.get("status", [None])[0]
        status = None if raw_status is None else TaskStatus(raw_status)
        return service.store.list_tasks(
            project_id=query.get("project_id", [None])[0],
            status=status,
            limit=_int_query(query, "limit", 100),
            offset=_int_query(query, "offset", 0),
        ), "200 OK"

    if method == "GET" and path == "/v1/operations":
        raw_status = query.get("status", [None])[0]
        status = None if raw_status is None else OperationStatus(raw_status)
        return service.store.list_operations(
            project_id=query.get("project_id", [None])[0],
            task_id=query.get("task_id", [None])[0],
            status=status,
            limit=_int_query(query, "limit", 100),
            offset=_int_query(query, "offset", 0),
        ), "200 OK"

    if method == "POST" and path == "/v1/operations/dispatch":
        if not isinstance(principal, AuthenticatedPrincipal):
            raise AuthorizationError("trusted execution principal is required")
        required = ("project_id", "plan_id", "task_id", "action", "idempotency_key")
        missing = [key for key in required if not body.get(key)]
        if missing:
            raise ValidationError(f"Missing required fields: {', '.join(missing)}")
        payload = body.get("payload", {})
        if not isinstance(payload, dict):
            raise ValidationError("payload must be a JSON object")
        operation = service.dispatch(
            project_id=body["project_id"],
            plan_id=body["plan_id"],
            task_id=body["task_id"],
            principal_id=principal.principal_id,
            action=body["action"],
            payload=payload,
            idempotency_key=body["idempotency_key"],
        )
        return operation, "202 Accepted"

    return {"error": "not_found"}, "404 Not Found"


def _respond(start_response: Callable, status: str, payload: Any):
    encoded = json.dumps(
        payload, default=_json_default, ensure_ascii=False,
        sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    start_response(status, [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(encoded))),
        ("Cache-Control", "no-store"),
    ])
    return [encoded]
