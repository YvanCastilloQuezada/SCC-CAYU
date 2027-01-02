"""Governed lifecycle contracts for canonical routes A, B and C.

Route A exposes twelve phase slots. A1-A7 use dossier/review contracts; A8-A12 use dedicated authorization, execution, evidence, acceptance and continuity gates.
This service does not execute CAYU tasks or authorize external side effects.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any
from collections.abc import Callable, Mapping

from .delivery_lifecycle import (
    verify_stage_delivery_dossier, verify_stage_delivery_review,
)
from .feasibility import verify_feasibility_dossier, verify_feasibility_review
from .governance_gate import GovernanceError, SQLiteGovernanceStore
from .phase_identity import historical_identity
from .preinvestment import verify_preinvestment_dossier, verify_preinvestment_review
from .preliminary_study import verify_preliminary_study, verify_preliminary_study_review
from .product_blueprint import verify_product_blueprint, verify_blueprint_review
from .route_b import verify_route_b_dossier, verify_route_b_review
from .route_b_store import SQLiteRouteBStore
from .route_c import verify_route_c_dossier, verify_route_c_review
from .route_c_authorization import (
    RouteCAuthorizationResult,
    RouteCExecutionAuthorizationService,
)


class LifecycleServiceError(ValueError):
    """Raised when a lifecycle dossier/review cannot advance."""


@dataclass(frozen=True)
class LifecycleContract:
    verify_dossier: Callable[[Any], bool]
    verify_review: Callable[[Any, Any], bool]
    accepted_decisions: frozenset[str]
    digest_field: str = "digest_sha256"
    gate_kind: str = "DOSSIER_REVIEW"


def build_route_a_lifecycle_service(
    *,
    governance_store: SQLiteGovernanceStore,
    route_a_contracts: Mapping[int, LifecycleContract] | None = None,
    route_b_contracts: Mapping[int, LifecycleContract] | None = None,
) -> LifecycleGovernanceService:
    """Compose Route A lifecycle and all durable Route A registries on one SCC SQLite DB."""
    from .preinvestment_store import SQLitePreinvestmentStore
    from .blueprint_store import SQLiteBlueprintStore
    from .feasibility_store import SQLiteFeasibilityStore
    from .route_a_prefeasibility_store import SQLiteRouteAPrefeasibilityStore

    database = getattr(governance_store, "database", None)
    if not isinstance(database, str) or database == ":memory:":
        raise ValueError("Route A Stage 2 persistence requires the canonical file-backed SCC database")
    return LifecycleGovernanceService(
        governance_store,
        route_a_contracts=route_a_contracts,
        route_b_contracts=route_b_contracts,
        route_a_store=SQLitePreinvestmentStore(database),
        route_a_blueprint_store=SQLiteBlueprintStore(database),
        route_a_feasibility_store=SQLiteFeasibilityStore(database),
        route_a_prefeasibility_store=SQLiteRouteAPrefeasibilityStore(database),
        route_b_store=SQLiteRouteBStore(database),
    )



def build_route_b_lifecycle_service(
    *, governance_store: SQLiteGovernanceStore,
    route_a_contracts: Mapping[int, LifecycleContract] | None = None,
    route_b_contracts: Mapping[int, LifecycleContract] | None = None,
    route_c_contracts: Mapping[int, LifecycleContract] | None = None,
) -> LifecycleGovernanceService:
    """Compose Route B's immutable dossier/review registry on SCC's canonical database."""
    from .route_b_store import SQLiteRouteBStore

    database = getattr(governance_store, "database", None)
    if not isinstance(database, str) or database == ":memory:":
        raise ValueError("Route B persistence requires the canonical file-backed SCC database")
    return LifecycleGovernanceService(
        governance_store,
        route_a_contracts=route_a_contracts,
        route_b_contracts=route_b_contracts,
        route_c_contracts=route_c_contracts,
        route_b_store=SQLiteRouteBStore(database),
    )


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
        # A8-A12 are dedicated governance gates, never generic dossiers.
        8: LifecycleContract(
            lambda _dossier: False, lambda _review, _dossier: False,
            frozenset(), gate_kind="SCC_SNAPSHOT_EXECUTION_AUTHORIZATION",
        ),
        9: LifecycleContract(
            lambda _dossier: False, lambda _review, _dossier: False,
            frozenset(), gate_kind="CAYU_DISPATCH_EXECUTION",
        ),
        10: LifecycleContract(
            lambda _dossier: False, lambda _review, _dossier: False,
            frozenset(), gate_kind="CAYU_RESULTS_EVIDENCE",
        ),
        11: LifecycleContract(
            lambda _dossier: False, lambda _review, _dossier: False,
            frozenset(), gate_kind="INDEPENDENT_QCID_ACCEPTANCE",
        ),
        12: LifecycleContract(
            lambda _dossier: False, lambda _review, _dossier: False,
            frozenset(), gate_kind="REPLANNING_CONTINUITY",
        ),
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
            frozenset({"ACCEPTED"}),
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
) -> LifecycleGovernanceService:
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
        route_b_store=SQLiteRouteBStore(lifecycle_database),
    )


class LifecycleGovernanceService:
    """Validate a historical lifecycle-contract dossier/review and persist its SCC transition.

    Route A exposes twelve canonical contract slots. A1-A10 use dossier/review
    verifiers; A11/A12 are explicit dedicated-gate slots and cannot be advanced
    through the generic dossier/review operation.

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
        route_a_store: Any | None = None,
        route_a_blueprint_store: Any | None = None,
        route_a_feasibility_store: Any | None = None,
        route_a_prefeasibility_store: Any | None = None,
        route_b_store: SQLiteRouteBStore | None = None,
    ) -> None:
        if not isinstance(governance_store, SQLiteGovernanceStore):
            raise TypeError("governance_store must be SQLiteGovernanceStore")
        self.governance_store = governance_store
        self.route_a_contracts = dict(route_a_contracts) if route_a_contracts is not None else _route_a_contracts()
        self.route_b_contracts = dict(route_b_contracts) if route_b_contracts is not None else _route_b_contracts()
        self.route_c_contracts = dict(route_c_contracts) if route_c_contracts is not None else _route_c_contracts()
        if route_c_authorization_service is not None and not isinstance(
            route_c_authorization_service, RouteCExecutionAuthorizationService
        ):
            raise TypeError("route_c_authorization_service must be RouteCExecutionAuthorizationService")
        self.route_c_authorization_service = route_c_authorization_service
        self.route_c_store = route_c_store
        self.route_a_store = route_a_store
        self.route_a_blueprint_store = route_a_blueprint_store
        self.route_a_feasibility_store = route_a_feasibility_store
        self.route_a_prefeasibility_store = route_a_prefeasibility_store
        self.route_b_store = route_b_store
        if route_a_store is not None:
            from pathlib import Path
            route_a_database = getattr(route_a_store, "database", None)
            governance_database = getattr(governance_store, "database", None)
            if not isinstance(route_a_database, str) or not isinstance(governance_database, str):
                raise ValueError("Route A registry and lifecycle store must expose database paths")
            if route_a_database == ":memory:" or governance_database == ":memory:":
                raise ValueError("Route A registry must use the canonical file-backed SCC database")
            if Path(route_a_database).expanduser().resolve() != Path(governance_database).expanduser().resolve():
                raise ValueError("Route A registry must use the canonical SCC database")
        if route_a_blueprint_store is not None:
            from pathlib import Path
            blueprint_database = getattr(route_a_blueprint_store, "database", None)
            governance_database = getattr(governance_store, "database", None)
            if not isinstance(blueprint_database, str) or not isinstance(governance_database, str):
                raise ValueError("Route A Stage 3 registry and lifecycle store must expose database paths")
            if blueprint_database == ":memory:" or governance_database == ":memory:":
                raise ValueError("Route A Stage 3 registry must use the canonical file-backed SCC database")
            if Path(blueprint_database).expanduser().resolve() != Path(governance_database).expanduser().resolve():
                raise ValueError("Route A Stage 3 registry must use the canonical SCC database")
        if route_a_feasibility_store is not None:
            from pathlib import Path
            feasibility_database = getattr(route_a_feasibility_store, "database", None)
            governance_database = getattr(governance_store, "database", None)
            if not isinstance(feasibility_database, str) or not isinstance(governance_database, str):
                raise ValueError("Route A Stage 4 registry and lifecycle store must expose database paths")
            if feasibility_database == ":memory:" or governance_database == ":memory:":
                raise ValueError("Route A Stage 4 registry must use the canonical file-backed SCC database")
            if Path(feasibility_database).expanduser().resolve() != Path(governance_database).expanduser().resolve():
                raise ValueError("Route A Stage 4 registry must use the canonical SCC database")
        if route_a_prefeasibility_store is not None:
            from pathlib import Path
            prefeasibility_database = getattr(route_a_prefeasibility_store, "database", None)
            governance_database = getattr(governance_store, "database", None)
            if not isinstance(prefeasibility_database, str) or not isinstance(governance_database, str):
                raise ValueError("Route A A3 registry and lifecycle store must expose database paths")
            if prefeasibility_database == ":memory:" or governance_database == ":memory:":
                raise ValueError("Route A A3 registry must use the canonical file-backed SCC database")
            if Path(prefeasibility_database).expanduser().resolve() != Path(governance_database).expanduser().resolve():
                raise ValueError("Route A A3 registry must use the canonical SCC database")
        if route_b_store is not None:
            from pathlib import Path
            route_b_database = getattr(route_b_store, "database", None)
            governance_database = getattr(governance_store, "database", None)
            if not isinstance(route_b_database, str) or not isinstance(governance_database, str):
                raise ValueError("Route B registry and lifecycle store must expose database paths")
            if route_b_database == ":memory:" or governance_database == ":memory:":
                raise ValueError("Route B registry must use the canonical file-backed SCC database")
            if Path(route_b_database).expanduser().resolve() != Path(governance_database).expanduser().resolve():
                raise ValueError("Route B registry must use the canonical SCC database")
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
        if set(self.route_a_contracts) != set(range(1, 13)):
            raise ValueError("Route A must define twelve canonical contract slots A1 through A12")
        if self.route_a_contracts[8].gate_kind != "SCC_SNAPSHOT_EXECUTION_AUTHORIZATION":
            raise ValueError("Route A A8 must use the dedicated SCC Snapshot/execution-authorization gate")
        if self.route_a_contracts[9].gate_kind != "CAYU_DISPATCH_EXECUTION":
            raise ValueError("Route A A9 must use the dedicated CAYU dispatch/execution gate")
        if self.route_a_contracts[10].gate_kind != "CAYU_RESULTS_EVIDENCE":
            raise ValueError("Route A A10 must use the dedicated CAYU results/evidence gate")
        if self.route_a_contracts[11].gate_kind != "INDEPENDENT_QCID_ACCEPTANCE":
            raise ValueError("Route A A11 must use the dedicated independent QCID/acceptance gate")
        if self.route_a_contracts[12].gate_kind != "REPLANNING_CONTINUITY":
            raise ValueError("Route A A12 must use the dedicated re-planning/continuity gate")
        if set(self.route_b_contracts) != set(range(1, 8)):
            raise ValueError("Route B must define contracts for stages 1 through 7")
        if self.route_c_contracts is not None and set(self.route_c_contracts) != set(range(1, 13)):
            raise ValueError("Route C must define explicit contracts for stages 1 through 12")

    def persist_route_a_stage2(self, *, dossier_id: str, dossier: Any, review: Any) -> dict[str, str]:
        """Persist the complete typed Stage 2 dossier/review before the SCC transition."""
        if self.route_a_store is None:
            raise LifecycleServiceError("Route A durable registry is not configured; fail closed")
        if getattr(dossier, "stage", None) != 2:
            raise LifecycleServiceError("only a Route A Stage 2 dossier can be persisted here")
        try:
            stored_dossier_id = self.route_a_store.put_dossier(dossier_id, dossier)
            stored_review_id = self.route_a_store.put_review(stored_dossier_id, review)
            return {
                "dossier_id": stored_dossier_id,
                "review_id": stored_review_id,
                "project_id": dossier.project_id,
                "request_id": dossier.request_id,
                "dossier_digest_sha256": dossier.digest_sha256,
                "review_digest_sha256": review.digest_sha256,
            }
        except (ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Route A Stage 2 persistence failed: {exc}") from exc

    def bind_route_a_stage2_review_to_decision(
        self, *, credential: str, review_id: str, decision_id: str,
    ) -> None:
        """Bind the stored Stage 2 review to its exact authenticated SCC transition."""
        if self.route_a_store is None:
            raise LifecycleServiceError("Route A durable registry is not configured; fail closed")
        try:
            review = self.route_a_store.get_review(review_id)
            dossier = self.route_a_store.get_dossier_for_review(review_id)
            if dossier.digest_sha256 != review.dossier_digest_sha256:
                raise LifecycleServiceError("Stage 2 review does not match the resolved dossier")
            approval = self.governance_store.authorize_transition(
                credential=credential, decision_id=decision_id,
                project_id=review.project_id, request_id=review.request_id,
                route="A", stage=2, dossier_digest_sha256=review.dossier_digest_sha256,
            )
            if approval.decision != "APPROVED" or approval.actor_type != "HUMAN":
                raise LifecycleServiceError("Stage 2 binding requires an approved human decision")
            transitions = self.governance_store.list_transitions(
                credential=credential, project_id=review.project_id,
            )
            if not any(
                item.get("decision_id") == approval.decision_id
                and item.get("route") == "A"
                and item.get("stage") == 2
                and item.get("request_id") == review.request_id
                and item.get("dossier_digest_sha256") == review.dossier_digest_sha256
                and item.get("approval_record_digest_sha256") == approval.record_digest_sha256
                for item in transitions
            ):
                raise LifecycleServiceError("Stage 2 binding requires the exact persisted lifecycle transition")
            if review.decision != "APPROVED":
                raise LifecycleServiceError("Stage 3 requires an exact APPROVED Stage 2 review")
            self.route_a_store.bind_review_decision(
                review_id=review.review_id, decision_id=approval.decision_id,
                decision_record_digest_sha256=approval.record_digest_sha256,
                created_at=approval.created_at,
            )
        except (GovernanceError, ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Route A Stage 2 review/decision binding failed: {exc}") from exc

    def resolve_approved_route_a_stage2(
        self, *, credential: str, dossier_id: str, review_id: str, decision_id: str,
    ) -> tuple[Any, Any]:
        """Recover full Stage 2 objects only when the exact human SCC transition is bound."""
        if self.route_a_store is None:
            raise LifecycleServiceError("Route A durable registry is not configured; fail closed")
        try:
            dossier = self.route_a_store.get_dossier(dossier_id)
            review = self.route_a_store.get_review(review_id)
            if (
                review.project_id != dossier.project_id
                or review.request_id != dossier.request_id
                or review.dossier_digest_sha256 != dossier.digest_sha256
                or self.route_a_store.get_dossier_for_review(review_id) != dossier
            ):
                raise LifecycleServiceError("persisted Stage 2 dossier/review identity differs")
            if review.decision != "APPROVED":
                raise LifecycleServiceError("Stage 3 requires an exact APPROVED Stage 2 review")
            binding = self.route_a_store.get_review_decision_binding(review_id)
            if binding.get("decision_id") != decision_id:
                raise LifecycleServiceError("Stage 2 review is not bound to the supplied SCC decision")
            approval = self.governance_store.authorize_transition(
                credential=credential, decision_id=decision_id,
                project_id=dossier.project_id, request_id=dossier.request_id,
                route="A", stage=2, dossier_digest_sha256=dossier.digest_sha256,
            )
            transitions = self.governance_store.list_transitions(
                credential=credential, project_id=dossier.project_id,
            )
            if not any(
                item.get("decision_id") == approval.decision_id
                and item.get("route") == "A"
                and item.get("stage") == 2
                and item.get("request_id") == dossier.request_id
                and item.get("dossier_digest_sha256") == dossier.digest_sha256
                and item.get("approval_record_digest_sha256") == approval.record_digest_sha256
                for item in transitions
            ):
                raise LifecycleServiceError("approved Stage 2 transition is not durably recorded")
            if binding.get("decision_record_digest_sha256") != approval.record_digest_sha256:
                raise LifecycleServiceError("Stage 2 review binding digest differs from SCC decision")
            return dossier, review
        except (GovernanceError, ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"approved Stage 2 recovery failed: {exc}") from exc

    def build_route_a_stage3_blueprint(
        self,
        *,
        credential: str,
        dossier_id: str,
        review_id: str,
        decision_id: str,
        bundle: Any,
        native_input: Any,
    ) -> Any:
        """Build Route A Stage 3 only from the exact durable, SCC-approved Stage 2.

        The caller supplies the remaining native BlueprintInput context. Stage 2
        dossier/review objects are always recovered from the canonical SQLite
        registry after re-verifying the exact human SCC decision and transition;
        caller-supplied Stage 2 objects are never trusted.
        """
        from .product_blueprint import BlueprintInput
        from .specification_route_adapters import adapt_route_a_blueprint

        if not isinstance(native_input, BlueprintInput):
            raise LifecycleServiceError("Route A Stage 3 requires native BlueprintInput")
        dossier, review = self.resolve_approved_route_a_stage2(
            credential=credential,
            dossier_id=dossier_id,
            review_id=review_id,
            decision_id=decision_id,
        )
        if (native_input.project_id, native_input.request_id) != (
            dossier.project_id, dossier.request_id
        ):
            raise LifecycleServiceError(
                "Route A Stage 3 input differs from the recovered Stage 2 project/request"
            )
        bound_input = replace(
            native_input,
            preinvestment_dossier=dossier,
            preinvestment_review=review,
        )
        try:
            return adapt_route_a_blueprint(bundle, bound_input)
        except (TypeError, ValueError) as exc:
            raise LifecycleServiceError(
                f"Route A Stage 3 native Blueprint construction failed: {exc}"
            ) from exc

    def persist_route_a_stage3_blueprint(self, *, blueprint_id: str, blueprint: Any) -> str:
        """Persist a verified native Stage 3 blueprint before SCC review."""
        if self.route_a_blueprint_store is None:
            raise LifecycleServiceError("Route A Stage 3 durable registry is not configured; fail closed")
        if getattr(blueprint, "stage", None) != 3:
            raise LifecycleServiceError("only a Route A Stage 3 blueprint can be persisted here")
        try:
            if not verify_product_blueprint(blueprint):
                raise LifecycleServiceError("Stage 3 blueprint failed integrity verification")
            return self.route_a_blueprint_store.put_blueprint(blueprint_id, blueprint)
        except (ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Route A Stage 3 persistence failed: {exc}") from exc

    def persist_route_a_stage3_review(self, *, blueprint_id: str, review: Any) -> str:
        """Persist a review only when it verifies against the exact stored blueprint."""
        if self.route_a_blueprint_store is None:
            raise LifecycleServiceError("Route A Stage 3 durable registry is not configured; fail closed")
        try:
            return self.route_a_blueprint_store.put_review(blueprint_id, review)
        except (ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Route A Stage 3 review persistence failed: {exc}") from exc

    def bind_route_a_stage3_review_to_decision(
        self, *, credential: str, review_id: str, decision_id: str,
    ) -> None:
        """Bind a stored Stage 3 review to the exact human SCC transition."""
        if self.route_a_blueprint_store is None:
            raise LifecycleServiceError("Route A Stage 3 durable registry is not configured; fail closed")
        try:
            blueprint = self.route_a_blueprint_store.get_blueprint_for_review(review_id)
            review = self.route_a_blueprint_store.get_review(review_id)
            if not verify_blueprint_review(review, blueprint):
                raise LifecycleServiceError("Stage 3 review does not match its stored blueprint")
            if review.decision not in {"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}:
                raise LifecycleServiceError("Stage 3 binding requires an accepted review")
            approval = self.governance_store.authorize_transition(
                credential=credential, decision_id=decision_id,
                project_id=blueprint.project_id, request_id=blueprint.request_id,
                route="A", stage=3, dossier_digest_sha256=blueprint.digest_sha256,
            )
            if approval.decision not in {"APPROVED", "ACCEPTED"} or approval.actor_type != "HUMAN":
                raise LifecycleServiceError("Stage 3 binding requires an approved human SCC decision")
            transitions = self.governance_store.list_transitions(
                credential=credential, project_id=blueprint.project_id,
            )
            if not any(
                item.get("decision_id") == approval.decision_id
                and item.get("route") == "A" and item.get("stage") == 3
                and item.get("request_id") == blueprint.request_id
                and item.get("dossier_digest_sha256") == blueprint.digest_sha256
                and item.get("approval_record_digest_sha256") == approval.record_digest_sha256
                for item in transitions
            ):
                raise LifecycleServiceError("Stage 3 binding requires the exact persisted lifecycle transition")
            self.route_a_blueprint_store.bind_review_decision(
                review_id=review.review_id, decision_id=approval.decision_id,
                decision_record_digest_sha256=approval.record_digest_sha256,
                created_at=approval.created_at,
            )
        except (GovernanceError, ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Route A Stage 3 review/decision binding failed: {exc}") from exc

    def resolve_approved_route_a_stage3(
        self, *, credential: str, blueprint_id: str, review_id: str, decision_id: str,
    ) -> tuple[Any, Any]:
        """Recover Stage 3 only when exact blueprint, review and human transition agree."""
        if self.route_a_blueprint_store is None:
            raise LifecycleServiceError("Route A Stage 3 durable registry is not configured; fail closed")
        try:
            blueprint = self.route_a_blueprint_store.get_blueprint(blueprint_id)
            review = self.route_a_blueprint_store.get_review(review_id)
            if self.route_a_blueprint_store.get_blueprint_for_review(review_id) != blueprint:
                raise LifecycleServiceError("Stage 3 review is bound to a different blueprint")
            if not verify_blueprint_review(review, blueprint):
                raise LifecycleServiceError("Stage 3 review integrity verification failed")
            if review.decision not in {"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}:
                raise LifecycleServiceError("Stage 3 review is not accepted")
            binding = self.route_a_blueprint_store.get_review_decision_binding(review_id)
            if binding.get("decision_id") != decision_id:
                raise LifecycleServiceError("Stage 3 review is not bound to the supplied SCC decision")
            approval = self.governance_store.authorize_transition(
                credential=credential, decision_id=decision_id,
                project_id=blueprint.project_id, request_id=blueprint.request_id,
                route="A", stage=3, dossier_digest_sha256=blueprint.digest_sha256,
            )
            transitions = self.governance_store.list_transitions(
                credential=credential, project_id=blueprint.project_id,
            )
            if not any(
                item.get("decision_id") == approval.decision_id
                and item.get("route") == "A" and item.get("stage") == 3
                and item.get("request_id") == blueprint.request_id
                and item.get("dossier_digest_sha256") == blueprint.digest_sha256
                and item.get("approval_record_digest_sha256") == approval.record_digest_sha256
                for item in transitions
            ):
                raise LifecycleServiceError("approved Stage 3 transition is not durably recorded")
            if binding.get("decision_record_digest_sha256") != approval.record_digest_sha256:
                raise LifecycleServiceError("Stage 3 binding digest differs from SCC decision")
            return blueprint, review
        except (GovernanceError, ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"approved Stage 3 recovery failed: {exc}") from exc

    def build_route_a_stage4_feasibility(
        self,
        *,
        credential: str,
        blueprint_id: str,
        review_id: str,
        decision_id: str,
        native_input: Any,
    ) -> Any:
        """Build Stage 4 only from the exact durable, SCC-approved Stage 3."""
        from .feasibility import FeasibilityInput, build_feasibility_dossier

        if not isinstance(native_input, FeasibilityInput):
            raise LifecycleServiceError("Route A Stage 4 requires native FeasibilityInput")
        blueprint, review = self.resolve_approved_route_a_stage3(
            credential=credential,
            blueprint_id=blueprint_id,
            review_id=review_id,
            decision_id=decision_id,
        )
        if (native_input.project_id, native_input.request_id) != (
            blueprint.project_id, blueprint.request_id
        ):
            raise LifecycleServiceError(
                "Route A Stage 4 input differs from the recovered Stage 3 project/request"
            )
        bound_input = replace(
            native_input, blueprint=blueprint, stage3_review=review,
        )
        try:
            return build_feasibility_dossier(bound_input)
        except (TypeError, ValueError) as exc:
            raise LifecycleServiceError(
                f"Route A Stage 4 native feasibility construction failed: {exc}"
            ) from exc


    def persist_route_a_a3_prefeasibility(self, *, dossier_id: str, dossier: Any) -> str:
        """Persist the enterprise A3 pref feasibility dossier after contract verification."""
        if self.route_a_prefeasibility_store is None:
            raise LifecycleServiceError("Route A A3 durable registry is not configured; fail closed")
        from .route_a_prefeasibility import verify_route_a_prefeasibility_dossier
        if not verify_route_a_prefeasibility_dossier(dossier):
            raise LifecycleServiceError("only a verified enterprise A3 pref feasibility dossier can be persisted")
        try:
            return self.route_a_prefeasibility_store.put_dossier(dossier_id, dossier)
        except (ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Route A A3 persistence failed: {exc}") from exc

    def persist_route_a_a3_review(self, *, dossier_id: str, review: Any) -> str:
        """Persist an A3 review against its exact durable dossier."""
        if self.route_a_prefeasibility_store is None:
            raise LifecycleServiceError("Route A A3 durable registry is not configured; fail closed")
        try:
            return self.route_a_prefeasibility_store.put_review(dossier_id, review)
        except (ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Route A A3 review persistence failed: {exc}") from exc

    def bind_route_a_a3_review_to_decision(
        self, *, credential: str, review_id: str, decision_id: str,
    ) -> None:
        """Bind A3 review to an exact human SCC approval and A3 lifecycle transition."""
        if self.route_a_prefeasibility_store is None:
            raise LifecycleServiceError("Route A A3 durable registry is not configured; fail closed")
        from .route_a_prefeasibility import verify_route_a_prefeasibility_review
        try:
            dossier = self.route_a_prefeasibility_store.get_dossier_for_review(review_id)
            review = self.route_a_prefeasibility_store.get_review(review_id)
            if not verify_route_a_prefeasibility_review(review, dossier):
                raise LifecycleServiceError("A3 review does not match its stored dossier")
            if review.decision not in {"APPROVED", "APPROVED_WITH_CONDITIONS"}:
                raise LifecycleServiceError("A3 binding requires an approved review")
            approval = self.governance_store.authorize_transition(
                credential=credential, decision_id=decision_id,
                project_id=dossier.project_id, request_id=dossier.request_id,
                route="A", stage=3, dossier_digest_sha256=dossier.digest_sha256,
            )
            if approval.decision != "APPROVED" or approval.actor_type != "HUMAN":
                raise LifecycleServiceError("A3 binding requires an approved human SCC decision")
            transitions = self.governance_store.list_transitions(
                credential=credential, project_id=dossier.project_id,
            )
            if not any(
                item.get("decision_id") == approval.decision_id
                and item.get("route") == "A" and item.get("stage") == 3
                and item.get("request_id") == dossier.request_id
                and item.get("dossier_digest_sha256") == dossier.digest_sha256
                and item.get("approval_record_digest_sha256") == approval.record_digest_sha256
                for item in transitions
            ):
                raise LifecycleServiceError("A3 binding requires the exact persisted SCC transition")
            self.route_a_prefeasibility_store.bind_review_decision(
                review_id=review.review_id, decision_id=approval.decision_id,
                decision_record_digest_sha256=approval.record_digest_sha256,
                created_at=approval.created_at,
            )
        except (GovernanceError, ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Route A A3 review/decision binding failed: {exc}") from exc

    def resolve_approved_route_a_a3(
        self, *, credential: str, dossier_id: str, review_id: str, decision_id: str,
    ) -> tuple[Any, Any]:
        """Recover A3 only when dossier, review, human approval and transition agree."""
        if self.route_a_prefeasibility_store is None:
            raise LifecycleServiceError("Route A A3 durable registry is not configured; fail closed")
        from .route_a_prefeasibility import verify_route_a_prefeasibility_review
        try:
            dossier = self.route_a_prefeasibility_store.get_dossier(dossier_id)
            review = self.route_a_prefeasibility_store.get_review(review_id)
            if self.route_a_prefeasibility_store.get_dossier_for_review(review_id) != dossier:
                raise LifecycleServiceError("A3 review is bound to a different dossier")
            if not verify_route_a_prefeasibility_review(review, dossier):
                raise LifecycleServiceError("A3 review integrity verification failed")
            if review.decision not in {"APPROVED", "APPROVED_WITH_CONDITIONS"}:
                raise LifecycleServiceError("A3 review is not approved")
            binding = self.route_a_prefeasibility_store.get_review_decision_binding(review_id)
            if binding.get("decision_id") != decision_id:
                raise LifecycleServiceError("A3 review is not bound to the supplied SCC decision")
            approval = self.governance_store.authorize_transition(
                credential=credential, decision_id=decision_id,
                project_id=dossier.project_id, request_id=dossier.request_id,
                route="A", stage=3, dossier_digest_sha256=dossier.digest_sha256,
            )
            if approval.decision != "APPROVED" or approval.actor_type != "HUMAN":
                raise LifecycleServiceError("A3 recovery requires the exact approved human SCC decision")
            transitions = self.governance_store.list_transitions(
                credential=credential, project_id=dossier.project_id,
            )
            if not any(
                item.get("decision_id") == approval.decision_id
                and item.get("route") == "A" and item.get("stage") == 3
                and item.get("request_id") == dossier.request_id
                and item.get("dossier_digest_sha256") == dossier.digest_sha256
                and item.get("approval_record_digest_sha256") == approval.record_digest_sha256
                for item in transitions
            ):
                raise LifecycleServiceError("approved A3 transition is not durably recorded")
            if binding.get("decision_record_digest_sha256") != approval.record_digest_sha256:
                raise LifecycleServiceError("A3 binding digest differs from SCC decision")
            return dossier, review
        except (GovernanceError, ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"approved Route A A3 recovery failed: {exc}") from exc

    def persist_route_a_stage4_feasibility(self, *, dossier_id: str, dossier: Any) -> str:
        """Persist verified Stage 4 feasibility evidence before SCC review."""
        if self.route_a_feasibility_store is None:
            raise LifecycleServiceError("Route A Stage 4 durable registry is not configured; fail closed")
        if getattr(dossier, "stage", None) != 4 or not verify_feasibility_dossier(dossier):
            raise LifecycleServiceError("only a verified Route A Stage 4 dossier can be persisted")
        try:
            return self.route_a_feasibility_store.put_dossier(dossier_id, dossier)
        except (ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Route A Stage 4 persistence failed: {exc}") from exc

    def persist_route_a_stage4_review(self, *, dossier_id: str, review: Any) -> str:
        """Persist a Stage 4 review against its exact stored dossier."""
        if self.route_a_feasibility_store is None:
            raise LifecycleServiceError("Route A Stage 4 durable registry is not configured; fail closed")
        try:
            return self.route_a_feasibility_store.put_review(dossier_id, review)
        except (ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Route A Stage 4 review persistence failed: {exc}") from exc

    def bind_route_a_stage4_review_to_decision(
        self, *, credential: str, review_id: str, decision_id: str,
    ) -> None:
        """Bind Stage 4 review to its exact durable human SCC decision and transition."""
        if self.route_a_feasibility_store is None:
            raise LifecycleServiceError("Route A Stage 4 durable registry is not configured; fail closed")
        try:
            dossier = self.route_a_feasibility_store.get_dossier_for_review(review_id)
            review = self.route_a_feasibility_store.get_review(review_id)
            if not verify_feasibility_review(review, dossier):
                raise LifecycleServiceError("Stage 4 review does not match its stored dossier")
            if review.decision not in {"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}:
                raise LifecycleServiceError("Stage 4 binding requires an accepted review")
            approval = self.governance_store.authorize_transition(
                credential=credential, decision_id=decision_id,
                project_id=dossier.project_id, request_id=dossier.request_id,
                route="A", stage=4, dossier_digest_sha256=dossier.digest_sha256,
            )
            if approval.decision not in {"APPROVED", "ACCEPTED"} or approval.actor_type != "HUMAN":
                raise LifecycleServiceError("Stage 4 binding requires an approved human SCC decision")
            transitions = self.governance_store.list_transitions(
                credential=credential, project_id=dossier.project_id,
            )
            if not any(
                item.get("decision_id") == approval.decision_id
                and item.get("route") == "A" and item.get("stage") == 4
                and item.get("request_id") == dossier.request_id
                and item.get("dossier_digest_sha256") == dossier.digest_sha256
                and item.get("approval_record_digest_sha256") == approval.record_digest_sha256
                for item in transitions
            ):
                raise LifecycleServiceError("Stage 4 binding requires the exact persisted lifecycle transition")
            self.route_a_feasibility_store.bind_review_decision(
                review_id=review.review_id, decision_id=approval.decision_id,
                decision_record_digest_sha256=approval.record_digest_sha256,
                created_at=approval.created_at,
            )
        except (GovernanceError, ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"Route A Stage 4 review/decision binding failed: {exc}") from exc

    def resolve_approved_route_a_stage4(
        self, *, credential: str, dossier_id: str, review_id: str, decision_id: str,
    ) -> tuple[Any, Any]:
        """Recover Stage 4 only when exact dossier, review and human SCC transition agree."""
        if self.route_a_feasibility_store is None:
            raise LifecycleServiceError("Route A Stage 4 durable registry is not configured; fail closed")
        try:
            dossier = self.route_a_feasibility_store.get_dossier(dossier_id)
            review = self.route_a_feasibility_store.get_review(review_id)
            if self.route_a_feasibility_store.get_dossier_for_review(review_id) != dossier:
                raise LifecycleServiceError("Stage 4 review is bound to a different dossier")
            if not verify_feasibility_review(review, dossier):
                raise LifecycleServiceError("Stage 4 review integrity verification failed")
            if review.decision not in {"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}:
                raise LifecycleServiceError("Stage 4 review is not accepted")
            binding = self.route_a_feasibility_store.get_review_decision_binding(review_id)
            if binding.get("decision_id") != decision_id:
                raise LifecycleServiceError("Stage 4 review is not bound to the supplied SCC decision")
            approval = self.governance_store.authorize_transition(
                credential=credential, decision_id=decision_id,
                project_id=dossier.project_id, request_id=dossier.request_id,
                route="A", stage=4, dossier_digest_sha256=dossier.digest_sha256,
            )
            if approval.actor_type != "HUMAN" or approval.decision not in {"APPROVED", "ACCEPTED"}:
                raise LifecycleServiceError("Stage 4 recovery requires the exact approved human SCC decision")
            transitions = self.governance_store.list_transitions(
                credential=credential, project_id=dossier.project_id,
            )
            if not any(
                item.get("decision_id") == approval.decision_id
                and item.get("route") == "A" and item.get("stage") == 4
                and item.get("request_id") == dossier.request_id
                and item.get("dossier_digest_sha256") == dossier.digest_sha256
                and item.get("approval_record_digest_sha256") == approval.record_digest_sha256
                for item in transitions
            ):
                raise LifecycleServiceError("approved Stage 4 transition is not durably recorded")
            if binding.get("decision_record_digest_sha256") != approval.record_digest_sha256:
                raise LifecycleServiceError("Stage 4 binding digest differs from SCC decision")
            return dossier, review
        except (GovernanceError, ValueError, TypeError) as exc:
            raise LifecycleServiceError(f"approved Stage 4 recovery failed: {exc}") from exc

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
        """Bind a persisted review to the exact approved human ledger decision."""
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
            if approval.decision != "APPROVED" or approval.actor_type != "HUMAN":
                raise LifecycleServiceError("review binding requires an approved human decision")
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

    def resolve_approved_route_b_stage(
        self, *, credential: str, review_id: str,
    ) -> dict[str, Any]:
        """Resolve B evidence only when its immutable review binding matches SCC's ledger."""
        if self.route_b_store is None:
            raise LifecycleServiceError("Route B durable registry is not configured; fail closed")
        try:
            review = self.route_b_store.get_review(review_id)
            dossier = self.route_b_store.get_dossier_for_review(review_id)
            if not verify_route_b_dossier(dossier) or not verify_route_b_review(review, dossier):
                raise LifecycleServiceError("persisted Route B dossier/review integrity failed")
            if review.decision not in {"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}:
                raise LifecycleServiceError("Route B review is not an acceptance decision")
            binding = self.route_b_store.get_review_decision_binding(review_id)
            decision = self.governance_store.authorize_transition(
                credential=credential, decision_id=binding["decision_id"],
                project_id=review.project_id, request_id=review.request_id,
                route="B", stage=review.stage,
                dossier_digest_sha256=dossier.digest_sha256,
            )
            if decision.decision != "APPROVED" or decision.actor_type != "HUMAN":
                raise LifecycleServiceError("Route B binding has no exact approved human SCC decision")
            if decision.record_digest_sha256 != binding["decision_record_digest_sha256"]:
                raise LifecycleServiceError("Route B binding decision digest does not match SCC ledger")
            transitions = self.governance_store.list_transitions(
                credential=credential, project_id=review.project_id,
            )
            transition = next((
                item for item in transitions
                if item.get("decision_id") == decision.decision_id
                and item.get("route") == "B"
                and item.get("stage") == review.stage
                and item.get("request_id") == review.request_id
                and item.get("dossier_digest_sha256") == dossier.digest_sha256
                and item.get("approval_record_digest_sha256") == decision.record_digest_sha256
            ), None)
            if transition is None:
                raise LifecycleServiceError("Route B evidence has no exact persisted SCC lifecycle transition")
            return {
                "route": "B", "stage": review.stage, "dossier": dossier,
                "review": review, "binding": binding, "decision": decision,
                "transition": transition,
            }
        except (GovernanceError, ValueError, TypeError) as exc:
            if isinstance(exc, LifecycleServiceError):
                raise
            raise LifecycleServiceError(f"Route B approved evidence resolution failed: {exc}") from exc

    @staticmethod
    def _field(value: Any, name: str) -> Any:
        try:
            return getattr(value, name)
        except AttributeError as exc:
            raise LifecycleServiceError(f"lifecycle object is missing {name}") from exc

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
        if normalized_route == "A" and contract.gate_kind != "DOSSIER_REVIEW":
            gate = {8: "A8 SCC Snapshot authorization", 9: "A9 CAYU dispatch and execution", 10: "A10 CAYU results and evidence", 11: "A11 independent QCID verification and acceptance", 12: "A12 re-planning and continuity"}.get(stage, f"A{stage} dedicated governance gate")
            raise LifecycleServiceError(
                f"Route A {gate} must use its dedicated SCC governance gate; generic advance() is prohibited"
            )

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

        route_b_review_id = route_c_review_id = None
        if normalized_route in {"B", "C"}:
            # Validate the exact human decision before persisting domain records.
            # commit_transition repeats this check under its own transaction.
            self.governance_store.authorize_transition(
                credential=credential, decision_id=decision_id,
                project_id=project_id, request_id=request_id,
                route=normalized_route, stage=stage,
                dossier_digest_sha256=digest,
            )
            if not hasattr(dossier, "digest_sha256") or not hasattr(review, "review_id"):
                raise LifecycleServiceError(
                    f"Route {normalized_route} dossier and review identities are required"
                )
            if normalized_route == "B":
                if self.route_b_store is None:
                    raise LifecycleServiceError("Route B durable registry is not configured; fail closed")
                route_b_dossier_id = f"route-b:{project_id}:{request_id}:B{stage}:{digest}"
                route_b_review_id = review.review_id
                try:
                    self.route_b_store.put_dossier(route_b_dossier_id, dossier)
                    self.route_b_store.put_review(route_b_dossier_id, review)
                except (ValueError, TypeError) as exc:
                    raise LifecycleServiceError(
                        f"Route B durable evidence persistence failed: {exc}"
                    ) from exc
            else:
                if self.route_c_store is None:
                    raise LifecycleServiceError("Route C durable registry is not configured; fail closed")
                route_c_dossier_id = f"route-c:{project_id}:{request_id}:C{stage}:{digest}"
                route_c_review_id = review.review_id
                try:
                    self.route_c_store.put_dossier(route_c_dossier_id, dossier)
                    self.route_c_store.put_review(route_c_dossier_id, review)
                except (ValueError, TypeError) as exc:
                    raise LifecycleServiceError(
                        f"Route C durable evidence persistence failed: {exc}"
                    ) from exc

        try:
            transition = self.governance_store.commit_transition(
                credential=credential,
                transition_id=transition_id,
                idempotency_key=idempotency_key,
                decision_id=decision_id,
                project_id=project_id,
                request_id=request_id,
                route=normalized_route,
                stage=stage,
                dossier_digest_sha256=digest,
                phase_id=historical_identity(normalized_route, stage).phase_id,
                sequence_id=historical_identity(normalized_route, stage).sequence_id,
            )
            if normalized_route == "B":
                self.route_b_store.bind_review_decision(
                    review_id=route_b_review_id,
                    decision_id=decision_id,
                    decision_record_digest_sha256=transition["approval_record_digest_sha256"],
                    created_at=transition["created_at"],
                )
            elif normalized_route == "C":
                self.route_c_store.bind_review_decision(
                    review_id=route_c_review_id,
                    decision_id=decision_id,
                    decision_record_digest_sha256=transition["approval_record_digest_sha256"],
                    created_at=transition["created_at"],
                )
            return transition
        except GovernanceError:
            raise
        except (ValueError, TypeError) as exc:
            raise LifecycleServiceError(
                f"lifecycle transition evidence binding requires reconciliation: {exc}"
            ) from exc
