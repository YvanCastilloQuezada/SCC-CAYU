"""Durable, concurrent fan-out for SCC's six lifecycle-wide agents."""
from __future__ import annotations
import hashlib, json, sqlite3
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping
from .lifecycle_stages import require_lifecycle_stage_id
from .errors import ValidationError

AGENT_ROLES = ("COPILOT", "PROJECT_DIRECTOR", "MEMORY_MANAGER", "AGENT_SELECTOR", "PROMPT_DIRECTOR", "QCID")
EVENT_RECIPIENT_ROLES = {
    # OPC selection and prompt compilation are already evidenced by the
    # preparation result; Copilot is interactive, not a background consumer.
    "LIFECYCLE_PREPARATION_READY": ("PROJECT_DIRECTOR", "MEMORY_MANAGER", "QCID"),
    "COPILOT_QUERY_REQUESTED": ("COPILOT",),
    "OPC_AGENT_SELECTION_REQUESTED": ("AGENT_SELECTOR",),
    "OPC_PROMPT_COMPILATION_REQUESTED": ("PROMPT_DIRECTOR",),
    # Historical generic event retained for compatibility only.
    "PHASE_UPDATED": AGENT_ROLES,
}
class TransversalAgentError(ValueError): pass

def _req(v: Any, name: str) -> str:
    if not isinstance(v, str) or not v.strip(): raise TransversalAgentError(f"{name} must be non-empty")
    return v.strip()

@dataclass(frozen=True, slots=True)
class TransversalLifecycleEvent:
    event_id: str
    project_id: str
    request_id: str
    route_id: str
    route_phase_id: str
    enterprise_stage: int
    lifecycle_stage_id: str
    event_type: str
    correlation_id: str
    idempotency_key: str
    actor_id: str
    context_digest_sha256: str
    snapshot_digest_sha256: str | None
    authorization_id: str | None
    artifact_refs: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    payload: dict[str, Any]
    created_at: str
    recipient_roles: tuple[str, ...] = AGENT_ROLES

    @classmethod
    def build(cls, **v: Any):
        names=("event_id","project_id","request_id","route_phase_id","event_type","correlation_id","idempotency_key","actor_id","context_digest_sha256")
        data={n:_req(v.get(n),n) for n in names}
        route=_req(v.get("route_id"),"route_id").upper()
        if route not in {"A","B","C"}: raise TransversalAgentError("route_id must be A, B or C")
        stage=v.get("enterprise_stage")
        if isinstance(stage,bool) or not isinstance(stage,int) or not 1<=stage<=12: raise TransversalAgentError("enterprise_stage must be 1..12")
        lifecycle=_req(v.get("lifecycle_stage_id"),"lifecycle_stage_id")
        try: require_lifecycle_stage_id(lifecycle)
        except ValidationError as exc: raise TransversalAgentError(str(exc)) from exc
        digest=data["context_digest_sha256"].lower()
        if len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest): raise TransversalAgentError("context digest must be SHA-256")
        refs={}
        for key in ("artifact_refs","evidence_refs"):
            raw=v.get(key,())
            if not isinstance(raw,(tuple,list)) or any(not isinstance(x,str) or not x.strip() for x in raw): raise TransversalAgentError(f"{key} must contain non-empty references")
            refs[key]=tuple(dict.fromkeys(x.strip() for x in raw))
        payload=v.get("payload",{})
        try: encoded=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
        except (TypeError,ValueError) as exc: raise TransversalAgentError("payload must be finite JSON") from exc
        if not isinstance(payload,dict): raise TransversalAgentError("payload must be an object")
        snap=v.get("snapshot_digest_sha256")
        if snap is not None and (not isinstance(snap,str) or len(snap)!=64 or any(c not in "0123456789abcdef" for c in snap.lower())): raise TransversalAgentError("snapshot digest must be SHA-256")
        auth=v.get("authorization_id")
        if auth is not None: auth=_req(auth,"authorization_id")
        raw_roles=v.get("recipient_roles", EVENT_RECIPIENT_ROLES.get(data["event_type"]))
        if raw_roles is None:
            raise TransversalAgentError("event_type has no recipient contract; register it or provide recipient_roles explicitly")
        if not isinstance(raw_roles,(tuple,list)) or not raw_roles:
            raise TransversalAgentError("recipient_roles must be a non-empty role list")
        roles=tuple(dict.fromkeys(_req(role,"recipient_role").upper() for role in raw_roles))
        if any(role not in AGENT_ROLES for role in roles):
            raise TransversalAgentError("recipient_roles contains an unknown role")
        return cls(**data,route_id=route,enterprise_stage=stage,lifecycle_stage_id=lifecycle,
                   snapshot_digest_sha256=snap.lower() if snap else None,authorization_id=auth,
                   artifact_refs=refs["artifact_refs"],evidence_refs=refs["evidence_refs"],
                   payload=payload,created_at=_req(v.get("created_at") or datetime.now(timezone.utc).isoformat(),"created_at"),
                   recipient_roles=roles)

