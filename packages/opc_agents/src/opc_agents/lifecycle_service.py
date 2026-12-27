"""Central SCC lifecycle orchestration across Route A, Route B and explicitly supplied Route C contracts.

This service composes the existing dossier/review verifiers with the persistent
Governance Gate. Route C uses twelve explicit, digest-bound integrated phase contracts by default. It does not execute CAYU tasks or authorize external side effects.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Any, Callable, Mapping, Protocol

from .delivery_lifecycle import (
    verify_stage_delivery_dossier, verify_stage_delivery_review,
)
from .feasibility import verify_feasibility_dossier, verify_feasibility_review
from .governance_gate import GovernanceError, SQLiteGovernanceStore
from .preinvestment import verify_preinvestment_dossier, verify_preinvestment_review
from .preliminary_study import verify_preliminary_study, verify_preliminary_study_review
from .product_blueprint import verify_product_blueprint, verify_blueprint_review
from .route_b import verify_route_b_dossier, verify_route_b_review
from .route_c import verify_route_c_dossier, verify_route_c_review
from .route_c_authorization import (
    RouteCAuthorizationResult,
    RouteCExecutionAuthorizationService,
)


class LifecycleServiceError(ValueError):
    """Raised when a lifecycle dossier/review cannot advance."""


@dataclass(frozen=True)
class LifecyclePolicyDecision:
    decision: str
    policy_version: str
    rationale: str


class LifecycleDecisionPolicy(Protocol):
    def evaluate(
        self, *, project_id: str, request_id: str, route: str, stage: int,
        dossier_digest_sha256: str, review_decision: str,
        review_digest_sha256: str,
    ) -> LifecyclePolicyDecision: ...


@dataclass(frozen=True)
class LifecycleContract:
    verify_dossier: Callable[[Any], bool]
    verify_review: Callable[[Any, Any], bool]
    accepted_decisions: frozenset[str]
    digest_field: str = "digest_sha256"


def _route_a_contracts() -> dict[int, LifecycleContract]:
    return {
        1: LifecycleContract(
            verify_preliminary_study, verify_preliminary_study_review,
            frozenset({"APPROVED", "APPROVED_WITH_CONDITIONS"}),
        ),
        2: LifecycleContract(
            verify_preinvestment_dossier, verify_preinvestment_review,
            frozenset({"APPROVED", "APPROVED_WITH_CONDITIONS"}),
        ),
        3: LifecycleContract(
            verify_product_blueprint, verify_blueprint_review,
            frozenset({"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}),
        ),
        4: LifecycleContract(
            verify_feasibility_dossier, verify_feasibility_review,
            frozenset({"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}),
            digest_field="digest_sha256",
        ),
        **{
            stage: LifecycleContract(
                verify_stage_delivery_dossier, verify_stage_delivery_review,
                frozenset({"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}),
            )
            for stage in range(5, 11)
        },
    }


def _route_b_contracts() -> dict[int, LifecycleContract]:
    return {
        stage: LifecycleContract(
            verify_route_b_dossier, verify_route_b_review,
            frozenset({"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}),
        )
        for stage in range(1, 8)
    }



def _route_c_contracts() -> dict[int, LifecycleContract]:
    """Bind all twelve Route C phases to the integrated dossier/review verifier."""
    return {
        stage: LifecycleContract(
            verify_route_c_dossier,
            verify_route_c_review,
            frozenset({"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}),
        )
        for stage in range(1, 13)
    }

def build_route_c_lifecycle_service(
    *,
    governance_store: SQLiteGovernanceStore,
    execution_governance: Any,
    policy: Any,
    route_a_contracts: Mapping[int, LifecycleContract] | None = None,
    route_b_contracts: Mapping[int, LifecycleContract] | None = None,
    route_c_contracts: Mapping[int, LifecycleContract] | None = None,
    lifecycle_policy: LifecycleDecisionPolicy | None = None,
    policy_credential_resolver: Callable[[str], str] | None = None,
) -> "LifecycleGovernanceService":
    """Compose the canonical Route C lifecycle and SCC authorization services.

    This is the supported application composition seam. Both governance
    stores must point at the same SCC-owned database; the factory rejects
    mismatched database locations rather than silently splitting the ledgers.
    """
    from .route_c_authorization import RouteCExecutionAuthorizationService

    execution_database = getattr(execution_governance, "database", None)
    lifecycle_database = getattr(governance_store, "database", None)
    if not isinstance(execution_database, str) or not isinstance(lifecycle_database, str):
        raise TypeError("both SCC governance stores must expose their database identity")
    from pathlib import Path
    if execution_database == ":memory:" or lifecycle_database == ":memory:":
        raise ValueError("Route C governance composition requires one shared file-backed SCC database")
    if Path(execution_database).expanduser().resolve() != Path(lifecycle_database).expanduser().resolve():
        raise ValueError("Route C lifecycle and execution governance must share one SCC database")
    from .route_c_store import SQLiteRouteCStore
    route_c_store = SQLiteRouteCStore(lifecycle_database)
    authorization_service = RouteCExecutionAuthorizationService(
        lifecycle_governance=governance_store,
        execution_governance=execution_governance,
        policy=policy,
    )
    return LifecycleGovernanceService(
        governance_store,
        route_a_contracts=route_a_contracts,
        route_b_contracts=route_b_contracts,
        route_c_contracts=route_c_contracts,
        route_c_authorization_service=authorization_service,
        route_c_store=route_c_store,
        lifecycle_policy=lifecycle_policy,
        policy_credential_resolver=policy_credential_resolver,
    )


class LifecycleGovernanceService:
    """Validate a stage dossier and review, then persist SCC-authorized transition.

    The governance credential is resolved by the injected store's trusted
    PrincipalResolver. Review objects are integrity contracts, not authentication.
    """

    def __init__(
        self,
        governance_store: SQLiteGovernanceStore,
        *,
        route_a_contracts: Mapping[int, LifecycleContract] | None = None,
        route_b_contracts: Mapping[int, LifecycleContract] | None = None,
        route_c_contracts: Mapping[int, LifecycleContract] | None = None,
        route_c_authorization_service: RouteCExecutionAuthorizationService | None = None,
        route_c_store: Any | None = None,
        lifecycle_policy: LifecycleDecisionPolicy | None = None,
        policy_credential_resolver: Callable[[str], str] | None = None,
    ) -> None:
        if not isinstance(governance_store, SQLiteGovernanceStore):
            raise TypeError("governance_store must be SQLiteGovernanceStore")
        self.governance_store = governance_store
        self.route_a_contracts = dict(route_a_contracts or _route_a_contracts())
        self.route_b_contracts = dict(route_b_contracts or _route_b_contracts())
        self.route_c_contracts = dict(route_c_contracts) if route_c_contracts is not None else _route_c_contracts()
        if route_c_authorization_service is not None and not isinstance(
            route_c_authorization_service, RouteCExecutionAuthorizationService
        ):
            raise TypeError("route_c_authorization_service must be RouteCExecutionAuthorizationService")
        self.route_c_authorization_service = route_c_authorization_service
        self.route_c_store = route_c_store
        if lifecycle_policy is not None and not callable(getattr(lifecycle_policy, "evaluate", None)):
            raise TypeError("lifecycle_policy must implement evaluate()")
        if policy_credential_resolver is not None and not callable(policy_credential_resolver):
            raise TypeError("policy_credential_resolver must be callable")
        if (lifecycle_policy is None) != (policy_credential_resolver is None):
            raise ValueError("lifecycle policy and its trusted credential resolver must be configured together")
        self.lifecycle_policy = lifecycle_policy
        self.policy_credential_resolver = policy_credential_resolver
        if route_c_store is not None:
            from pathlib import Path
            route_c_database = getattr(route_c_store, "database", None)
            governance_database = getattr(governance_store, "database", None)
            if not isinstance(route_c_database, str) or not isinstance(governance_database, str):
                raise ValueError("Route C registry and lifecycle store must expose database paths")
            if route_c_database == ":memory:" or governance_database == ":memory:":
                raise ValueError("Route C registry must use the canonical file-backed SCC database")
            if (Path(route_c_database).expanduser().resolve()
                    != Path(governance_database).expanduser().resolve()):
                raise ValueError("Route C registry must use the canonical SCC database")
        if set(self.route_a_contracts) != set(range(1, 11)):
            raise ValueError("Route A must define contracts for stages 1 through 10")
        if set(self.route_b_contracts) != set(range(1, 8)):
            raise ValueError("Route B must define contracts for stages 1 through 7")
        if self.route_c_contracts is not None and set(self.route_c_contracts) != set(range(1, 13)):
            raise ValueError("Route C must define explicit contracts for stages 1 through 12")

    def authorize_route_c_stage_11(self, **authorization_inputs: Any) -> RouteCAuthorizationResult:
        """Prepare the SCC authorization and intent needed to build final C11.

        This is intentionally a pre-dossier operation: callers use the returned
        references when constructing C11, then submit C11 through advance() for
        its own human review and persisted lifecycle transition.
        """
        if self.route_c_authorization_service is None:
            raise LifecycleServiceError(
                "Route C C11 authorization service is not configured; fail closed"
            )
        try:
            return self.route_c_authorization_service.authorize_c11(**authorization_inputs)
        except (GovernanceError, ValueError, TypeError):
            raise

    def bind_route_c_review_to_decision(self, *, credential: str, review_id: str, decision_id: str) -> None:
        """Bind a persisted review to the exact approved governance ledger decision."""
        if self.route_c_store is None:
            raise LifecycleServiceError("Route C durable registry is not configured; fail closed")
        try:
            review = self.route_c_store.get_review(review_id)
            dossier = self.route_c_store.get_dossier_for_review(review.review_id)
            if dossier.digest_sha256 != review.dossier_digest_sha256:
                raise LifecycleServiceError("review does not match the resolved dossier")
            approval = self.governance_store.authorize_transition(
                credential=credential, decision_id=decision_id,
                project_id=review.project_id, request_id=review.request_id,
                route="C", stage=review.stage,
                dossier_digest_sha256=review.dossier_digest_sha256,
            )
            if approval.decision != "APPROVED" or approval.actor_type not in {"HUMAN", "POLICY"}:
                raise LifecycleServiceError("review binding requires an approved human or SCC policy decision")
            transitions = self.governance_store.list_transitions(
                credential=credential, project_id=review.project_id
            )
            if not any(
                item.get("decision_id") == approval.decision_id
                and item.get("route") == "C"
                and item.get("stage") == review.stage
                and item.get("request_id") == review.request_id
                and item.get("dossier_digest_sha256") == review.dossier_digest_sha256
                and item.get("approval_record_digest_sha256") == approval.record_digest_sha256
                for item in transitions
            ):
                raise LifecycleServiceError("review binding requires the exact persisted lifecycle transition")
            if review.decision not in {"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}:
                raise LifecycleServiceError("only an accepted Route C review can bind to approval")
            self.route_c_store.bind_review_decision(
                review_id=review.review_id, decision_id=approval.decision_id,
                decision_record_digest_sha256=approval.record_digest_sha256,
                created_at=approval.created_at,
            )
        except (GovernanceError, ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Route C review/decision binding failed: {exc}") from exc

    def authorize_route_c_stage_11_from_store(
        self,
        *,
        c6_dossier_id: str,
        c10_dossier_id: str,
        c6_review_id: str,
        c10_review_id: str,
        **authorization_inputs: Any,
    ) -> RouteCAuthorizationResult:
        """Resolve C6/C10 from SCC's immutable registry before C11 authorization."""
        if self.route_c_store is None:
            raise LifecycleServiceError("Route C durable registry is not configured; fail closed")
        try:
            c6_dossier = self.route_c_store.get_dossier(c6_dossier_id)
            c10_dossier = self.route_c_store.get_dossier(c10_dossier_id)
            c6_review = self.route_c_store.get_review(c6_review_id)
            c10_review = self.route_c_store.get_review(c10_review_id)
        except (ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Persisted Route C evidence is invalid: {exc}") from exc
        for stage, dossier, review in (
            (6, c6_dossier, c6_review),
            (10, c10_dossier, c10_review),
        ):
            if dossier.stage != stage:
                raise LifecycleServiceError(f"Expected persisted C{stage} dossier")
            if review.stage != stage or review.dossier_digest_sha256 != dossier.digest_sha256:
                raise LifecycleServiceError(f"C{stage} review does not bind to its persisted dossier")
            if review.decision not in {"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}:
                raise LifecycleServiceError(f"C{stage} review is not an acceptance decision")
        for review, decision_key in ((c6_review, "c6_decision_id"), (c10_review, "c10_decision_id")):
            try:
                binding = self.route_c_store.get_review_decision_binding(review.review_id)
            except (ValueError, TypeError) as exc:
                raise LifecycleServiceError(f"Review {review.review_id} has no persisted governance decision binding") from exc
            if binding.get("decision_id") != authorization_inputs.get(decision_key):
                raise LifecycleServiceError(f"Review {review.review_id} is not bound to the supplied governance decision")
        return self.authorize_route_c_stage_11(
            c6_dossier=c6_dossier,
            c10_dossier=c10_dossier,
            **authorization_inputs,
        )

    @staticmethod
    def _field(value: Any, name: str) -> Any:
        try:
            return getattr(value, name)
        except AttributeError as exc:
            raise LifecycleServiceError(f"lifecycle object is missing {name}") from exc


    def advance_by_policy(
        self, *, route: str, dossier: Any, review: Any,
    ) -> dict[str, Any]:
        """Evaluate a validated lifecycle stage with an internal SCC policy principal.

        The policy credential is resolved server-side and is never accepted from
        an HTTP payload. A policy decision is persisted in the existing SQLite
        governance ledger; only APPROVED decisions create a lifecycle transition.
        """
        if self.lifecycle_policy is None or self.policy_credential_resolver is None:
            raise LifecycleServiceError("internal lifecycle policy is not configured; fail closed")
        normalized_route = route.strip().upper() if isinstance(route, str) else ""
        contracts = {"A": self.route_a_contracts, "B": self.route_b_contracts}
        if normalized_route == "C":
            if self.route_c_contracts is None:
                raise LifecycleServiceError("Route C requires twelve explicit dossier/review contracts")
            contracts["C"] = self.route_c_contracts
        if normalized_route not in contracts:
            raise LifecycleServiceError("route must be A, B or C")
        stage = self._field(dossier, "stage")
        if isinstance(stage, bool) or not isinstance(stage, int):
            raise LifecycleServiceError("dossier stage must be an integer")
        contract = contracts[normalized_route].get(stage)
        if contract is None:
            raise LifecycleServiceError("stage is outside the selected lifecycle route")
        if not contract.verify_dossier(dossier):
            raise LifecycleServiceError("stage dossier failed its contract verifier")
        if not contract.verify_review(review, dossier):
            raise LifecycleServiceError("stage review failed verification or does not match dossier")

        project_id = self._field(dossier, "project_id")
        request_id = self._field(dossier, "request_id")
        digest = self._field(dossier, contract.digest_field)
        review_decision = self._field(review, "decision")
        review_digest = self._field(review, "digest_sha256")
        if not isinstance(digest, str) or len(digest) != 64:
            raise LifecycleServiceError("dossier digest is missing or malformed")
        if not isinstance(review_digest, str) or len(review_digest) != 64:
            raise LifecycleServiceError("review digest is missing or malformed")

        try:
            result = self.lifecycle_policy.evaluate(
                project_id=project_id, request_id=request_id, route=normalized_route,
                stage=stage, dossier_digest_sha256=digest,
                review_decision=review_decision, review_digest_sha256=review_digest,
            )
        except Exception as exc:
            raise LifecycleServiceError(
                f"lifecycle policy evaluation failed: {type(exc).__name__}"
            ) from exc
        policy_decision = self._field(result, "decision")
        policy_version = self._field(result, "policy_version")
        rationale = self._field(result, "rationale")
        if policy_decision not in {"APPROVED", "REJECTED", "RETURNED"}:
            raise LifecycleServiceError("lifecycle policy returned an unsupported decision")
        if not isinstance(policy_version, str) or not policy_version.strip():
            raise LifecycleServiceError("lifecycle policy version is required")
        if not isinstance(rationale, str) or not rationale.strip():
            raise LifecycleServiceError("lifecycle policy rationale is required")
        if policy_decision == "APPROVED" and review_decision not in contract.accepted_decisions:
            raise LifecycleServiceError("policy cannot approve a non-acceptance review")

        scope = {
            "project_id": project_id, "request_id": request_id,
            "route": normalized_route, "stage": stage,
            "dossier_digest_sha256": digest, "review_digest_sha256": review_digest,
            "policy_version": policy_version,
        }
        fingerprint = hashlib.sha256(json.dumps(
            scope, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")).hexdigest()
        decision_key = f"lifecycle-policy-decision:{fingerprint}"
        transition_key = f"lifecycle-policy-transition:{fingerprint}"
        decision_id = f"lpd-{fingerprint[:32]}"
        transition_id = f"lpt-{fingerprint[:32]}"
        try:
            credential = self.policy_credential_resolver(project_id)
        except Exception as exc:
            raise LifecycleServiceError(
                f"trusted lifecycle policy credential resolution failed: {type(exc).__name__}"
            ) from exc
        if not isinstance(credential, str) or not credential.strip():
            raise LifecycleServiceError("trusted SCC policy credential is unavailable")
        try:
            decision = self.governance_store.record_decision(
                credential=credential, decision_id=decision_id,
                idempotency_key=decision_key, project_id=project_id,
                request_id=request_id, route=normalized_route, stage=stage,
                dossier_digest_sha256=digest, decision=policy_decision,
                rationale=f"SCC_POLICY_VERSION:{policy_version}; {rationale}",
            )
            if policy_decision != "APPROVED":
                return {"decision": decision, "transition": None}
            transition = self.governance_store.commit_transition(
                credential=credential, transition_id=transition_id,
                idempotency_key=transition_key, decision_id=decision.decision_id,
                project_id=project_id, request_id=request_id,
                route=normalized_route, stage=stage,
                dossier_digest_sha256=digest,
            )
            return {"decision": decision, "transition": transition}
        except GovernanceError as exc:
            raise LifecycleServiceError(f"internal lifecycle policy could not persist its decision: {exc}") from exc

    def advance(
        self,
        *,
        credential: str,
        route: str,
        dossier: Any,
        review: Any,
        decision_id: str,
        transition_id: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        """Persist a transition only after both contract and governance checks."""
        normalized_route = route.strip().upper() if isinstance(route, str) else ""
        contracts = {"A": self.route_a_contracts, "B": self.route_b_contracts}
        if normalized_route == "C":
            if self.route_c_contracts is None:
                raise LifecycleServiceError("Route C requires twelve explicit dossier/review contracts")
            contracts["C"] = self.route_c_contracts
        if normalized_route not in contracts:
            raise LifecycleServiceError("route must be A, B or C")

        stage = self._field(dossier, "stage")
        if isinstance(stage, bool) or not isinstance(stage, int):
            raise LifecycleServiceError("dossier stage must be an integer")
        contract = contracts[normalized_route].get(stage)
        if contract is None:
            raise LifecycleServiceError("stage is outside the selected lifecycle route")

        if not contract.verify_dossier(dossier):
            raise LifecycleServiceError("stage dossier failed its contract verifier")
        if not contract.verify_review(review, dossier):
            raise LifecycleServiceError("stage review failed verification or does not match dossier")

        decision = self._field(review, "decision")
        if decision not in contract.accepted_decisions:
            raise LifecycleServiceError("stage review is not an acceptance decision")

        project_id = self._field(dossier, "project_id")
        request_id = self._field(dossier, "request_id")
        digest = self._field(dossier, contract.digest_field)
        if not isinstance(digest, str) or len(digest) != 64:
            raise LifecycleServiceError("dossier digest is missing or malformed")

        try:
            return self.governance_store.commit_transition(
                credential=credential,
                transition_id=transition_id,
                idempotency_key=idempotency_key,
                decision_id=decision_id,
                project_id=project_id,
                request_id=request_id,
                route=normalized_route,
                stage=stage,
                dossier_digest_sha256=digest,
            )
        except GovernanceError:
            raise
