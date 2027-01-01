"""The web app and its routes: who signs in, what each role may do, and the app at /.

Deployed, the routes use the auth `[tool.cayu.serve].auth` names; here a stand-in returns
the person each test signs in as.
"""

from __future__ import annotations

import re
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

from cayu import CayuApp
from cayu.server import serve_web_app
from cayu.server.auth import AuthContext
from cayu.server.proxy_identity import ControlPlaneRoles
from cayu.sessions import InMemorySessionStore
from cayu.tasks import InMemoryTaskStore, TaskCreate
from integrations.http import AGENT_NAME, build_router

# The built web app, `[tool.cayu.serve] ui` in pyproject.toml.
WEB = Path(__file__).resolve().parents[1] / "web" / "static"
# What `cayu serve --dev` admits: a loopback client that names a loopback host.
LOOPBACK = {"base_url": "http://127.0.0.1", "client": ("127.0.0.1", 50000)}


def _app(*, task_store=None) -> CayuApp:
    return CayuApp(
        session_store=InMemorySessionStore(),
        task_store=task_store or InMemoryTaskStore(),
    )


def _signed_in(role: str | None):
    """A stand-in for the auth target: the caller is `ada`, with `role` (none, as the
    operator login alone has), or nobody when `role` is "nobody"."""

    async def auth(request: Request) -> AuthContext:
        if role == "nobody":
            raise HTTPException(status_code=401, detail="Authentication required.")
        return AuthContext(subject="ada", claims={} if role is None else {"role": role})

    return auth


class _OperatorsOnly:
    """A stand-in for OPERATOR_ONLY_AUTH: Cayu Cloud's sign-in, which keeps its members, the
    application's own users, off the Developer dashboard."""

    control_plane_roles = ControlPlaneRoles(read_and_decide=())

    def __init__(self, role: str) -> None:
        self.role = role

    async def __call__(self, request: Request) -> AuthContext:
        return AuthContext(subject="ada", claims={"role": self.role})


def _client(
    app: CayuApp, *, development: bool = False, auth=None, **options
) -> TestClient:
    server = FastAPI()
    server.include_router(build_router(app, development=development, auth=auth))
    # As `cayu serve` serves it: last, for every path no route answers.
    serve_web_app(server, WEB)
    return TestClient(server, **options)


def test_every_route_needs_a_signed_in_operator() -> None:
    with _client(_app(), auth=_signed_in("nobody")) as client:
        for path in ("whoami", "settings", "overview", "task-runs"):
            assert client.get(f"/app/{path}").status_code == 401, path


def test_each_role_may_do_what_cayu_cloud_lets_it() -> None:
    expected = {
        None: ("admin", True, True),
        "admin": ("admin", True, True),
        "developer": ("developer", True, True),
        "member": ("member", True, False),
    }
    for role, (shown, decides, changes) in expected.items():
        with _client(_app(), auth=_signed_in(role)) as client:
            whoami = client.get("/app/whoami").json()
            assert whoami["person"]["subject"] == "ada"
            assert (whoami["role"], whoami["may_decide"], whoami["may_change"]) == (
                shown,
                decides,
                changes,
            )
    with _client(_app(), auth=_signed_in("viewer")) as client:
        assert client.get("/app/whoami").status_code == 403


def test_members_are_refused_where_they_are_the_applications_own_users() -> None:
    with _client(_app(), auth=_OperatorsOnly("member")) as client:
        assert client.get("/app/task-runs").status_code == 403
    with _client(_app(), auth=_OperatorsOnly("developer")) as client:
        assert client.get("/app/whoami").json()["may_change"] is True


def test_under_development_the_person_running_it_signs_in_from_this_machine_only() -> (
    None
):
    with _client(_app(), development=True, **LOOPBACK) as client:
        whoami = client.get("/app/whoami").json()
        assert (
            whoami["person"]["subject"].startswith("dev:") and whoami["role"] == "admin"
        )
    with _client(_app(), development=True) as client:
        assert client.get("/app/whoami").status_code == 403


