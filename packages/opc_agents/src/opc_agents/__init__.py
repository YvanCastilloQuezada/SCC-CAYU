"""OPC catalog and SCC-CAYU committee contracts."""
from .registry import AgentRegistry
from .selection import select_specialists
from .cayu_bridge import build_opportunity_review_task
from .committee import OpportunityCommittee, CommitteeResult, CommitteeExecutionError
from .trigger import should_invoke_committee, build_committee_request
from .service import maybe_enqueue_committee, handle_committee_task

__all__ = [
    "AgentRegistry", "select_specialists", "build_opportunity_review_task",
    "OpportunityCommittee", "CommitteeResult", "CommitteeExecutionError",
    "should_invoke_committee", "build_committee_request",
    "maybe_enqueue_committee", "handle_committee_task",
]

from .product_blueprint import (
    BlueprintInput, ProductBlueprint, ProductUser, ProductRequirement,
    ArchitectureComponent, ViabilityAssessment, GateStatus, BlueprintStatus,
    BlueprintValidationError, build_product_blueprint, verify_product_blueprint,
    blueprint_to_dict, ReviewDecision, BlueprintReview, record_blueprint_review,
    verify_blueprint_review, blueprint_review_to_dict,
)

__all__ += [
    "BlueprintInput", "ProductBlueprint", "ProductUser", "ProductRequirement",
    "ArchitectureComponent", "ViabilityAssessment", "GateStatus", "BlueprintStatus",
    "BlueprintValidationError", "build_product_blueprint", "verify_product_blueprint",
    "blueprint_to_dict", "ReviewDecision", "BlueprintReview", "record_blueprint_review",
    "verify_blueprint_review", "blueprint_review_to_dict",
]

from .feasibility import (
    FeasibilityGate, FeasibilityStatus, FeasibilityFinding, DimensionAssessment,
    FeasibilityAlternative, SensitivityCase, FinancialIndicator, FeasibilityInput,
    FeasibilityDossier, FeasibilityValidationError, build_feasibility_dossier,
    verify_feasibility_dossier, feasibility_to_dict, FeasibilityReviewDecision,
    FeasibilityReview, record_feasibility_review, verify_feasibility_review,
    feasibility_review_to_dict,
)

__all__ += [
    "FeasibilityGate", "FeasibilityStatus", "FeasibilityFinding", "DimensionAssessment",
    "FeasibilityAlternative", "SensitivityCase", "FinancialIndicator", "FeasibilityInput",
    "FeasibilityDossier", "FeasibilityValidationError", "build_feasibility_dossier",
    "verify_feasibility_dossier", "feasibility_to_dict", "FeasibilityReviewDecision",
    "FeasibilityReview", "record_feasibility_review", "verify_feasibility_review",
    "feasibility_review_to_dict",
]

from .preinvestment import (
    AssessmentStatus, PreinvestmentStatus, SCCDecision, ReviewDecision as PreinvestmentReviewDecision,
    EvidenceRecord, DimensionAssessment as PreinvestmentDimensionAssessment,
    PreinvestmentInput, PreinvestmentDossier, PreinvestmentReview,
    PreinvestmentValidationError, committee_digest_is_valid, build_preinvestment_dossier,
    verify_preinvestment_dossier, record_preinvestment_review, verify_preinvestment_review,
)

__all__ += [
    "AssessmentStatus", "PreinvestmentStatus", "SCCDecision", "PreinvestmentReviewDecision",
    "EvidenceRecord", "PreinvestmentDimensionAssessment", "PreinvestmentInput",
    "PreinvestmentDossier", "PreinvestmentReview", "PreinvestmentValidationError",
    "committee_digest_is_valid", "build_preinvestment_dossier",
    "verify_preinvestment_dossier", "record_preinvestment_review", "verify_preinvestment_review",
]

from .preliminary_study import (
    FindingStatus, StudyStatus, Stage1Decision, PreliminaryEvidence, PreliminaryFinding,
    PreliminaryStudyInput, PreliminaryStudyDossier, PreliminaryStudyReview,
    PreliminaryStudyValidationError, build_preliminary_study, verify_preliminary_study,
    record_preliminary_study_review, verify_preliminary_study_review,
)

__all__ += [
    "FindingStatus", "StudyStatus", "Stage1Decision", "PreliminaryEvidence",
    "PreliminaryFinding", "PreliminaryStudyInput", "PreliminaryStudyDossier",
    "PreliminaryStudyReview", "PreliminaryStudyValidationError",
    "build_preliminary_study", "verify_preliminary_study",
    "record_preliminary_study_review", "verify_preliminary_study_review",
]
