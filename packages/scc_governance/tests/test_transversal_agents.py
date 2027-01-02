import hashlib, threading
import pytest
from scc_core.transversal_agents import AGENT_ROLES, TransversalAgentCoordinator, TransversalAgentError, TransversalAgentEventStore, TransversalLifecycleEvent

def make_event(**overrides):
    v=dict(event_id="e1",project_id="p1",request_id="r1",route_id="A",route_phase_id="A3_PREFACTIBILIDAD",enterprise_stage=4,lifecycle_stage_id="INVESTIGACION_CLASIFICACION",event_type="PHASE_UPDATED",correlation_id="c1",idempotency_key="i1",actor_id="scc-user",context_digest_sha256=hashlib.sha256(b"context").hexdigest(),payload={"phase":"A3"},artifact_refs=["artifact://1"],evidence_refs=["evidence://1"])
    v.update(overrides); return TransversalLifecycleEvent.build(**v)

def test_persisted_fanout_is_six_and_idempotent(tmp_path):
    s=TransversalAgentEventStore(tmp_path/"scc.sqlite3")
    assert len(s.publish(make_event()))==6
    assert all(x.state=="PENDING" for x in s.publish(make_event()))

def test_retry_with_new_creation_timestamp_is_idempotent(tmp_path):
    from datetime import datetime, timezone, timedelta
    s=TransversalAgentEventStore(tmp_path/"scc.sqlite3")
    first=make_event(created_at=datetime(2026,12,28,tzinfo=timezone.utc).isoformat())
    second=make_event(created_at=(datetime(2026,12,28,tzinfo=timezone.utc)+timedelta(seconds=5)).isoformat())
    assert len(s.publish(first))==6
    assert len(s.publish(second))==6

def test_idempotency_rejects_changed_payload(tmp_path):
    s=TransversalAgentEventStore(tmp_path/"scc.sqlite3"); s.publish(make_event())
    with pytest.raises(TransversalAgentError,match="different event"): s.publish(make_event(payload={"changed":True}))

def test_six_handlers_execute_concurrently_and_failure_is_visible(tmp_path):
    s=TransversalAgentEventStore(tmp_path/"scc.sqlite3"); barrier=threading.Barrier(6)
    def handler_for(role):
        def run(e):
            barrier.wait(timeout=3)
            if role == "QCID":
                raise RuntimeError("review failed")
            return {"event_id": e.event_id}
        return run
    handlers={r:handler_for(r) for r in AGENT_ROLES}
    out=TransversalAgentCoordinator(s,handlers).publish_and_dispatch(make_event())
    assert sum(x.state=="SUCCEEDED" for x in out)==5
    q=next(x for x in out if x.agent_role=="QCID")
    assert q.state=="FAILED" and "review failed" in q.error

def test_interrupted_running_delivery_can_be_recovered(tmp_path):
    from datetime import datetime, timezone, timedelta
    s=TransversalAgentEventStore(tmp_path/"scc.sqlite3")
    s.publish(make_event())
    assert s.claim("e1","COPILOT")
    cutoff=(datetime.now(timezone.utc)+timedelta(seconds=1)).isoformat()
    assert s.recover_interrupted(older_than=cutoff)==1
    item=next(x for x in s.list_deliveries("e1") if x.agent_role=="COPILOT")
    assert item.state=="PENDING"
    assert item.attempt==1

def test_enqueue_is_non_blocking_and_worker_dispatches_later(tmp_path):
    store=TransversalAgentEventStore(tmp_path/"scc.sqlite3")
    calls=[]
    handlers={role:(lambda event, role=role: calls.append((role,event.event_id)) or {"processed":True}) for role in AGENT_ROLES}
    coordinator=TransversalAgentCoordinator(store,handlers)
    pending=coordinator.enqueue(make_event())
    assert len(pending)==6
    assert all(item.state=="PENDING" for item in pending)
    assert calls==[]
    event=store.get_event("e1")
    assert event.event_id=="e1"
    completed=coordinator.dispatch_pending("e1")
    assert len(calls)==6
    assert all(item.state=="SUCCEEDED" for item in completed)

def test_missing_handler_is_not_success(tmp_path):
    out=TransversalAgentCoordinator(TransversalAgentEventStore(tmp_path/"scc.sqlite3"),{}).publish_and_dispatch(make_event())
    assert len(out)==6 and all(x.state=="FAILED" for x in out)

