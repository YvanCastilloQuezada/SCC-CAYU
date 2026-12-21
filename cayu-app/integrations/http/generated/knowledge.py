"""GENERATED. `/app/knowledge`: what the Agent knows, for the people who use it.

- `GET /app/knowledge` lists what the Agent knows (its kept knowledge) as plain statements,
  latest first, or the ones that match `q`. Each says where it came from, when it was
  learned, whether a person corrected it, and whether the signed-in person may correct it or
  have it forgotten.
- `GET /app/knowledge/suggestions` lists what the Agent asked to remember that nobody has kept
  or dropped yet: the records Cayu's Inbox lists as knowledge proposals, and links there.
- `POST /app/knowledge/correct` replaces a statement's text with the person's correction. It
  stays kept, and says who corrected it.
- `POST /app/knowledge/forget` archives a statement, so the Agent no longer finds or recalls
  it. The archived entry records who forgot it and why, as the Developer dashboard's archive
  does.

A `KnowledgeAccess` says who reads what and who changes what. `operator_knowledge` is for an
Agent whose people are its operators: they read all of its knowledge, and those whose role may
change things correct and forget. `member_knowledge` is for one whose people reach knowledge
through Cayu's resource-access policy: with organizations, each person reads their own
organizations' knowledge only, and `may_change` decides for each organization. Nothing here
widens what Cayu allows.

The Developer dashboard (/cayu/) stays the full view, with revisions, chunks, sources and
recall evidence; this one shows none of them. The reads answer with an ETag
(`cayu.server.etag`), so reading an unchanged list costs a 304 with no body.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal, Protocol
from urllib.parse import urlencode
from uuid import uuid4

from cayu import CayuApp
from cayu.knowledge.records import validity_for_new_text
from cayu.resource_access import ResourceAccessDenied
from cayu.server.etag import tagged_json
from cayu.storage import (
    KnowledgeAccessScope,
    KnowledgeActivationConflict,
    KnowledgeActorType,
    KnowledgeChunk,
    KnowledgeEntry,
    KnowledgeIndexer,
    KnowledgeIndexRequest,
    KnowledgeListQuery,
    KnowledgeListResult,
    KnowledgePublicationConflict,
    KnowledgeQuery,
    KnowledgeReviewWorkflow,
    KnowledgeRevisionConflict,
    KnowledgeSearchMode,
    KnowledgeSearchResult,
    KnowledgeStatus,
)
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from integrations.http.generated.whoami import Person, PersonDependency

# Where suggestions are decided: Cayu's Inbox, on the Developer dashboard.
INBOX_PAGE = "/cayu/inbox"
# How many statements a read lists at most, and how many by default.
MAX_STATEMENTS = 500
DEFAULT_STATEMENTS = 50
# The longest correction a person may write.
MAX_CORRECTION = 8000
# Where a correction is recorded in the entry's metadata.
CORRECTION = "corrected"
# The reviewer version a forgotten entry records, as the Developer dashboard's archive does.
REVIEWER_VERSION = "1"
# A page's statements are read up to this many bytes.
_READ_BYTES = 1_048_576

_UNAVAILABLE = "That statement isn't there any more, or you can't see it."
_CHANGED = "This statement changed since you opened it. Reload it, then try again."


class KnowledgeReader(Protocol):
    """What the routes read and correct through: Cayu's knowledge store under one scope, or
    the person's scoped access (`(await app.access(subject)).knowledge(...)`)."""

    async def list_entries(self, query: KnowledgeListQuery) -> KnowledgeListResult: ...

    async def search(self, query: KnowledgeQuery) -> KnowledgeSearchResult: ...

    async def get_entry(self, entry_id: str) -> KnowledgeEntry | None: ...

    async def append_entry_revision(
        self,
        entry: KnowledgeEntry,
        chunks: list[KnowledgeChunk] | None = None,
        *,
        expected_revision: int,
    ) -> KnowledgeEntry: ...


@dataclass(frozen=True, slots=True)
class KnowledgeAccess:
    """Who reads which knowledge, and who may change which statement.

    ``scope`` and ``namespace`` are the Agent's (`knowledge/retrieval.py`). ``read`` gives the
    reader for the signed-in person; ``may_change`` says whether they may correct or forget
    one entry. ``group_label`` names the label that says who an entry belongs to (with
    organizations, `organization`), which the page shows. ``review_page`` is where
    suggestions are decided, or None when the people of this app can't open Cayu's Inbox.
    ``link_conversations`` links a statement to the conversation it was learned in."""

    scope: KnowledgeAccessScope
    namespace: str
    read: Callable[[CayuApp, Person, KnowledgeAccessScope], Awaitable[KnowledgeReader]]
    may_change: Callable[[Person, KnowledgeEntry], Awaitable[bool]]
    group_label: str | None = None
    review_page: str | None = INBOX_PAGE
    link_conversations: bool = True


