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
        "snapshot_digest": "sha256:" + "b" * 64,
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
        input={
            "dispatch_intent_ref": "intent-1",
            "authorization_ref": "auth-1",
            "request_digest": "a" * 64,
            "project_id": "project-1",
            "plan_id": "plan-1",
            "scc_task_id": "scc-task-1",
            "request_id": "request-1",
            "context": {"snapshot_id": "pcs-1", "snapshot_digest": "sha256:" + "b" * 64},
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
            "snapshot_digest": "sha256:" + "b" * 64,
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
                    "snapshot_digest": "sha256:" + "b" * 64,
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
        assert body["snapshot_digest"] == "sha256:" + "b" * 64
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