def test_the_overview_settings_and_task_runs_answer() -> None:
    app = _app()
    with _client(app, auth=_signed_in("member")) as client:
        client.portal.call(
            app.task_store.create_task, TaskCreate(type="digest", title="Weekly digest")
        )
        overview = client.get("/app/overview")
        assert overview.status_code == 200, overview.text
        assert [metric["label"] for metric in overview.json()["metrics"]] == [
            "Sessions",
            "Running",
            "Tasks",
        ]
        assert client.get("/app/settings").status_code == 200
        # Operators see every task, one row per run.
        (run,) = client.get("/app/task-runs").json()
        assert run["title"] == "Weekly digest"
        assert client.get("/app/agent").json() == {"name": AGENT_NAME}


def test_the_web_app_is_served_at_the_root_with_only_its_built_files() -> None:
    with _client(_app(), auth=_signed_in("admin")) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert page.headers["cache-control"] == "no-cache"
        (script,) = re.findall(r'src="/(assets/[^"]+\.js)"', page.text)
        assert client.get(f"/{script}").status_code == 200
        assert client.get("/assets/missing.js").status_code == 404
        # The app routes in the browser: its pages answer with the page itself.
        deep = client.get("/task-runs")
        assert deep.status_code == 200 and deep.text == page.text
        # The API's own paths are never the page.
        assert client.get("/app/no-such-route").status_code == 404


def test_scc_machine_readback_requires_token_and_returns_exact_task_and_artifact(monkeypatch):
    import base64

    content = b'{"contract":"scc.opportunity.evaluation.v1"}'
    content_digest = hashlib.sha256(content).hexdigest()
    receipt = {
        "receipt_contract": "scc.opportunity.dossier.receipt.v1",
        "task_id": "scc-opportunity-intent-1",
        "project_id": "project-1",
        "plan_id": "plan-1",
        "scc_task_id": "scc-task-1",
        "request_id": "request-1",
        "authorization_ref": "auth-1",
        "snapshot_id": "pcs-1",
        "snapshot_digest_sha256": "b" * 64,
        "artifact_id": "art-1",
        "artifact_store_id": "local-artifact-store",
        "content_digest_sha256": content_digest,
        "dossier_digest_sha256": "d" * 64,
        "delivery_status": "PUBLISHED",
    }
    task = SimpleNamespace(
        id="scc-opportunity-intent-1",
        type="scc.opportunity.evaluate",
        status=SimpleNamespace(value="completed"),
        worker_id="cayu-worker-e2e",
        claim_generation=2,
        lease_expires_at=None,
        input={
            "dispatch_intent_ref": "intent-1",
            "authorization_ref": "auth-1",
            "request_digest": "a" * 64,
            "project_id": "project-1",
            "plan_id": "plan-1",
            "scc_task_id": "scc-task-1",
            "request_id": "request-1",
            "snapshot_id": "pcs-1",
            "snapshot_digest_sha256": "b" * 64,
            "context": {
                "snapshot_id": "pcs-1",
                "snapshot_digest": "b" * 64,
            },
        },
        metadata={
            "scc_dispatch_intent_id": "intent-1",
            "scc_authorization_id": "auth-1",
            "scc_request_digest": "a" * 64,
        },
        result={
            "status": "READY_FOR_SCC_REVIEW",
            "authorization_id": "auth-1",
            "dispatch_intent_id": "intent-1",
            "request_digest": "a" * 64,
            "snapshot_id": "pcs-1",
            "snapshot_digest": "b" * 64,
            "runtime_execution_id": "scc-opportunity-intent-1",
            "receipt": receipt,
        },
        created_at=datetime.now(timezone.utc),
        started_at=None,
        completed_at=datetime.now(timezone.utc),
    )

    class ArtifactStore:
        id = "local-artifact-store"

        async def read_bytes(self, artifact_id, *, max_bytes):
            assert artifact_id == "art-1"
            assert max_bytes == 524288
            metadata = SimpleNamespace(
                id="art-1",
                filename="opportunity-dossier.json",
                content_type="application/json",
                size_bytes=len(content),
                metadata={
                    "dossier_digest_sha256": "d" * 64,
                    "snapshot_id": "pcs-1",
                    "snapshot_digest": "b" * 64,
                },
            )
            return SimpleNamespace(
                truncated=False, metadata=metadata, content=content
            )

    task_store = InMemoryTaskStore()

    async def load_task(task_id):
        return task if task_id == task.id else None

    monkeypatch.setattr(task_store, "load_task", load_task)
    app = _app(task_store=task_store)
    artifact_store = ArtifactStore()
    monkeypatch.setattr(
        app,
        "get_environment",
        lambda _name: SimpleNamespace(
            environment=SimpleNamespace(artifact_store=artifact_store)
        ),
    )
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "machine-secret")

    with _client(app, auth=_signed_in("admin")) as client:
        path = "/app/internal/scc/opportunity-evaluations/scc-opportunity-intent-1"
        denied = client.get(path, headers={"Authorization": "Bearer wrong"})
        assert denied.status_code == 401

        inspected = client.get(
            path, headers={"Authorization": "Bearer machine-secret"}
        )
        assert inspected.status_code == 200, inspected.text
        assert inspected.json()["result"]["receipt"] == receipt
        assert inspected.json()["id"] == task.id

        artifact_path = path + "/artifacts/art-1"
        artifact = client.get(
            artifact_path, headers={"Authorization": "Bearer machine-secret"}
        )
        assert artifact.status_code == 200, artifact.text
        body = artifact.json()
        assert body["artifact_id"] == "art-1"
        assert body["content_digest_sha256"] == content_digest
        assert body["snapshot_id"] == "pcs-1"
        assert body["snapshot_digest"] == "b" * 64
        assert base64.b64decode(body["content_base64"]) == content