class _StoreReader:
    """Cayu's knowledge store, read and written under one scope."""

    def __init__(self, app: CayuApp, scope: KnowledgeAccessScope) -> None:
        if app.knowledge_store is None:
            raise HTTPException(404, "This Agent keeps no knowledge.")
        self._store = app.knowledge_store
        self._scope = scope

    async def list_entries(self, query: KnowledgeListQuery) -> KnowledgeListResult:
        return await self._store.list_entries(query, access_scope=self._scope)

    async def search(self, query: KnowledgeQuery) -> KnowledgeSearchResult:
        return await self._store.search(query, access_scope=self._scope)

    async def get_entry(self, entry_id: str) -> KnowledgeEntry | None:
        return await self._store.get_entry(entry_id, access_scope=self._scope)

    async def append_entry_revision(
        self,
        entry: KnowledgeEntry,
        chunks: list[KnowledgeChunk] | None = None,
        *,
        expected_revision: int,
    ) -> KnowledgeEntry:
        return await self._store.append_entry_revision(
            entry, chunks, expected_revision=expected_revision, access_scope=self._scope
        )


async def _every_entry(
    app: CayuApp, person: Person, scope: KnowledgeAccessScope
) -> KnowledgeReader:
    return _StoreReader(app, scope)


async def _their_entries(
    app: CayuApp, person: Person, scope: KnowledgeAccessScope
) -> KnowledgeReader:
    if app.knowledge_store is None:
        raise HTTPException(404, "This Agent keeps no knowledge.")
    access = await app.access(person.subject)
    return access.knowledge(access_scope=scope)


async def _by_role(person: Person, entry: KnowledgeEntry) -> bool:
    return person.may_change


def operator_knowledge(
    *, scope: KnowledgeAccessScope, namespace: str
) -> KnowledgeAccess:
    """For an Agent whose people are its operators, who see all of its work on the Developer
    dashboard: everyone reads all of its knowledge, and a role that may change things (Cayu
    Cloud's `admin` and `developer`) corrects and forgets."""

    return KnowledgeAccess(
        scope=scope, namespace=namespace, read=_every_entry, may_change=_by_role
    )


def member_knowledge(
    *,
    scope: KnowledgeAccessScope,
    namespace: str,
    label: str,
    may_change: Callable[[Person, str], Awaitable[bool]],
) -> KnowledgeAccess:
    """For an Agent whose people reach knowledge through Cayu's resource-access policy: each
    person reads only what the policy grants them (with organizations, their organizations'
    knowledge), and ``may_change(person, value)`` says whether they may correct and forget
    the entries whose ``label`` is ``value`` (an organization's admins, say). An entry without
    the label changes for nobody. They can't open Cayu's Inbox, so suggestions don't link
    there, and statements don't link to the conversation they were learned in, which may be
    another person's."""

    async def allowed(person: Person, entry: KnowledgeEntry) -> bool:
        value = entry.labels.get(label)
        return value is not None and await may_change(person, value)

    return KnowledgeAccess(
        scope=scope,
        namespace=namespace,
        read=_their_entries,
        may_change=allowed,
        group_label=label,
        review_page=None,
        link_conversations=False,
    )


SourceKind = Literal["conversation", "document", "person", "agent", "app"]


class SourceView(BaseModel):
    kind: SourceKind
    # What the page says, such as "A conversation" or "handbook.pdf".
    label: str
    # The conversation it was learned in, when the person may open it from here.
    conversation: str | None = None


class CorrectionView(BaseModel):
    by: str
    at: str


class Statement(BaseModel):
    id: str
    # What a correction or forget names, so it changes only what the person saw.
    version: int
    text: str
    source: SourceView
    learned_at: str
    corrected: CorrectionView | None
    # Who the entry belongs to, such as an organization; None when the app has no groups.
    group: str | None
    may_change: bool
    # False when the text shown has secrets taken out: a correction would store those.
    may_correct: bool


class KnowledgeView(BaseModel):
    statements: list[Statement]
    query: str | None
    # More statements than were read: ask for more with a higher `limit`.
    more: bool


