"""THE AGENT'S OWN. The Agent's HTTP API, which `cayu serve` serves under /app
([tool.cayu.serve] routers in pyproject.toml), next to Cayu's API at /api and its Developer
dashboard at /cayu/. The web app at / (web/, [tool.cayu.serve] ui) calls only these routes.

- /app/whoami, /app/settings, /app/overview, /app/task-runs and /app/inbox: the routes every
  Agent's web app reads (integrations/http/generated/), given who this Agent's people are
  (`person` below), its overview metrics (`overview_metrics.py`) and the settings it reads
  from its environment (`fixed_settings.py`).
- /app/knowledge: what the Agent knows, for the web app's Knowledge area
  (integrations/http/generated/knowledge.py). Every operator reads it; `admin` and
  `developer` correct it and have it forgotten.
- The Agent's own routes go on `router` below, behind the same sign-in.

Its people are its operators, who sign in as they do to the Developer dashboard: under
`cayu serve --dev` the person running it, on a loopback address only; deployed, through the
auth target `[tool.cayu.serve].auth` names, so Cayu Cloud's operators come with their Cloud
roles (`cayu.server.operator_sign_in`).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from opentelemetry import context as otel_context, propagate

from cayu import CayuApp
from cayu.server.app_errors import AppErrorRoute
from cayu.server.operator_sign_in import operator_person_dependency, operator_roles
from cayu.sessions import EventQuery, EventQueryResultTooLarge, SessionQuery
from configuration.settings import configured_cloud_application
from integrations.http.fixed_settings import fixed_settings
from integrations.http.generated import Person, build_generated_router
from integrations.http.generated.knowledge import operator_knowledge
from integrations.http.generated.knowledge import router as knowledge_router
from integrations.http.specification_engineering import (
    handle_scc_design_package_publication,
    handle_scc_specification_engineering,
    handle_scc_specification_verification_execution,
)
from integrations.http.generated.task_runs import operator_tasks
from integrations.http.overview_metrics import overview_metrics
from knowledge.retrieval import KNOWLEDGE_NAMESPACE, build_knowledge_scope
from opc_agents.scc_dispatch import SCCDispatchClient, SCCDispatchAPIError
from opc_agents.telemetry.metrics import get_content_type, get_metrics
from operations.opportunity_dispatch import (
    SCCDispatchSubmissionError,
    submit_opportunity_evaluation,
)

# The agent the web app's Inbox and Overview are about.
AGENT_NAME = "cayu-app"
# The Agent's application in Cayu Cloud when Cloud doesn't say (CAYU_CLOUD_APPLICATION_ID):
# the slug `cayu cloud init` makes from the project's name.
CLOUD_APPLICATION = "cayu-app"


def build_router(app: CayuApp, *, development: bool, auth: Any = None) -> APIRouter:
    """The routes under /app. `auth` is the auth dependency `cayu serve` resolved (`--auth`
    over `[tool.cayu.serve].auth`), or None under `cayu serve --dev`."""

    # Cayu Cloud's roles, as far as `auth` lets them use the Developer dashboard: every
    # operator reads and decides what waits for a person, admins and developers change
    # things, and under OPERATOR_ONLY_AUTH a `member` is the application's own user, not an
    # operator. With a protected review policy, approvals are decided where the review is
    # shown, on the Developer dashboard, so nobody decides here.
    rule = operator_roles(
        auth, person=Person, decide=() if app.human_review_purpose is not None else None
    )
    person = operator_person_dependency(auth, development=development, rule=rule)
    # Raising cayu.server.app_errors.NotFound, Forbidden, Conflict or Invalid answers 404,
    # 403, 409 or 422 with its message; see `cayu guide app-ui`.
    router = APIRouter(prefix="/app", route_class=AppErrorRoute)
    router.include_router(
        build_generated_router(
            app,
            person=person,
            application=cloud_application(),
            overview_metrics=overview_metrics,
            fixed_settings=fixed_settings,
            # Operators see every task, as on the Developer dashboard.
            read_tasks=operator_tasks,
            agent_name=AGENT_NAME,
        )
    )

    # What the Agent knows, for the web app's Knowledge area: every operator reads it, and a
    # role that may change things (`admin`, `developer`) corrects it and has it forgotten.
    scope = build_knowledge_scope()
    if scope is not None:
        router.include_router(
            knowledge_router(
                app,
                person=person,
                access=operator_knowledge(scope=scope, namespace=KNOWLEDGE_NAMESPACE),
            )
        )

    @router.post("/internal/scc/opportunity-evaluations")
    async def submit_scc_opportunity(
        payload: dict[str, Any],
        request: Request,
    ) -> dict[str, str]:
        """Machine-to-machine SCC dispatch; never exposed through operator identity."""
        expected_token = os.environ.get("CAYU_SCC_DISPATCH_TOKEN", "").strip()
        supplied = request.headers.get("authorization", "")
        if not expected_token:
            raise HTTPException(status_code=503, detail="SCC dispatch endpoint is not configured")
        if not hmac.compare_digest(supplied, f"Bearer {expected_token}"):
            raise HTTPException(status_code=401, detail="unauthorized")

        required = {
            "project_id", "plan_id", "scc_task_id", "request_id",
            "authorization_ref", "dispatch_intent_ref", "request_digest",
            "idea", "context",
        }
        authorization_metadata = {
            "authorization_id", "authorization_request_digest",
        }
        snapshot_fields = {
            "snapshot_id", "snapshot_digest_sha256", "authorized_workstream_ids",
            # SCC attaches the exact persisted Snapshot after validating the
            # approved authorization; CAYU retains it in the native task input.
            "project_context_snapshot",
        }
        supplied = set(payload)
        extra = supplied - required
        has_authorization_metadata = bool(extra & authorization_metadata)
        has_snapshot_scope = bool(extra & snapshot_fields)
        if (
            not required.issubset(supplied)
            or extra - authorization_metadata - snapshot_fields
            or (has_authorization_metadata and not authorization_metadata.issubset(extra))
            or (has_snapshot_scope and not snapshot_fields.issubset(extra))
        ):
            raise HTTPException(status_code=422, detail="invalid opportunity dispatch payload")
        try:
            client = SCCDispatchClient.from_environment()
        except (TypeError, ValueError):
            # Invalid service configuration is an availability failure, not a
            # client payload error. Do not misreport it as HTTP 422.
            raise HTTPException(
                status_code=503,
                detail="SCC dispatch client is not configured correctly",
            ) from None
        # Extract W3C context at the trusted machine HTTP boundary. This is
        # correlation metadata only; bearer/workload authentication above
        # remains the sole authorization mechanism.
        parent_context = propagate.extract(dict(request.headers))
        context_token = otel_context.attach(parent_context)
        try:
            task = await submit_opportunity_evaluation(
                app,
                request=payload,
                scc_dispatch_client=client,
                worker_id=f"cayu-scc-dispatch:{uuid4().hex}",
            )
        except SCCDispatchAPIError as exc:
            # Keep production responses opaque. The isolated multi-process E2E
            # opts in to the bounded upstream status/detail so a failed lifecycle
            # transition can be diagnosed without exposing credentials or payloads.
            detail = "SCC dispatch governance is unavailable; reconcile the intent"
            if os.environ.get("SCC_DISPATCH_DEBUG_ERRORS", "").strip().lower() == "true":
                detail = f"{detail} ({str(exc)[:512]})"
            raise HTTPException(status_code=503, detail=detail) from None
        except SCCDispatchSubmissionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from None
        except (TypeError, ValueError) as exc:
            # Keep production responses generic. The isolated E2E opts in to a
            # bounded validation detail so request-contract failures are actionable.
            detail = "invalid opportunity dispatch request"
            if os.environ.get("SCC_DISPATCH_DEBUG_ERRORS", "").strip().lower() == "true":
                detail = f"{detail}: {str(exc)[:384]}"
            raise HTTPException(status_code=422, detail=detail) from None
        finally:
            otel_context.detach(context_token)
        return {
            "task_id": task.id,
            "task_type": task.type,
            "dispatch_intent_ref": payload["dispatch_intent_ref"],
            "status": "SUBMITTED",
        }

    def _require_scc_machine_token(request: Request) -> None:
        expected_token = os.environ.get("CAYU_SCC_DISPATCH_TOKEN", "").strip()
        supplied = request.headers.get("authorization", "")
        if not expected_token or not hmac.compare_digest(
            supplied, f"Bearer {expected_token}"
        ):
            raise HTTPException(status_code=401, detail="unauthorized")

    @router.get("/internal/metrics")
    async def read_internal_metrics(request: Request) -> Response:
        """Expose bounded Prometheus metrics behind the existing SCC machine credential."""
        _require_scc_machine_token(request)
        return Response(
            content=get_metrics(),
            headers={"Content-Type": get_content_type()},
        )

    async def _load_scc_opportunity_task(task_id: str):
        if app.task_store is None:
            raise HTTPException(status_code=503, detail="CAYU task store unavailable")
        task = await app.task_store.load_task(task_id)
        if task is None or task.type != "scc.opportunity.evaluate":
            raise HTTPException(status_code=404, detail="opportunity task not found")
        if not isinstance(task.input, dict) or not isinstance(task.metadata, dict):
            raise HTTPException(status_code=409, detail="opportunity task record is invalid")
        intent_id = task.input.get("dispatch_intent_ref")
        authorization_id = task.input.get("authorization_ref")
        if (
            not isinstance(intent_id, str) or not intent_id
            or not isinstance(authorization_id, str) or not authorization_id
            or task.metadata.get("scc_dispatch_intent_id") != intent_id
            or task.metadata.get("scc_authorization_id") != authorization_id
            or task.metadata.get("scc_request_digest") != task.input.get("request_digest")
        ):
            raise HTTPException(status_code=409, detail="opportunity task governance identity mismatch")
        return task

    @router.get("/internal/scc/opportunity-evaluations/{task_id}")
    async def inspect_scc_opportunity(task_id: str, request: Request) -> dict[str, Any]:
        """Return a bounded machine-only task/result projection for SCC reconciliation."""
        _require_scc_machine_token(request)
        task = await _load_scc_opportunity_task(task_id)
        result = task.result if isinstance(task.result, dict) else None
        return {
            "id": task.id,
            "task_type": task.type,
            "status": task.status.value,
            "input": dict(task.input),
            "metadata": dict(task.metadata),
            # These values are projected from CAYU's native task record, never
            # reconstructed from the workflow payload or result.
            # CAYU clears task.worker_id when the Task completes, but SCC
            # requires a non-empty executor identity for reconciliation. Fall
            # back to result.executor_id (the worker that executed the Task).
            "worker_id": (
                getattr(task, "worker_id", None)
                or (result.get("executor_id") if isinstance(result, dict) else None)
            ),
            "claim_generation": getattr(task, "claim_generation", None),
            "lease_expires_at": (
                task.lease_expires_at.isoformat() if task.lease_expires_at else None
            ),
            "result": result,
            "created_at": task.created_at.isoformat(),
            "started_at": task.started_at.isoformat() if task.started_at else None,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
        }

    @router.get("/internal/scc/opportunity-evaluations/{task_id}/event-sessions")
    async def list_scc_opportunity_event_sessions(
        task_id: str,
        request: Request,
        cursor: str | None = None,
        limit: int = 250,
    ) -> dict[str, Any]:
        """Discover sessions owned by this task; session event cursors remain independent."""
        _require_scc_machine_token(request)
        task = await _load_scc_opportunity_task(task_id)
        if type(limit) is not int or not 1 <= limit <= 500:
            raise HTTPException(status_code=422, detail="invalid opportunity event session limit")
        if app.session_store is None:
            raise HTTPException(status_code=503, detail="CAYU session store unavailable")
        try:
            page = await app.session_store.list_sessions(
                SessionQuery(task_id=task.id, limit=limit, cursor=cursor)
            )
        except (TypeError, ValueError):
            raise HTTPException(status_code=422, detail="invalid opportunity event session cursor") from None
        return {
            "task_id": task.id,
            "sessions": [
                {
                    "session_id": session.id,
                    "status": session.status.value,
                    "updated_at": session.updated_at.isoformat(),
                }
                for session in page.sessions
            ],
            "next_cursor": page.next_cursor,
        }

    @router.get("/internal/scc/opportunity-evaluations/{task_id}/events")
    async def read_scc_opportunity_events(
        task_id: str,
        request: Request,
        session_id: str,
        after_sequence: int = 0,
        limit: int = 250,
    ) -> dict[str, Any]:
        """Read one task session's bounded event page using its own sequence cursor."""
        _require_scc_machine_token(request)
        task = await _load_scc_opportunity_task(task_id)
        if (
            not isinstance(session_id, str) or not session_id.strip()
            or type(after_sequence) is not int or after_sequence < 0
            or type(limit) is not int or not 1 <= limit <= 500
        ):
            raise HTTPException(status_code=422, detail="invalid opportunity event query")
        if app.session_store is None:
            raise HTTPException(status_code=503, detail="CAYU session store unavailable")
        try:
            records = await app.session_store.query_events_bounded(
                EventQuery(
                    task_id=task.id,
                    session_id=session_id,
                    after_sequence=after_sequence,
                    limit=limit,
                ),
                max_bytes=1_048_576,
            )
        except NotImplementedError:
            raise HTTPException(
                status_code=501, detail="CAYU session store does not support bounded event queries"
            ) from None
        except EventQueryResultTooLarge:
            raise HTTPException(
                status_code=413, detail="CAYU event page exceeds the configured byte limit"
            ) from None
        except ValueError:
            raise HTTPException(status_code=422, detail="invalid opportunity event query") from None
        return {
            "task_id": task.id,
            "session_id": session_id,
            "after_sequence": after_sequence,
            "next_after_sequence": (
                max((record.sequence for record in records), default=after_sequence)
            ),
            "events": [record.model_dump(mode="json") for record in records],
        }

    @router.get("/internal/scc/opportunity-evaluations/{task_id}/artifacts/{artifact_id}")
    async def read_scc_opportunity_artifact(
        task_id: str, artifact_id: str, request: Request
    ) -> dict[str, Any]:
        """Read back only the exact artifact bound by a completed SCC opportunity receipt."""
        _require_scc_machine_token(request)
        task = await _load_scc_opportunity_task(task_id)
        result = task.result if isinstance(task.result, dict) else None
        receipt = result.get("receipt") if isinstance(result, dict) else None
        if not isinstance(receipt, dict):
            raise HTTPException(status_code=409, detail="opportunity receipt is not available")
        if (
            receipt.get("task_id") != task.id
            or receipt.get("artifact_id") != artifact_id
            or receipt.get("artifact_store_id") is None
            or receipt.get("delivery_status") != "PUBLISHED"
            or receipt.get("project_id") != task.input.get("project_id")
            or receipt.get("plan_id") != task.input.get("plan_id")
            or receipt.get("scc_task_id") != task.input.get("scc_task_id")
            or receipt.get("request_id") != task.input.get("request_id")
            or receipt.get("authorization_ref") != task.input.get("authorization_ref")
            or receipt.get("snapshot_id") != task.input.get("snapshot_id")
            or receipt.get("snapshot_digest_sha256") != task.input.get("snapshot_digest_sha256")
            or result.get("authorization_id") != task.input.get("authorization_ref")
            or result.get("dispatch_intent_id") != task.input.get("dispatch_intent_ref")
            or result.get("request_digest") != task.input.get("request_digest")
            or result.get("snapshot_id") != (task.input.get("context") or {}).get("snapshot_id")
            or result.get("snapshot_digest") != (task.input.get("context") or {}).get("snapshot_digest")
            or result.get("runtime_execution_id") != task.id
        ):
            raise HTTPException(status_code=409, detail="receipt-bound artifact identity mismatch")

        environment = app.get_environment("local")
        artifact_store = environment.environment.artifact_store
        if artifact_store is None or artifact_store.id != receipt["artifact_store_id"]:
            raise HTTPException(status_code=503, detail="receipt artifact store unavailable")
        try:
            readback = await artifact_store.read_bytes(artifact_id, max_bytes=524288)
        except Exception:
            raise HTTPException(status_code=503, detail="artifact readback unavailable") from None
        if readback.truncated or readback.metadata.id != artifact_id:
            raise HTTPException(status_code=409, detail="artifact readback is incomplete")
        content_digest = hashlib.sha256(readback.content).hexdigest()
        if (
            readback.metadata.filename != "opportunity-dossier.json"
            or readback.metadata.content_type != "application/json"
            or readback.metadata.size_bytes != len(readback.content)
            or content_digest != receipt.get("content_digest_sha256")
            or readback.metadata.metadata.get("dossier_digest_sha256")
                != receipt.get("dossier_digest_sha256")
            or readback.metadata.metadata.get("snapshot_id")
                != receipt.get("snapshot_id")
            or readback.metadata.metadata.get("snapshot_digest")
                != (task.input.get("context") or {}).get("snapshot_digest")
        ):
            raise HTTPException(status_code=409, detail="artifact readback integrity mismatch")
        return {
            "runtime_execution_id": task.id,
            "artifact_id": artifact_id,
            "artifact_store_id": artifact_store.id,
            "filename": readback.metadata.filename,
            "content_type": readback.metadata.content_type,
            "size_bytes": len(readback.content),
            "content_digest_sha256": content_digest,
            "dossier_digest_sha256": receipt.get("dossier_digest_sha256"),
            "snapshot_id": receipt.get("snapshot_id"),
            "snapshot_digest": receipt.get("snapshot_digest_sha256"),
            "receipt": receipt,
            "content_base64": base64.b64encode(readback.content).decode("ascii"),
        }

    @router.post("/internal/scc/specification-engineering")
    async def submit_scc_specification_engineering(
        payload: dict[str, Any],
        request: Request,
    ) -> dict[str, Any]:
        """Machine-to-machine SCC dispatch for the A6/A7 specification producer."""
        return await handle_scc_specification_engineering(app, payload, request)

    @router.post("/internal/scc/design-package-publications")
    async def submit_scc_design_package_publication(
        payload: dict[str, Any],
        request: Request,
    ) -> dict[str, Any]:
        """Machine-to-machine publication of the complete eleven-type Design Package."""
        return await handle_scc_design_package_publication(app, payload, request)

    @router.post("/internal/scc/specification-verification-executions")
    async def submit_scc_specification_verification_execution(
        payload: dict[str, Any],
        request: Request,
    ) -> dict[str, Any]:
        """Machine-to-machine SCC dispatch for execution and evidence reconciliation."""
        return await handle_scc_specification_verification_execution(app, payload, request)

    @router.get("/agent")
    async def agent(signed_in: Person = Depends(person)) -> dict[str, str]:
        """The agent the web app's Conversations and Inbox are about."""

        return {"name": AGENT_NAME}

    # The Agent's own routes, behind the same sign-in:
    #
    #     @router.get("/findings")
    #     async def findings(signed_in: Person = Depends(person)) -> list[dict]: ...
    #
    # A route that changes the Agent's state takes
    # `Depends(may_change_dependency(person))` (cayu.server.operator_sign_in) instead, which
    # refuses a role that may not change things.
    return router


def cloud_application() -> str:
    """The application the Settings page's `cayu cloud settings` commands name: the one
    Cayu Cloud runs this Agent as, else the one `cayu cloud init` would create."""

    return configured_cloud_application() or CLOUD_APPLICATION