def test_scc_machine_event_readback_is_authenticated_and_per_session(monkeypatch):
    from types import SimpleNamespace

    task = SimpleNamespace(
        id="scc-task-events-1",
        type="scc.opportunity.evaluate",
        input={"dispatch_intent_ref": "intent-events-1", "authorization_ref": "auth-events-1",
               "request_digest": "a" * 64},
        metadata={"scc_dispatch_intent_id": "intent-events-1",
                  "scc_authorization_id": "auth-events-1",
                  "scc_request_digest": "a" * 64},
    )
    task_store = InMemoryTaskStore()

    async def load_task(task_id):
        return task if task_id == task.id else None

    monkeypatch.setattr(task_store, "load_task", load_task)
    app = _app(task_store=task_store)
    observed = {}

    async def query_events_bounded(query, *, max_bytes):
        observed["query"] = query
        observed["max_bytes"] = max_bytes
        return [
            SimpleNamespace(sequence=4, model_dump=lambda **_kwargs: {
                "sequence": 4, "event": {"id": "event-4", "session_id": "session-1"}
            }),
            SimpleNamespace(sequence=5, model_dump=lambda **_kwargs: {
                "sequence": 5, "event": {"id": "event-5", "session_id": "session-1"}
            }),
        ]

    monkeypatch.setattr(app.session_store, "query_events_bounded", query_events_bounded)
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "machine-secret")

    with _client(app, auth=_signed_in("admin")) as client:
        path = "/app/internal/scc/opportunity-evaluations/scc-task-events-1/events"
        denied = client.get(path, params={"session_id": "session-1"},
                            headers={"Authorization": "Bearer wrong"})
        assert denied.status_code == 401

        response = client.get(
            path,
            params={"session_id": "session-1", "after_sequence": 3, "limit": 50},
            headers={"Authorization": "Bearer machine-secret"},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["task_id"] == task.id
        assert body["session_id"] == "session-1"
        assert body["after_sequence"] == 3
        assert body["next_after_sequence"] == 5
        assert [item["sequence"] for item in body["events"]] == [4, 5]
        assert observed["query"].task_id == task.id
        assert observed["query"].session_id == "session-1"
        assert observed["query"].after_sequence == 3
        assert observed["query"].limit == 50
        assert observed["max_bytes"] == 1_048_576

        invalid = client.get(
            path,
            params={"session_id": "session-1", "after_sequence": -1},
            headers={"Authorization": "Bearer machine-secret"},
        )
        assert invalid.status_code == 422



def test_scc_machine_event_session_discovery_is_task_scoped_and_cursor_paged(monkeypatch):
    from types import SimpleNamespace

    task = SimpleNamespace(
        id="scc-task-sessions-1",
        type="scc.opportunity.evaluate",
        input={"dispatch_intent_ref": "intent-sessions-1", "authorization_ref": "auth-sessions-1",
               "request_digest": "a" * 64},
        metadata={"scc_dispatch_intent_id": "intent-sessions-1",
                  "scc_authorization_id": "auth-sessions-1",
                  "scc_request_digest": "a" * 64},
    )
    task_store = InMemoryTaskStore()

    async def load_task(task_id):
        return task if task_id == task.id else None

    monkeypatch.setattr(task_store, "load_task", load_task)
    app = _app(task_store=task_store)
    observed = {}

    async def list_sessions(query):
        observed["query"] = query
        return SimpleNamespace(
            sessions=[SimpleNamespace(
                id="session-1",
                status=SimpleNamespace(value="completed"),
                updated_at=datetime.now(timezone.utc),
            )],
            next_cursor="next-session-page",
        )

    monkeypatch.setattr(app.session_store, "list_sessions", list_sessions)
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "machine-secret")

    with _client(app, auth=_signed_in("admin")) as client:
        path = "/app/internal/scc/opportunity-evaluations/scc-task-sessions-1/event-sessions"
        response = client.get(
            path, params={"limit": 100, "cursor": "previous-page"},
            headers={"Authorization": "Bearer machine-secret"},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["task_id"] == task.id
        assert body["sessions"][0]["session_id"] == "session-1"
        assert body["next_cursor"] == "next-session-page"
        assert observed["query"].task_id == task.id
        assert observed["query"].limit == 100
        assert observed["query"].cursor == "previous-page"


def test_scc_dispatch_endpoint_authenticates_and_calls_existing_bridge(monkeypatch):
    from unittest.mock import AsyncMock

    from operations.opportunity_tasks import register_opportunity_evaluation_task_type
    from integrations.http import SCCDispatchClient

    app = _app()
    register_opportunity_evaluation_task_type(app)
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "machine-secret")

    dispatch_client = object()
    monkeypatch.setattr(
        SCCDispatchClient, "from_environment", classmethod(lambda cls: dispatch_client)
    )

    task = SimpleNamespace(id="scc-opportunity-intent-1", type="scc.opportunity.evaluate")
    submit = AsyncMock(return_value=task)
    monkeypatch.setattr("integrations.http.submit_opportunity_evaluation", submit)

    payload = {
        "project_id": "project-1",
        "plan_id": "plan-1",
        "scc_task_id": "scc-task-1",
        "request_id": "request-1",
        "authorization_ref": "auth-1",
        "dispatch_intent_ref": "intent-1",
        "request_digest": "a" * 64,
        "idea": "Evaluate the governed opportunity",
        "context": {"source": "test"},
    }

    route_c_payload = {
        **payload,
        "authorization_id": "auth-1",
        "authorization_request_digest": "c" * 64,
        "snapshot_id": "snapshot-route-c-1",
        "snapshot_digest_sha256": "b" * 64,
        "authorized_workstream_ids": ["workstream-a", "workstream-b"],
        "project_context_snapshot": {
            "snapshot_id": "snapshot-route-c-1",
            "snapshot_digest": "b" * 64,
            "project_id": "project-1",
        },
    }

    with _client(app, auth=_signed_in("admin")) as client:
        denied = client.post(
            "/app/internal/scc/opportunity-evaluations",
            json=payload,
            headers={"Authorization": "Bearer wrong"},
        )
        assert denied.status_code == 401

        malformed = client.post(
            "/app/internal/scc/opportunity-evaluations",
            json={**payload, "untrusted_extra": True},
            headers={"Authorization": "Bearer machine-secret"},
        )
        assert malformed.status_code == 422

        accepted = client.post(
            "/app/internal/scc/opportunity-evaluations",
            json=payload,
            headers={"Authorization": "Bearer machine-secret"},
        )

        partial_route_c = client.post(
            "/app/internal/scc/opportunity-evaluations",
            json={**payload, "snapshot_id": "snapshot-route-c-1"},
            headers={"Authorization": "Bearer machine-secret"},
        )
        assert partial_route_c.status_code == 422

        accepted_route_c = client.post(
            "/app/internal/scc/opportunity-evaluations",
            json=route_c_payload,
            headers={"Authorization": "Bearer machine-secret"},
        )

    assert accepted.status_code == 200, accepted.text
    assert accepted.json() == {
        "task_id": task.id,
        "task_type": task.type,
        "dispatch_intent_ref": "intent-1",
        "status": "SUBMITTED",
    }
    assert submit.await_count == 2
    base_call, route_c_call = submit.await_args_list
    assert base_call.args[0] is app
    assert base_call.kwargs["request"] == payload
    assert base_call.kwargs["scc_dispatch_client"] is dispatch_client
    assert base_call.kwargs["worker_id"].startswith("cayu-scc-dispatch:")
    assert route_c_call.args[0] is app
    assert route_c_call.kwargs["request"] == route_c_payload
    assert route_c_call.kwargs["scc_dispatch_client"] is dispatch_client
    assert route_c_call.kwargs["worker_id"].startswith("cayu-scc-dispatch:")
    assert accepted_route_c.status_code == 200, accepted_route_c.text
    assert accepted_route_c.json()["dispatch_intent_ref"] == "intent-1"
    assert submit.await_count == 2
    assert submit.await_args.kwargs["request"] == route_c_payload