@dataclass(frozen=True, slots=True)
class AgentDelivery:
    event_id: str
    agent_role: str
    state: str
    attempt: int
    output: dict[str,Any]
    error: str | None

class TransversalAgentEventStore:
    def __init__(self,database: str | Path):
        self.database=str(database)
        if self.database!=":memory:": Path(self.database).expanduser().parent.mkdir(parents=True,exist_ok=True)
        with self._db() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS transversal_agent_events(
              event_id TEXT PRIMARY KEY,idempotency_key TEXT NOT NULL UNIQUE,project_id TEXT NOT NULL,
              route_id TEXT NOT NULL,enterprise_stage INTEGER NOT NULL,lifecycle_stage_id TEXT NOT NULL,
              correlation_id TEXT NOT NULL,envelope_json TEXT NOT NULL,envelope_digest TEXT NOT NULL,created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS transversal_agent_deliveries(
              event_id TEXT NOT NULL REFERENCES transversal_agent_events(event_id),agent_role TEXT NOT NULL,
              state TEXT NOT NULL CHECK(state IN ('PENDING','RUNNING','SUCCEEDED','FAILED')),
              attempt INTEGER NOT NULL DEFAULT 0,output_json TEXT NOT NULL DEFAULT '{}',error TEXT,
              updated_at TEXT NOT NULL,PRIMARY KEY(event_id,agent_role));
            CREATE INDEX IF NOT EXISTS idx_transversal_delivery_state ON transversal_agent_deliveries(state,event_id);
            """)
    def _db(self):
        c=sqlite3.connect(self.database,timeout=10,isolation_level=None); c.row_factory=sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON"); c.execute("PRAGMA busy_timeout=10000")
        if self.database!=":memory:": c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA synchronous=FULL")
        return c
    def publish(self,event):
        obj=asdict(event); obj["artifact_refs"]=list(event.artifact_refs); obj["evidence_refs"]=list(event.evidence_refs)
        raw=json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
        # Creation time is metadata, not semantic event identity. A retry that
        # reconstructs the same event may receive a fresh timestamp.
        canonical=dict(obj); canonical.pop("created_at",None)
        canonical_raw=json.dumps(canonical,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
        digest=hashlib.sha256(canonical_raw.encode()).hexdigest(); now=datetime.now(timezone.utc).isoformat()
        with self._db() as c:
            c.execute("BEGIN IMMEDIATE")
            old=c.execute("SELECT envelope_digest,envelope_json FROM transversal_agent_events WHERE idempotency_key=?",(event.idempotency_key,)).fetchone()
            if old and old["envelope_digest"]!=digest:
                # Pre-recipient-routing envelopes did not persist recipient_roles.
                # Accept an exact legacy replay without rewriting historical
                # deliveries; new events always persist the selected recipients.
                legacy=json.loads(old["envelope_json"])
                legacy_digest=None
                if "recipient_roles" not in legacy:
                    incoming_legacy=dict(obj)
                    incoming_legacy.pop("recipient_roles",None)
                    incoming_legacy.pop("created_at",None)
                    legacy_digest=hashlib.sha256(json.dumps(
                        incoming_legacy,ensure_ascii=False,sort_keys=True,
                        separators=(",",":"),allow_nan=False,
                    ).encode()).hexdigest()
                if legacy_digest!=old["envelope_digest"]:
                    c.rollback(); raise TransversalAgentError("idempotency key reused with different event content")
            if not old:
                c.execute("INSERT INTO transversal_agent_events VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (event.event_id,event.idempotency_key,event.project_id,event.route_id,event.enterprise_stage,event.lifecycle_stage_id,event.correlation_id,raw,digest,event.created_at))
                c.executemany("INSERT INTO transversal_agent_deliveries(event_id,agent_role,state,updated_at) VALUES(?,?,'PENDING',?)",[(event.event_id,r,now) for r in event.recipient_roles])
            c.commit()
        return self.list_deliveries(event.event_id)
    def get_event(self,event_id: str) -> TransversalLifecycleEvent:
        event_key=_req(event_id,"event_id")
        with self._db() as c:
            row=c.execute("SELECT envelope_json FROM transversal_agent_events WHERE event_id=?",(event_key,)).fetchone()
        if row is None: raise TransversalAgentError("event not found")
        data=json.loads(row["envelope_json"])
        data["artifact_refs"]=tuple(data["artifact_refs"])
        data["evidence_refs"]=tuple(data["evidence_refs"])
        data["recipient_roles"]=tuple(data.get("recipient_roles", AGENT_ROLES))
        return TransversalLifecycleEvent(**data)

    def list_deliveries(self,event_id):
        with self._db() as c: rows=c.execute("SELECT * FROM transversal_agent_deliveries WHERE event_id=? ORDER BY agent_role",(event_id,)).fetchall()
        return tuple(AgentDelivery(r["event_id"],r["agent_role"],r["state"],r["attempt"],json.loads(r["output_json"]),r["error"]) for r in rows)
    def list_pending_event_ids(self, *, limit: int = 20) -> tuple[str, ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise TransversalAgentError("limit must be between 1 and 500")
        with self._db() as c:
            rows = c.execute(
                """SELECT DISTINCT event_id FROM transversal_agent_deliveries
                   WHERE state='PENDING' ORDER BY event_id LIMIT ?""",
                (limit,),
            ).fetchall()
        return tuple(row["event_id"] for row in rows)

    def claim(self,event_id,role):
        with self._db() as c:
            c.execute("BEGIN IMMEDIATE")
            cur=c.execute("UPDATE transversal_agent_deliveries SET state='RUNNING',attempt=attempt+1,updated_at=? WHERE event_id=? AND agent_role=? AND state IN ('PENDING','FAILED')",(datetime.now(timezone.utc).isoformat(),event_id,role))
            c.commit(); return cur.rowcount==1
    def recover_interrupted(self, *, older_than: str) -> int:
        """Requeue deliveries left RUNNING before an operator-supplied UTC cutoff.

        Recovery is explicit: callers must choose a cutoff long enough to avoid
        reclaiming work that may still be executing in another process.
        """
        cutoff=_req(older_than,"older_than")
        try:
            parsed=datetime.fromisoformat(cutoff.replace("Z","+00:00"))
            if parsed.tzinfo is None: raise ValueError
        except ValueError as exc:
            raise TransversalAgentError("older_than must be an offset-aware ISO-8601 timestamp") from exc
        with self._db() as c:
            c.execute("BEGIN IMMEDIATE")
            cur=c.execute(
                """UPDATE transversal_agent_deliveries
                   SET state='PENDING',error='Recovered after interrupted RUNNING delivery',updated_at=?
                   WHERE state='RUNNING' AND updated_at < ?""",
                (datetime.now(timezone.utc).isoformat(),parsed.astimezone(timezone.utc).isoformat()),
            )
            c.commit()
            return cur.rowcount

    def finish(self,event_id,role,output=None,error=None):
        value=dict(output or {})
        if not isinstance(value,dict): raise TransversalAgentError("agent output must be an object")
        raw=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
        with self._db() as c:
            cur=c.execute("UPDATE transversal_agent_deliveries SET state=?,output_json=?,error=?,updated_at=? WHERE event_id=? AND agent_role=? AND state='RUNNING'",
              ("FAILED" if error else "SUCCEEDED",raw,str(error)[:2000] if error else None,datetime.now(timezone.utc).isoformat(),event_id,role))
            if cur.rowcount!=1: raise TransversalAgentError("delivery is not RUNNING")

class TransversalAgentCoordinator:
    def __init__(self,store:TransversalAgentEventStore,handlers:Mapping[str,Callable]):
        if set(handlers)-set(AGENT_ROLES): raise TransversalAgentError("unknown agent role")
        self.store,self.handlers=store,dict(handlers)
    def enqueue(self,event):
        """Persist the event and its contract-selected PENDING deliveries; never execute inline."""
        return self.store.publish(event)

    def dispatch_pending(self,event_id: str,max_workers=6, *, retry_failed: bool = False):
        """Run pending deliveries outside HTTP; FAILED work requires explicit retry."""
        if isinstance(max_workers,bool) or not isinstance(max_workers,int) or not 1<=max_workers<=6: raise TransversalAgentError("max_workers must be 1..6")
        event=self.store.get_event(event_id); deliveries=self.store.list_deliveries(event_id); futures={}
        with ThreadPoolExecutor(max_workers=max_workers,thread_name_prefix="scc-agent") as pool:
            for d in deliveries:
                if d.state != "PENDING" and not (retry_failed and d.state == "FAILED"): continue
                handler=self.handlers.get(d.agent_role)
                # A missing owner adapter is a configuration failure, not work
                # that should be retried on every worker poll. Keep the first
                # failure visible; retry only after an adapter is registered.
                if handler is None and d.state == "FAILED":
                    continue
                if not self.store.claim(event_id,d.agent_role): continue
                if handler is None:
                    self.store.finish(event_id,d.agent_role,error="No handler registered")
                    continue
                futures[pool.submit(handler,event)]=d.agent_role
            for f in as_completed(futures):
                role=futures[f]
                try: self.store.finish(event_id,role,output=f.result())
                except Exception as exc: self.store.finish(event_id,role,error=f"{type(exc).__name__}: {exc}")
        return self.store.list_deliveries(event_id)

    def publish_and_dispatch(self,event,max_workers=6):
        """Compatibility helper for isolated tests; production callers should enqueue then dispatch in a worker."""
        self.enqueue(event)
        return self.dispatch_pending(event.event_id,max_workers=max_workers)