class Suggestion(BaseModel):
    id: str
    text: str
    source: SourceView
    suggested_at: str
    group: str | None
    # Where to keep or drop it: Cayu's Inbox, filtered to it.
    review: str | None


class SuggestionsView(BaseModel):
    suggestions: list[Suggestion]
    more: bool
    # Who keeps or drops suggestions, in a sentence the page shows.
    reviewed_by: str


class CorrectRequest(BaseModel):
    id: str = Field(min_length=1, max_length=256)
    version: int = Field(ge=1)
    text: str = Field(min_length=1, max_length=MAX_CORRECTION)


class ForgetRequest(BaseModel):
    id: str = Field(min_length=1, max_length=256)
    version: int = Field(ge=1)
    reason: str | None = Field(default=None, max_length=500)


class Changed(BaseModel):
    id: str
    version: int
    status: Literal["corrected", "forgotten"]


def router(
    app: CayuApp, *, person: PersonDependency, access: KnowledgeAccess
) -> APIRouter:
    """The knowledge routes, relative to /app."""

    routes = APIRouter()

    async def reader(signed_in: Person) -> KnowledgeReader:
        try:
            return await access.read(app, signed_in, access.scope)
        except ResourceAccessDenied:
            raise HTTPException(
                404, "This Agent keeps no knowledge you can see."
            ) from None

    @routes.get("/knowledge")
    async def list_knowledge(
        request: Request,
        response: Response,
        signed_in: Person = Depends(person),  # noqa: B008
        q: str | None = Query(default=None, max_length=200),
        limit: int = Query(default=DEFAULT_STATEMENTS, ge=1, le=MAX_STATEMENTS),
    ) -> KnowledgeView:
        source = await reader(signed_in)
        query = (q or "").strip() or None
        try:
            if query is None:
                entries, more = await _listed(
                    source, access, KnowledgeStatus.ACTIVE, limit
                )
            else:
                entries, more = await _matching(source, access, query, limit)
        except (ResourceAccessDenied, PermissionError):
            entries, more = [], False
        changes = _Changes(access, signed_in)
        view = KnowledgeView(
            statements=[
                _statement(app, access, entry, may_change=await changes(entry))
                for entry in entries
            ],
            query=query,
            more=more,
        )
        # An unchanged list costs a 304 with no body.
        return tagged_json(request, response, view)

    @routes.get("/knowledge/suggestions")
    async def list_suggestions(
        request: Request,
        response: Response,
        signed_in: Person = Depends(person),  # noqa: B008
        limit: int = Query(default=DEFAULT_STATEMENTS, ge=1, le=MAX_STATEMENTS),
    ) -> SuggestionsView:
        source = await reader(signed_in)
        try:
            entries, more = await _listed(
                source, access, KnowledgeStatus.PENDING, limit
            )
        except (ResourceAccessDenied, PermissionError):
            entries, more = [], False
        view = SuggestionsView(
            suggestions=[_suggestion(app, access, entry) for entry in entries],
            more=more,
            reviewed_by=(
                "Keep or drop them in Cayu's Inbox."
                if access.review_page is not None
                else "The Agent's operators keep or drop them."
            ),
        )
        return tagged_json(request, response, view)

    @routes.post("/knowledge/correct")
    async def correct(
        body: CorrectRequest,
        signed_in: Person = Depends(person),  # noqa: B008
    ) -> Changed:
        source = await reader(signed_in)
        entry = await _changeable(access, source, signed_in, body.id, body.version)
        if app.redact_json(entry.text) != entry.text:
            raise HTTPException(
                409,
                "This statement holds a secret the page doesn't show, so it can't be "
                "corrected here. Correct it on the Developer dashboard.",
            )
        text = body.text.strip()
        if not text:
            raise HTTPException(422, "Write the corrected statement.")
        if text == entry.text:
            return Changed(id=entry.id, version=entry.revision, status="corrected")
        successor, chunks = _corrected(entry, text, signed_in)
        try:
            saved = await source.append_entry_revision(
                successor, chunks, expected_revision=entry.revision
            )
        except (KnowledgeRevisionConflict, KnowledgeActivationConflict):
            raise HTTPException(409, _CHANGED) from None
        except (ResourceAccessDenied, PermissionError):
            raise HTTPException(404, _UNAVAILABLE) from None
        return Changed(id=saved.id, version=saved.revision, status="corrected")

    @routes.post("/knowledge/forget")
    async def forget(
        body: ForgetRequest,
        signed_in: Person = Depends(person),  # noqa: B008
    ) -> Changed:
        source = await reader(signed_in)
        entry = await _changeable(access, source, signed_in, body.id, body.version)
        labels = {}
        if access.group_label is not None:
            labels[access.group_label] = entry.labels[access.group_label]
        workflow = KnowledgeReviewWorkflow(
            app.knowledge_store,
            access_scope=access.scope,
            namespace=access.namespace,
            labels=labels,
        )
        reason = (
            body.reason or ""
        ).strip() or "Forgotten from the app's Knowledge page."
        try:
            archived = await workflow.archive_reviewed(
                entry.id,
                expected_revision=entry.revision,
                operation_id=f"app-knowledge-forget-{uuid4().hex}",
                reviewer_identity=signed_in.subject,
                reviewer_version=REVIEWER_VERSION,
                reason=reason,
                annotations={"channel": "app", "page": "knowledge"},
            )
        except (
            KnowledgeRevisionConflict,
            KnowledgeActivationConflict,
            KnowledgePublicationConflict,
        ):
            raise HTTPException(409, _CHANGED) from None
        except (KeyError, PermissionError):
            raise HTTPException(404, _UNAVAILABLE) from None
        return Changed(id=entry.id, version=archived.entry.revision, status="forgotten")

    return routes