def test_real_scc_process_dispatches_one_native_cayu_task_over_http(tmp_path, monkeypatch):
    """Exercise SCC HTTP governance and the real CAYU route/task store together."""
    import json
    import os
    import socket
    import subprocess
    import sys
    import time
    import urllib.error
    import urllib.request
    from datetime import datetime, timedelta, timezone

    from opc_agents.opportunity_digest import opportunity_request_digest
    from operations.opportunity_tasks import register_opportunity_evaluation_task_type
    from scc_core.execution_governance import ExecutionGovernanceStore
    from scc_core.motor_registry import MotorRegistry
    from scc_core.planning import PlannedTask
    from scc_core.project_director import ProjectDirectorStore
    from scc_core.store import SQLiteStore

    secret = "cross-process-test-secret-with-at-least-32-bytes"
    bearer = "cross-process-api-bearer-token-with-32-bytes"
    dispatch_token = "cayu-machine-dispatch-token-with-32-bytes"
    database = tmp_path / "scc-cayu-dispatch.sqlite3"
    core = SQLiteStore(database)
    project = core.create_project("SCC to CAYU HTTP dispatch")
    scc_task = core.create_task(project.project_id, "Evaluate opportunity")
    director = ProjectDirectorStore(database)
    objective = director.create_objective(project.project_id, "Validate opportunity")
    plan = director.create_plan_revision(
        objective.objective_id, [PlannedTask(scc_task.task_id)]
    )
    published = director.publish_plan_revision(plan.plan_id)

    payload = {
        "project_id": project.project_id,
        "plan_id": published.plan_id,
        "scc_task_id": scc_task.task_id,
        "request_id": "cayu-http-e2e-1",
        "idea": "Evaluate a governed opportunity",
        "context": {"source": "real-http-e2e"},
    }
    digest = opportunity_request_digest(payload)
    governance = ExecutionGovernanceStore(database)
    authorization = governance.authorize(
        project_id=project.project_id,
        plan_id=published.plan_id,
        task_id=scc_task.task_id,
        principal_id="operator:e2e",
        decision="ALLOW",
        policy_version="cayu-http-e2e-v1",
        limits={"max_tokens": 10000, "max_concurrency": 1},
        expires_at=(datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
        request_digest=digest,
    )
    intent, created = governance.create_intent(
        authorization.authorization_id,
        idempotency_key=payload["request_id"],
        request_digest=digest,
    )
    assert created is True
    # The native worker lifecycle requires an active budget reservation before
    # submission-started; seed the same canonical SCC ledger used in production.
    from scc_core.budget_ledger import BudgetLedger
    BudgetLedger(database).reserve(
        intent.intent_id,
        reserved_tokens=10000,
        reserved_cost_microunits=None,
    )
    payload.update({
        "authorization_ref": authorization.authorization_id,
        "dispatch_intent_ref": intent.intent_id,
        "request_digest": digest,
    })

    MotorRegistry(database).bootstrap_motor_binding(
        "cayu-028", "cayu-0.28.0", "scc-workloads", "cayu-worker",
        created_by="operator:e2e-test",
    )
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]

    environment = os.environ.copy()
    environment.update({
        "SCC_DATABASE_PATH": str(database),
        "SCC_API_BEARER_TOKEN": bearer,
        "SCC_WORKLOAD_TOKEN_KEYS": json.dumps({
            "cayu-key": {
                "secret": secret,
                "issuer": "scc-workloads",
                "principal_id": "cayu-worker",
                "motor_id": "cayu-028",
                "permissions": ["execution:worker"],
            }
        }),
        "SCC_WORKLOAD_TOKEN_AUDIENCE": "scc-workload-api",
        "SCC_E2E_PORT": str(port),
    })
    source_root = str(Path(__file__).resolve().parents[2] / "packages" / "scc_governance" / "src")
    environment["PYTHONPATH"] = source_root + os.pathsep + environment.get("PYTHONPATH", "")
    server_code = (
        "import os; from wsgiref.simple_server import make_server; "
        "from scc_core.server import create_deployment_app; "
        "server=make_server('127.0.0.1', int(os.environ['SCC_E2E_PORT']), "
        "create_deployment_app()); server.serve_forever()"
    )
    process = subprocess.Popen(
        [sys.executable, "-c", server_code],
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    base_url = f"http://127.0.0.1:{port}"
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise AssertionError(f"SCC server exited with {process.returncode}")
            try:
                with urllib.request.urlopen(base_url + "/healthz", timeout=0.5) as response:
                    if response.status == 200:
                        break
            except (OSError, urllib.error.URLError):
                time.sleep(0.05)
        else:
            raise AssertionError("Independent SCC HTTP process did not become healthy")

        monkeypatch.setenv("SCC_API_BASE_URL", base_url)
        monkeypatch.setenv("SCC_API_BEARER_TOKEN", bearer)
        monkeypatch.setenv("SCC_API_ALLOW_INTERNAL_HTTP", "true")
        monkeypatch.setenv("SCC_WORKLOAD_KEY_ID", "cayu-key")
        monkeypatch.setenv("SCC_WORKLOAD_HMAC_SECRET", secret)
        monkeypatch.setenv("SCC_WORKLOAD_ISSUER", "scc-workloads")
        monkeypatch.setenv("SCC_WORKLOAD_PRINCIPAL_ID", "cayu-worker")
        monkeypatch.setenv("SCC_WORKLOAD_MOTOR_ID", "cayu-028")
        monkeypatch.setenv("SCC_WORKLOAD_TOKEN_AUDIENCE", "scc-workload-api")
        monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", dispatch_token)

        cayu = _app()
        register_opportunity_evaluation_task_type(cayu)
        expected_task_id = f"scc-opportunity-{intent.intent_id}"
        with _client(cayu, auth=_signed_in("admin")) as client:
            response = client.post(
                "/app/internal/scc/opportunity-evaluations",
                json=payload,
                headers={"Authorization": f"Bearer {dispatch_token}"},
            )
            stored = client.portal.call(cayu.task_store.load_task, expected_task_id)

        assert response.status_code == 200, response.text
        body = response.json()
        assert body == {
            "task_id": expected_task_id,
            "task_type": "scc.opportunity.evaluate",
            "dispatch_intent_ref": intent.intent_id,
            "status": "SUBMITTED",
        }

        # The real CAYU TaskStore now contains exactly the identity SCC reserved first.
        assert stored is not None
        assert stored.id == expected_task_id
        assert stored.input["authorization_ref"] == authorization.authorization_id
        assert stored.input["dispatch_intent_ref"] == intent.intent_id
        assert stored.input["request_digest"] == digest

        persisted = governance.get_intent(intent.intent_id)
        assert persisted.state == "SUBMITTED"
        assert persisted.runtime_name == "cayu"
        assert persisted.runtime_execution_id == expected_task_id
        assert persisted.request_digest == digest
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def test_internal_prometheus_metrics_are_machine_authenticated_and_bounded(monkeypatch):
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "metrics-test-machine-token")
    with _client(_app(), auth=_signed_in("nobody")) as client:
        denied = client.get("/app/internal/metrics")
        assert denied.status_code == 401

        response = client.get(
            "/app/internal/metrics",
            headers={"Authorization": "Bearer metrics-test-machine-token"},
        )
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/plain")
        assert "scc_cayu_worker_task_attempts_total" in response.text
        assert "scc_cayu_worker_task_handler_duration_seconds" in response.text
        # Business identifiers must never appear as metric label dimensions.
        assert 'project_id="' not in response.text
        assert 'task_id="' not in response.text
        assert 'dispatch_intent_id="' not in response.text
