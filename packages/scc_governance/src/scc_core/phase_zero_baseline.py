"""Phase 0 baseline: explicit map of P1-P10 to canonical SCC-CAYU owners.

Entries record source locations found in the integration baseline. They are
navigation and planning metadata, not runtime discovery and not proof that a
capability is accepted end-to-end.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Final


class BaselineDisposition(StrEnum):
    REUSE = "REUSE"
    EXTEND = "EXTEND"
    VERIFY = "VERIFY"
    GAP = "GAP"


@dataclass(frozen=True, slots=True)
class CanonicalAsset:
    path: str
    responsibility: str
    disposition: BaselineDisposition


@dataclass(frozen=True, slots=True)
class ProgrammeBaseline:
    capability_id: str
    canonical_owner: str
    assets: tuple[CanonicalAsset, ...]
    phase_zero_finding: str
    next_increment: str


BASELINE: Final[tuple[ProgrammeBaseline, ...]] = (
    ProgrammeBaseline(
        "P1", "SCC intake and project governance",
        (CanonicalAsset("packages/opc_agents/src/opc_agents/project_intake.py",
                        "Deterministic project-kind classification and A/B/C route selection",
                        BaselineDisposition.REUSE),
         CanonicalAsset("packages/scc_governance/src/scc_core/store.py",
                        "Canonical SCC SQLite project persistence",
                        BaselineDisposition.EXTEND)),
        "ProjectIntake is a routing/classification contract, not a durable request registry. "
        "Do not duplicate route selection or create a second database.",
        "Define a durable request record and idempotency boundary in the existing SCC store."),
    ProgrammeBaseline(
        "P2", "OPC lifecycle service and route contracts",
        (CanonicalAsset("packages/opc_agents/src/opc_agents/lifecycle_service.py",
                        "Composes canonical A/B/C lifecycle contracts and gates",
                        BaselineDisposition.REUSE),
         CanonicalAsset("packages/opc_agents/src/opc_agents/route_b.py",
                        "Seven-stage Route B dossier/review contract",
                        BaselineDisposition.VERIFY),
         CanonicalAsset("packages/opc_agents/src/opc_agents/route_c.py",
                        "Twelve-stage Route C integrated dossier/review contract",
                        BaselineDisposition.VERIFY)),
        "A/B/C contract families and lifecycle composition already exist. Missing work is "
        "conformance/coverage proof and any demonstrated seam, not a replacement router.",
        "Build a contract-to-stage conformance matrix and focused transition tests."),
    ProgrammeBaseline(
        "P3", "Existing product baseline and route B/C engineering contracts",
        (CanonicalAsset("packages/opc_agents/src/opc_agents/route_b.py",
                        "Existing-product diagnosis, changes, evidence and acceptance",
                        BaselineDisposition.EXTEND),
         CanonicalAsset("packages/opc_agents/src/opc_agents/route_c.py",
                        "Hybrid workstream and integrated interface baseline",
                        BaselineDisposition.EXTEND)),
        "No dedicated impact-analysis implementation was found in the indexed source search. "
        "Route B/C already expose relevant evidence and change boundaries.",
        "Specify impact assessment against a versioned baseline before adding an engine."),
    ProgrammeBaseline(
        "P4", "CAYU 0.28.0 native task/worker lifecycle",
        (CanonicalAsset("packages/opc_agents/src/opc_agents/scc_authorization.py",
                        "SCC authorization identity and execution scope",
                        BaselineDisposition.REUSE),
         CanonicalAsset("SCC-CAYU-INTEGRATION-CONTRACT.md",
                        "Cross-service outage and bounded execution rules",
                        BaselineDisposition.VERIFY)),
        "Active-execution recovery remains a known gap. Do not add a parallel worker or "
        "bypass CAYU restartability constraints.",
        "Inspect native task lease/fencing and establish a supported recoverability contract."),
    ProgrammeBaseline(
        "P5", "SCC identity, policy and exact authorization",
        (CanonicalAsset("packages/opc_agents/src/opc_agents/scc_authorization.py",
                        "Verified SCC authorization binding",
                        BaselineDisposition.REUSE),
         CanonicalAsset("GOVERNANCE.md",
                        "Exact snapshot authorization, workload identity and idempotency rules",
                        BaselineDisposition.REUSE)),
        "Security foundations exist; Zero Trust maturity requires systematic boundary and "
        "negative-test coverage, not replacement credentials.",
        "Map every sensitive boundary to authenticated identity, audience, scope and denial tests."),
    ProgrammeBaseline(
        "P6", "Existing SCC/CAYU workflow and specification interfaces",
        (CanonicalAsset("00-SCC-CAYU-REFINAL.md",
                        "Architectural and capability governance",
                        BaselineDisposition.REUSE),
         CanonicalAsset("packages/opc_agents/src/opc_agents/cayu_specification_workflow.py",
                        "Native specification contribution workflow",
                        BaselineDisposition.EXTEND)),
        "Five GitHub repositories are capability references, not deployable runtime dependencies.",
        "Map each reference capability to an existing interface and add conformance tests."),
    ProgrammeBaseline(
        "P7", "Existing SCC audit, lifecycle and cockpit observability",
        (CanonicalAsset("docs/SCC_CAYU_COCKPIT_LIFECYCLE_OBSERVABILITY.md",
                        "Lifecycle and live execution observability design",
                        BaselineDisposition.VERIFY),
         CanonicalAsset("packages/scc_governance/src/scc_core/quality_director.py",
                        "Persistent QCID quality evidence and independent verification",
                        BaselineDisposition.REUSE)),
        "Observability design and audit/QCID evidence exist; end-to-end correlation and "
        "operational dashboards still need evidence.",
        "Define a shared correlation envelope and verify its propagation through one flow."),
    ProgrammeBaseline(
        "P8", "Repository CI and canonical package test suites",
        (CanonicalAsset("packages/scc_governance/tests",
                        "SCC governance test suite",
                        BaselineDisposition.REUSE),
         CanonicalAsset("packages/opc_agents/tests",
                        "OPC agents contract and lifecycle tests",
                        BaselineDisposition.REUSE)),
        "Existing tests and CI are the quality substrate. Evidence must be tied to the tested SHA.",
        "Define risk-to-suite mapping and fail-closed reporting for skips and xfails."),
    ProgrammeBaseline(
        "P9", "Existing SCC-CAYU Cockpit",
        (CanonicalAsset("cockpit/README.md",
                        "Browser-only operator cockpit prototype",
                        BaselineDisposition.EXTEND),
         CanonicalAsset("docs/SCC_CAYU_COCKPIT.md",
                        "Functional cockpit structure",
                        BaselineDisposition.REUSE)),
        "A cockpit prototype and functional model exist; do not build another frontend.",
        "Trace each view/action to its canonical API, identity policy and source of truth."),
    ProgrammeBaseline(
        "P10", "Independent quality/security/maturity assessment",
        (CanonicalAsset("GOVERNANCE.md",
                        "Governance invariants and control expectations",
                        BaselineDisposition.REUSE),
         CanonicalAsset("docs/PROGRAM_P1_P10_WORLD_CLASS_EXCELLENCE.md",
                        "P1-P10 acceptance criteria and evidence discipline",
                        BaselineDisposition.EXTEND)),
        "A maturity assessment matrix is not established by this programme catalogue.",
        "Create evidence-based control criteria and independent review boundaries."),
)


def get_baseline(capability_id: str) -> ProgrammeBaseline:
    for entry in BASELINE:
        if entry.capability_id == capability_id:
            return entry
    raise KeyError(f"unknown baseline capability: {capability_id}")


def validate_baseline() -> None:
    expected = tuple(f"P{number}" for number in range(1, 11))
    actual = tuple(item.capability_id for item in BASELINE)
    if actual != expected:
        raise ValueError(f"baseline must cover exactly P1-P10; got {actual!r}")
    for entry in BASELINE:
        if not entry.assets:
            raise ValueError(f"{entry.capability_id} must reference at least one canonical asset")
        paths = tuple(asset.path for asset in entry.assets)
        if len(paths) != len(set(paths)):
            raise ValueError(f"{entry.capability_id} contains duplicate asset paths")
