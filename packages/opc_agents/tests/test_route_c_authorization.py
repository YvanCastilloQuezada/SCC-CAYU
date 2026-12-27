from __future__ import annotations

import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scc_core.execution_governance import ExecutionGovernanceStore
from scc_core.governed_dispatch import DispatchPolicyDecision
from scc_core.planning import PlannedTask
from scc_core.project_director import ProjectDirectorStore
from scc_core.store import SQLiteStore

from opc_agents.governance_gate import Principal, SQLiteGovernanceStore
from opc_agents.route_c_authorization import RouteCExecutionAuthorizationService
from opc_agents.lifecycle_service import build_route_c_lifecycle_service


class AllowRouteCPolicy:
    def __init__(self):
        self.calls = 0

    def evaluate(self, **kwargs):
        self.calls += 1
        return DispatchPolicyDecision(
            decision="ALLOW",
            policy_version="route-c-test-policy-v1",
            limits={
                "max_tokens": 500,
                "allowed_actions": ["route_c.execute"],
                "allowed_motor_ids": ["cayu-0.28.0"],
            },
            expires_at=(datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
            reserved_tokens=500,
        )


def test_c11_authorization_reuses_exact_auth_and_intent_after_retry(monkeypatch):
    with tempfile.TemporaryDirectory() as temp:
        monkeypatch.chdir(temp)
        database = Path(temp) / "scc.sqlite3"
        core = SQLiteStore(database)
        project = core.create_project("Route C authorization")
        task = core.create_task(project.project_id, "Execute approved Route C workstreams")
        director = ProjectDirectorStore(database)
        objective = director.create_objective(project.project_id, "Hybrid integration")
        plan = director.create_plan_revision(
            objective.objective_id, [PlannedTask(task.task_id)]
        )
        plan = director.publish_plan_revision(plan.plan_id)
        principal = Principal(
            principal_id="human-reviewer-1",
            principal_type="HUMAN",
            roles=frozenset({
                "scc.governance.approve",
                "scc.governance.transition",
                "scc.governance.audit",
            }),
            project_ids=frozenset({project.project_id}),
        )
        lifecycle = SQLiteGovernanceStore(database, lambda credential: principal if credential == "valid" else None)
        c6 = SimpleNamespace(
            project_id=project.project_id,
            request_id="request-route-c-1",
            stage=6,
            digest_sha256="6" * 64,
            workstreams=[{"workstream_id": "new-api"}, {"workstream_id": "existing-core"}],
            workstream_decisions={"new-api": "APPROVED", "existing-core": "DEFERRED"},
        )
        c10 = SimpleNamespace(
            project_id=project.project_id,
            request_id="request-route-c-1",
            stage=10,
            digest_sha256="a" * 64,
            workstreams=c6.workstreams,
            workstream_decisions=c6.workstream_decisions,
            snapshot_id="snapshot-c10-1",
            snapshot_digest_sha256="b" * 64,
        )
        # The lifecycle ledger is sequential: seed every accepted predecessor
        # before exercising the C6/C10 authorization path.
        dossiers = {
            6: c6,
            10: c10,
        }
        for stage in range(1, 11):
            dossier = dossiers.get(stage) or SimpleNamespace(
                project_id=project.project_id,
                request_id="request-route-c-1",
                stage=stage,
                digest_sha256=f"{stage:x}" * 64,
            )
            decision_id = f"decision-c{stage}"
            transition_id = f"transition-c{stage}"
            lifecycle.record_decision(
                credential="valid",
                decision_id=decision_id,
                idempotency_key=f"idem-{decision_id}",
                project_id=project.project_id,
                request_id=dossier.request_id,
                route="C",
                stage=stage,
                dossier_digest_sha256=dossier.digest_sha256,
                decision="APPROVED",
                rationale=f"Accepted C{stage} evidence",
            )
            lifecycle.commit_transition(
                credential="valid",
                transition_id=transition_id,
                idempotency_key=f"idem-{transition_id}",
                decision_id=decision_id,
                project_id=project.project_id,
                request_id=dossier.request_id,
                route="C",
                stage=stage,
                dossier_digest_sha256=dossier.digest_sha256,
            )

        # Exercise equivalent relative/absolute paths to the same SQLite file.
        execution = ExecutionGovernanceStore(Path("scc.sqlite3"))
        policy = AllowRouteCPolicy()
        service = RouteCExecutionAuthorizationService(
            lifecycle_governance=lifecycle,
            execution_governance=execution,
            policy=policy,
        )
        args = {
            "credential": "valid",
            "c6_dossier": c6,
            "c10_dossier": c10,
            "c6_decision_id": "decision-c6",
            "c10_decision_id": "decision-c10",
            "plan_id": plan.plan_id,
            "task_id": task.task_id,
            "execution_principal_id": "cayu-workload-1",
            "action": "route_c.execute",
            "motor_id": "cayu-0.28.0",
            "idea": "Implement approved hybrid workstreams",
            "context": {"source": "route-c-test"},
            "authorization_idempotency_key": "c11-auth-project-request-snapshot",
            "dispatch_idempotency_key": "c11-intent-project-request-snapshot",
        }
        with patch("opc_agents.route_c_authorization.verify_route_c_dossier", return_value=True):
            first = service.authorize_c11(**args)
            second = service.authorize_c11(**args)

        assert first.authorization.authorization_id == second.authorization.authorization_id
        assert first.dispatch_intent.intent_id == second.dispatch_intent.intent_id
        assert first.authorization.snapshot_id == "snapshot-c10-1"
        assert first.authorization.authorized_workstream_ids == ("new-api",)
        assert policy.calls == 1
        assert second.created_or_reused == "REUSED"


def test_route_c_composition_factory_wires_both_scc_ledgers_to_same_database(monkeypatch):
    with tempfile.TemporaryDirectory() as temp:
        database = Path(temp) / "scc.sqlite3"
        monkeypatch.chdir(temp)
        principal = Principal(
            principal_id="human-reviewer",
            principal_type="HUMAN",
            roles=frozenset({"scc.governance.approve", "scc.governance.transition"}),
            project_ids=frozenset({"project-1"}),
        )
        policy_principal = Principal(
            principal_id="scc:policy:lifecycle",
            principal_type="POLICY",
            roles=frozenset({
                "scc.governance.policy.evaluate",
                "scc.governance.policy.transition",
            }),
            project_ids=frozenset({"project-1"}),
        )
        lifecycle = SQLiteGovernanceStore(
            database,
            lambda credential: (
                principal if credential == "valid"
                else policy_principal if credential == "policy"
                else None
            ),
        )
        execution = ExecutionGovernanceStore(database)
        policy = AllowRouteCPolicy()

        class LifecyclePolicy:
            def evaluate(self, **scope):
                from opc_agents.lifecycle_service import LifecyclePolicyDecision
                return LifecyclePolicyDecision(
                    decision="APPROVED",
                    policy_version="route-lifecycle-test-v1",
                    rationale="Exact dossier and review satisfy test policy.",
                )

        lifecycle_policy = LifecyclePolicy()
        service = build_route_c_lifecycle_service(
            governance_store=lifecycle,
            execution_governance=execution,
            policy=policy,
            lifecycle_policy=lifecycle_policy,
            policy_credential_resolver=lambda project_id: "policy",
        )
        assert service.route_c_store.database == str(database)
        assert isinstance(
            service.route_c_authorization_service,
            RouteCExecutionAuthorizationService,
        )
        assert service.lifecycle_policy is lifecycle_policy
        assert service.policy_credential_resolver("project-1") == "policy"


def test_route_c_composition_factory_rejects_split_governance_databases():
    with tempfile.TemporaryDirectory() as temp:
        lifecycle_db = Path(temp) / "lifecycle.sqlite3"
        execution_db = Path(temp) / "execution.sqlite3"
        principal = Principal(
            principal_id="human-reviewer",
            principal_type="HUMAN",
            roles=frozenset({"scc.governance.approve", "scc.governance.transition"}),
            project_ids=frozenset({"project-1"}),
        )
        lifecycle = SQLiteGovernanceStore(
            lifecycle_db, lambda credential: principal if credential == "valid" else None
        )
        execution = ExecutionGovernanceStore(execution_db)
        try:
            build_route_c_lifecycle_service(
                governance_store=lifecycle,
                execution_governance=execution,
                policy=AllowRouteCPolicy(),
            )
        except ValueError as exc:
            assert "share one SCC database" in str(exc)
        else:
            raise AssertionError("split SCC governance databases must be rejected")