async def _listed(
    source: KnowledgeReader,
    access: KnowledgeAccess,
    status: KnowledgeStatus,
    limit: int,
) -> tuple[list[KnowledgeEntry], bool]:
    """The newest ``limit`` entries in ``status`` (kept, or waiting for review), and whether
    there are more."""

    listed = await source.list_entries(
        KnowledgeListQuery(
            namespace=access.namespace,
            statuses=[status],
            limit=limit,
            max_bytes=_READ_BYTES,
            count_total=False,
        )
    )
    return [item.entry for item in listed.entries], _more(listed)


async def _matching(
    source: KnowledgeReader, access: KnowledgeAccess, query: str, limit: int
) -> tuple[list[KnowledgeEntry], bool]:
    try:
        search = KnowledgeQuery(
            text=query,
            namespace=access.namespace,
            statuses=[KnowledgeStatus.ACTIVE],
            mode=KnowledgeSearchMode.KEYWORD,
            limit=limit,
            max_bytes=_READ_BYTES,
        )
    except ValueError:
        # No word to search for ("?", a lone quote): nothing matches it.
        return [], False
    found = await source.search(search)
    # A hit is one part of an entry; an entry shows once, at its best part's place.
    entries: dict[str, KnowledgeEntry] = {}
    for hit in found.hits:
        entries.setdefault(hit.entry.id, hit.entry)
    return list(entries.values()), found.truncated


def _more(listed: KnowledgeListResult) -> bool:
    return listed.truncated and (
        listed.total_entries_known is None
        or listed.total_entries_known > len(listed.entries)
    )


class _Changes:
    """Whether the person may change each entry, asking `may_change` once per group."""

    def __init__(self, access: KnowledgeAccess, person: Person) -> None:
        self._access = access
        self._person = person
        self._known: dict[str | None, bool] = {}

    async def __call__(self, entry: KnowledgeEntry) -> bool:
        group = _group(self._access, entry)
        if group not in self._known:
            self._known[group] = await self._access.may_change(self._person, entry)
        return self._known[group]


async def _changeable(
    access: KnowledgeAccess,
    source: KnowledgeReader,
    person: Person,
    entry_id: str,
    version: int,
) -> KnowledgeEntry:
    """The kept entry the person saw, which they may change: 404 when they can't see it, 403
    when they may not change it, 409 when it changed since they read it."""

    try:
        entry = await source.get_entry(entry_id)
    except (ResourceAccessDenied, PermissionError, ValueError):
        entry = None
    if (
        entry is None
        or entry.status is not KnowledgeStatus.ACTIVE
        or entry.namespace != access.namespace
    ):
        raise HTTPException(404, _UNAVAILABLE)
    if not await access.may_change(person, entry):
        raise HTTPException(
            403,
            "Only the people who may change this Agent correct or forget what it knows.",
        )
    if entry.revision != version:
        raise HTTPException(409, _CHANGED)
    return entry