def test_missing_handler_failure_is_not_retried_until_adapter_is_registered(tmp_path):
    store=TransversalAgentEventStore(tmp_path/"scc.sqlite3")
    coordinator=TransversalAgentCoordinator(store,{})
    first=coordinator.publish_and_dispatch(make_event())
    copilot=next(x for x in first if x.agent_role=="COPILOT")
    assert copilot.state=="FAILED" and copilot.attempt==1

    second=coordinator.dispatch_pending("e1")
    copilot=next(x for x in second if x.agent_role=="COPILOT")
    assert copilot.state=="FAILED" and copilot.attempt==1

    coordinator.handlers["COPILOT"]=lambda event: {"event_id":event.event_id}
    third=coordinator.dispatch_pending("e1", retry_failed=True)
    copilot=next(x for x in third if x.agent_role=="COPILOT")
    assert copilot.state=="SUCCEEDED" and copilot.attempt==2

@pytest.mark.parametrize("changes", [{"route_id":"D"},{"enterprise_stage":13},{"lifecycle_stage_id":"A11"}])
def test_invalid_event_dimensions_are_rejected(changes):
    with pytest.raises(TransversalAgentError): make_event(**changes)

def test_lifecycle_preparation_event_targets_only_its_declared_consumers(tmp_path):
    store = TransversalAgentEventStore(tmp_path/"scc.sqlite3")
    event = make_event(
        event_type="LIFECYCLE_PREPARATION_READY",
        lifecycle_stage_id="PREPARACION_ENCARGO",
        enterprise_stage=8,
        route_phase_id="ESPECIFICACION_LINEA_BASE",
    )
    deliveries = store.publish(event)
    assert {item.agent_role for item in deliveries} == {
        "PROJECT_DIRECTOR", "MEMORY_MANAGER", "QCID",
    }
    restored = store.get_event(event.event_id)
    assert restored.recipient_roles == ("PROJECT_DIRECTOR", "MEMORY_MANAGER", "QCID")


def test_recipient_roles_are_validated_and_part_of_idempotent_event_content(tmp_path):
    store = TransversalAgentEventStore(tmp_path/"scc.sqlite3")
    event = make_event(recipient_roles=("QCID", "PROJECT_DIRECTOR"))
    assert {item.agent_role for item in store.publish(event)} == {"QCID", "PROJECT_DIRECTOR"}
    with pytest.raises(TransversalAgentError, match="different event"):
        store.publish(make_event(recipient_roles=("QCID",)))
    with pytest.raises(TransversalAgentError, match="unknown role"):
        make_event(recipient_roles=("NOT_AN_AGENT",))

def test_exact_replay_of_legacy_envelope_preserves_historical_deliveries(tmp_path):
    import json
    store = TransversalAgentEventStore(tmp_path/"scc.sqlite3")
    event = make_event(event_type="PHASE_UPDATED")
    store.publish(event)
    with store._db() as db:
        row = db.execute(
            "SELECT envelope_json FROM transversal_agent_events WHERE event_id=?",
            (event.event_id,),
        ).fetchone()
        envelope = json.loads(row["envelope_json"])
        envelope.pop("recipient_roles")
        legacy_json = json.dumps(
            envelope, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        )
        legacy_digest = hashlib.sha256(json.dumps(
            {key: value for key, value in envelope.items() if key != "created_at"},
            ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        ).encode()).hexdigest()
        db.execute(
            "UPDATE transversal_agent_events SET envelope_json=?, envelope_digest=? WHERE event_id=?",
            (legacy_json, legacy_digest, event.event_id),
        )
    # Legacy records retain their original six rows; replay does not rewrite history.
    assert len(store.publish(event)) == 6

@pytest.mark.parametrize(("event_type", "role"), [
    ("COPILOT_QUERY_REQUESTED", "COPILOT"),
    ("OPC_AGENT_SELECTION_REQUESTED", "AGENT_SELECTOR"),
    ("OPC_PROMPT_COMPILATION_REQUESTED", "PROMPT_DIRECTOR"),
])
def test_dedicated_agent_events_route_to_exactly_one_owner(tmp_path, event_type, role):
    store = TransversalAgentEventStore(tmp_path/"scc.sqlite3")
    event = make_event(event_type=event_type)
    deliveries = store.publish(event)
    assert [item.agent_role for item in deliveries] == [role]
    assert store.get_event(event.event_id).recipient_roles == (role,)

def test_unregistered_event_type_requires_explicit_recipients():
    with pytest.raises(TransversalAgentError, match="no recipient contract"):
        make_event(event_type="UNREGISTERED_EVENT")
    explicit = make_event(
        event_type="UNREGISTERED_EVENT",
        recipient_roles=("QCID",),
    )
    assert explicit.recipient_roles == ("QCID",)
