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

import hmac
import os
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request

from cayu import CayuApp
from cayu.server.app_errors import AppErrorRoute
from cayu.server.operator_sign_in import operator_person_dependency, operator_roles
from configuration.settings import configured_cloud_application
from integrations.http.fixed_settings import fixed_settings
from integrations.http.generated import Person, build_generated_router
from integrations.http.generated.knowledge import operator_knowledge
from integrations.http.generated.knowledge import router as knowledge_router
from integrations.http.generated.task_runs import operator_tasks
from integrations.http.overview_metrics import overview_metrics
from knowledge.retrieval import KNOWLEDGE_NAMESPACE, build_knowledge_scope
from opc_agents.scc_dispatch import SCCDispatchClient, SCCDispatchAPIError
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

        allowed = {
            "project_id", "plan_id", "scc_task_id", "request_id",
            "authorization_ref", "dispatch_intent_ref", "request_digest",
            "idea", "context",
        }
        if set(payload) != allowed:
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
        try:
            task = await submit_opportunity_evaluation(
                app,
                request=payload,
                scc_dispatch_client=client,
                worker_id=f"cayu-scc-dispatch:{uuid4().hex}",
            )
        except SCCDispatchAPIError:
            raise HTTPException(
                status_code=503,
                detail="SCC dispatch governance is unavailable; reconcile the intent",
            ) from None
        except SCCDispatchSubmissionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from None
        except (TypeError, ValueError):
            raise HTTPException(status_code=422, detail="invalid opportunity dispatch request") from None
        return {
            "task_id": task.id,
            "task_type": task.type,
            "dispatch_intent_ref": payload["dispatch_intent_ref"],
            "status": "SUBMITTED",
        }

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