def _corrected(
    entry: KnowledgeEntry, text: str, person: Person
) -> tuple[KnowledgeEntry, list[KnowledgeChunk]]:
    """The entry's next revision with ``text``, indexed afresh, kept, and saying who
    corrected it; where it came from and when it was learned stay as they were. It
    keeps what the entry rests on and its end date, without the old fingerprints or
    confirmation."""

    now = datetime.now(UTC)
    built = KnowledgeIndexer().build(
        KnowledgeIndexRequest(
            text=text,
            entry_id=entry.id,
            namespace=entry.namespace,
            labels=entry.labels,
            kind=entry.kind,
            visibility=entry.visibility,
            status=entry.status,
            created_by_type=entry.created_by_type,
            created_by=entry.created_by,
            source_type=entry.source_type,
            source_uri=entry.source_uri,
            source_id=entry.source_id,
            aspects=entry.aspects,
            impact_targets=entry.impact_targets,
            importance=entry.importance,
            importance_source=entry.importance_source,
            confidence=entry.confidence,
            expires_at=entry.expires_at,
            title=entry.title,
            metadata={
                **entry.metadata,
                CORRECTION: {"by": person.subject, "at": now.isoformat()},
            },
            # The corrected text rests on the same sources until the same date, but no
            # one has checked it against the versions the old text was checked against.
            **validity_for_new_text(entry),
        )
    )
    if built.truncated or built.entry_text_truncated:
        raise HTTPException(422, "That correction is too long to keep.")
    revision = entry.revision + 1
    successor = built.entry.model_copy(
        update={
            "revision": revision,
            "created_at": entry.created_at,
            "updated_at": max(now, entry.updated_at),
        }
    )
    chunks = [
        chunk.model_copy(
            update={
                "id": f"{entry.id}:r{revision}:{chunk.chunk_index}",
                "entry_revision": revision,
            }
        )
        for chunk in built.chunks
    ]
    return successor, chunks


def _statement(
    app: CayuApp, access: KnowledgeAccess, entry: KnowledgeEntry, *, may_change: bool
) -> Statement:
    text = app.redact_json(entry.text)
    return Statement(
        id=entry.id,
        version=entry.revision,
        text=text,
        source=_source(app, access, entry),
        learned_at=_iso(entry.created_at),
        corrected=_correction(app, entry),
        group=_group(access, entry),
        may_change=may_change,
        may_correct=may_change and text == entry.text,
    )


def _suggestion(
    app: CayuApp, access: KnowledgeAccess, entry: KnowledgeEntry
) -> Suggestion:
    text = app.redact_json(entry.text)
    review = None
    if access.review_page is not None:
        # Cayu's Inbox finds a knowledge proposal by its title, else the start of its text.
        shown = app.redact_json(entry.title) if entry.title else text
        first = shown.strip().splitlines()[0][:80].strip() if shown.strip() else ""
        query = {"kind": "knowledge", "q": first} if first else {"kind": "knowledge"}
        review = f"{access.review_page}?{urlencode(query)}"
    return Suggestion(
        id=entry.id,
        text=text,
        source=_source(app, access, entry),
        suggested_at=_iso(entry.created_at),
        group=_group(access, entry),
        review=review,
    )


def _source(app: CayuApp, access: KnowledgeAccess, entry: KnowledgeEntry) -> SourceView:
    """Where an entry came from, in a few words."""

    if entry.source_type in ("tool", "cayu.interaction"):
        conversation = None
        if access.link_conversations and entry.source_id:
            conversation = app.project_session_id_for_exposure(entry.source_id)
        return SourceView(
            kind="conversation", label="A conversation", conversation=conversation
        )
    if entry.created_by_type is KnowledgeActorType.USER:
        return SourceView(kind="person", label=app.redact_json(entry.created_by))
    if entry.source_uri and not entry.source_uri.startswith("cayu://"):
        name = entry.source_uri.rstrip("/").rsplit("/", 1)[-1] or entry.source_uri
        return SourceView(kind="document", label=app.redact_json(name))
    if entry.created_by_type is KnowledgeActorType.MODEL:
        return SourceView(kind="agent", label="The Agent")
    return SourceView(kind="app", label="The Agent's builders")


def _correction(app: CayuApp, entry: KnowledgeEntry) -> CorrectionView | None:
    found: Any = entry.metadata.get(CORRECTION)
    if not isinstance(found, dict):
        return None
    by, at = found.get("by"), found.get("at")
    if not isinstance(by, str) or not isinstance(at, str):
        return None
    return CorrectionView(by=app.redact_json(by), at=at)


def _group(access: KnowledgeAccess, entry: KnowledgeEntry) -> str | None:
    if access.group_label is None:
        return None
    return entry.labels.get(access.group_label)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()
