"""The Knowledge area's routes: every operator reads what the Agent knows; some change it.

Deployed, the routes use the auth `[tool.cayu.serve].auth` names; here a stand-in returns the
operator each test signs in as, as in `tests/test_web_app.py`. Cayu Cloud's `admin` and
`developer` correct a statement or have it forgotten; a `member` reads.
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

from cayu import CayuApp
from cayu.server.auth import AuthContext
from cayu.sessions import InMemorySessionStore
from cayu.storage import (
    InMemoryKnowledgeStore,
    KnowledgeActorType,
    KnowledgeEntry,
    KnowledgeStatus,
)
from integrations.http import build_router
from knowledge.retrieval import KNOWLEDGE_NAMESPACE, build_knowledge_scope

PAID = "Invoices are paid on the 15th of each month."
TONE = "Customers prefer short answers."
SUGGESTED = "The office closes at noon on Fridays."


def _app() -> CayuApp:
    store = InMemoryKnowledgeStore(access_scope=build_knowledge_scope())
    return CayuApp(session_store=InMemorySessionStore(), knowledge_store=store)


def _remember(client: TestClient, app: CayuApp) -> None:
    entries = (
        KnowledgeEntry(
            id="paid",
            namespace=KNOWLEDGE_NAMESPACE,
            text=PAID,
            source_type="tool",
            source_id="a-conversation",
            created_by_type=KnowledgeActorType.MODEL,
            created_by="agent",
            basis=[
                {
                    "kind": "document",
                    "reference": "handbook/billing.md",
                    "fingerprint": "v3",
                    "observed_at": "2026-01-05T00:00:00+00:00",
                }
            ],
            valid_until="2027-01-01T00:00:00+00:00",
        ),
        KnowledgeEntry(
            id="tone",
            namespace=KNOWLEDGE_NAMESPACE,
            text=TONE,
            created_by_type=KnowledgeActorType.USER,
            created_by="ada",
        ),
        KnowledgeEntry(
            id="fridays",
            namespace=KNOWLEDGE_NAMESPACE,
            text=SUGGESTED,
            status=KnowledgeStatus.PENDING,
        ),
    )
    for entry in entries:
        client.portal.call(app.knowledge_store.create_entry, entry)


def _signed_in(role: str | None):
    """A stand-in for the auth target: the caller is `ada`, with `role`, or nobody."""

    async def auth(request: Request) -> AuthContext:
        if role == "nobody":
            raise HTTPException(status_code=401, detail="Authentication required.")
        return AuthContext(subject="ada", claims={} if role is None else {"role": role})

    return auth


def _client(app: CayuApp, role: str | None) -> TestClient:
    server = FastAPI()
    server.include_router(build_router(app, development=False, auth=_signed_in(role)))
    return TestClient(server)


def _statements(client: TestClient, **query: str) -> dict[str, dict]:
    response = client.get("/app/knowledge", params=query)
    assert response.status_code == 200, response.text
    return {item["id"]: item for item in response.json()["statements"]}


def test_every_knowledge_route_needs_a_signed_in_operator() -> None:
    with _client(_app(), "nobody") as client:
        for path in ("knowledge", "knowledge/suggestions"):
            assert client.get(f"/app/{path}").status_code == 401, path
        for path in ("knowledge/correct", "knowledge/forget"):
            body = {"id": "paid", "version": 1, "text": "x"}
            assert client.post(f"/app/{path}", json=body).status_code == 401, path


def test_every_operator_reads_and_searches_what_the_agent_knows() -> None:
    app = _app()
    with _client(app, "member") as client:
        _remember(client, app)
        known = _statements(client)
        # Kept knowledge only: the suggestion waits for someone to keep it.
        assert set(known) == {"paid", "tone"}
        assert known["paid"]["text"] == PAID
        assert known["paid"]["source"]["kind"] == "conversation"
        assert known["tone"]["source"] == {
            "kind": "person",
            "label": "ada",
            "conversation": None,
        }
        # A member reads; they don't change what the Agent knows.
        assert not any(item["may_change"] for item in known.values())
        assert set(_statements(client, q="invoice")) == {"paid"}
        assert _statements(client, q="holidays") == {}
        # A search with no word in it matches nothing, rather than failing.
        for nothing in ("?", "€", '"', "..."):
            assert _statements(client, q=nothing) == {}, nothing

        suggestions = client.get("/app/knowledge/suggestions").json()
        (suggestion,) = suggestions["suggestions"]
        assert suggestion["text"] == SUGGESTED
        # It links to the same record in Cayu's Inbox.
        assert suggestion["review"].startswith("/cayu/inbox?kind=knowledge&q=")

        # An unchanged list costs a 304 with no body.
        tag = client.get("/app/knowledge").headers["etag"]
        unchanged = client.get("/app/knowledge", headers={"if-none-match": tag})
        assert unchanged.status_code == 304


def test_only_admins_and_developers_correct_and_forget() -> None:
    app = _app()
    with _client(app, "member") as client:
        _remember(client, app)
        correct = {"id": "paid", "version": 1, "text": "Invoices are paid on the 20th."}
        assert client.post("/app/knowledge/correct", json=correct).status_code == 403
        forget = {"id": "paid", "version": 1}
        assert client.post("/app/knowledge/forget", json=forget).status_code == 403
    with _client(app, "developer") as client:
        assert all(item["may_change"] for item in _statements(client).values())
        corrected = client.post("/app/knowledge/correct", json=correct)
        assert corrected.status_code == 200, corrected.text
        paid = _statements(client)["paid"]
        assert paid["text"] == "Invoices are paid on the 20th."
        assert paid["corrected"]["by"] == "ada"
        # Where it was learned stays as it was, and so do the sources it rests on and its
        # end date; the old fingerprint doesn't vouch for the new text.
        assert paid["source"]["kind"] == "conversation"
        stored = client.portal.call(app.knowledge_store.get_entry, "paid")
        assert [(item.reference, item.fingerprint) for item in stored.basis] == [
            ("handbook/billing.md", None)
        ]
        assert stored.valid_until.year == 2027
        assert set(_statements(client, q="20th")) == {"paid"}
        assert _statements(client, q="15th") == {}
        # A change to what someone saw before it changed is refused: a correction or a
        # forget names the version the person opened, not the one the page read since.
        stale = {**correct, "text": "Invoices are paid on the 1st."}
        assert client.post("/app/knowledge/correct", json=stale).status_code == 409
        opened = {"id": "paid", "version": 1}
        assert client.post("/app/knowledge/forget", json=opened).status_code == 409
        assert _statements(client)["paid"]["text"] == "Invoices are paid on the 20th."
    with _client(app, "admin") as client:
        forget = {"id": "paid", "version": paid["version"], "reason": "Out of date."}
        assert client.post("/app/knowledge/forget", json=forget).status_code == 200
        assert set(_statements(client)) == {"tone"}
        assert _statements(client, q="invoice") == {}
        # A suggestion isn't forgotten here: it is kept or dropped in Cayu's Inbox.
        suggestion = {"id": "fridays", "version": 1}
        assert client.post("/app/knowledge/forget", json=suggestion).status_code == 404
        missing = {"id": "no-such-entry", "version": 1, "text": "x"}
        assert client.post("/app/knowledge/correct", json=missing).status_code == 404
