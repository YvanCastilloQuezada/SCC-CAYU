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

from .delivery_lifecycle import (
    STAGE_DEFINITIONS, DeliveryStatus, DeliveryReviewDecision, DeliveryMilestone,
    StageDeliveryInput, StageDeliveryDossier, StageDeliveryReview,
    StageDeliveryValidationError, build_stage_delivery_dossier,
    verify_stage_delivery_dossier, record_stage_delivery_review,
    verify_stage_delivery_review, build_stage5_business_plan,
    build_stage6_development, build_stage7_implementation,
    build_stage8_launch, build_stage9_operations, build_stage10_evolution,
)

__all__ += [
    "STAGE_DEFINITIONS", "DeliveryStatus", "DeliveryReviewDecision",
    "DeliveryMilestone", "StageDeliveryInput", "StageDeliveryDossier",
    "StageDeliveryReview", "StageDeliveryValidationError",
    "build_stage_delivery_dossier", "verify_stage_delivery_dossier",
    "record_stage_delivery_review", "verify_stage_delivery_review",
    "build_stage5_business_plan", "build_stage6_development",
    "build_stage7_implementation", "build_stage8_launch",
    "build_stage9_operations", "build_stage10_evolution",
]

from .route_b import (
    RouteBStatus, RouteBDecision, InterventionStrategy, RouteBEvidence,
    RouteBFinding, RouteBChange, RouteBInput, RouteBDossier, RouteBReview,
    RouteBValidationError, build_route_b_dossier, verify_route_b_dossier,
    record_route_b_review, verify_route_b_review,
)

__all__ += [
    "RouteBStatus", "RouteBDecision", "InterventionStrategy", "RouteBEvidence",
    "RouteBFinding", "RouteBChange", "RouteBInput", "RouteBDossier", "RouteBReview",
    "RouteBValidationError", "build_route_b_dossier", "verify_route_b_dossier",
    "record_route_b_review", "verify_route_b_review",
]


from .governance_gate import (
    GovernanceError, Principal, PrincipalResolver, DecisionRecord,
    SQLiteGovernanceStore,
)

__all__ += [
    "GovernanceError", "Principal", "PrincipalResolver", "DecisionRecord",
    "SQLiteGovernanceStore",
]


from .lifecycle_service import (
    LifecycleContract, LifecycleGovernanceService, LifecycleServiceError,
)

__all__ += [
    "LifecycleContract", "LifecycleGovernanceService", "LifecycleServiceError",
]


from .agent_director import (
    AgentDirector, AgentDirectorError, ProjectContext, AgentProfile,
    ContextOverlay, PromptManifest, AgentAssignment, PromptTestResult,
    DirectorDecision,
)

__all__ += [
    "AgentDirector", "AgentDirectorError", "ProjectContext", "AgentProfile",
    "ContextOverlay", "PromptManifest", "AgentAssignment", "PromptTestResult",
    "DirectorDecision",
]


from .dynamic_agents import (
    AgentDefinition, AgentDefinitionError, AgentDefinitionRecord,
    AgentDefinitionFactory, SQLiteAgentDefinitionStore,
)

__all__ += [
    "AgentDefinition", "AgentDefinitionError", "AgentDefinitionRecord",
    "AgentDefinitionFactory", "SQLiteAgentDefinitionStore",
]

from .agent_lifecycle import (
    AgentIntake, AgentLifecycleError, AgentLifecycleRecord,
    SCCDecisionPort, SQLiteAgentLifecycleLedger, SCCAgentLifecycleService,
)

__all__ += [
    "AgentIntake", "AgentLifecycleError", "AgentLifecycleRecord",
    "SCCDecisionPort", "SQLiteAgentLifecycleLedger", "SCCAgentLifecycleService",
]

from .agent_lifecycle import (
    AgentIntake, AgentIntakeRecord, AgentCreationWorkflow, AgentLifecycleError,
    AgentLifecycleRecord, SCCDecisionPort, SQLiteAgentIntakeStore,
    SQLiteAgentLifecycleLedger, SCCAgentLifecycleService,
)

__all__ += [
    "AgentIntake", "AgentIntakeRecord", "AgentCreationWorkflow", "AgentLifecycleError",
    "AgentLifecycleRecord", "SCCDecisionPort", "SQLiteAgentIntakeStore",
    "SQLiteAgentLifecycleLedger", "SCCAgentLifecycleService",
]


from .agent_need_assessment import (
    AgentCandidate, AgentNeedAssessment, AgentNeedAssessmentError, AgentNeedAnalyzer,
)

__all__ += [
    "AgentCandidate", "AgentNeedAssessment", "AgentNeedAssessmentError", "AgentNeedAnalyzer",
]


from .agent_specification import (
    AgentSpecificationError, KnowledgeSource, KnowledgeRequirement,
    MethodRequirement, ToolRequirement, IntegrationRequirement, DataContract,
    QualityMetric, AgentTestCase, AgentTechnicalSpecification, SpecificationRecord,
    SpecificationReview, AgentSpecificationDesigner, SQLiteAgentSpecificationStore,
    AgentProposalWorkflow,
)

__all__ += [
    "AgentSpecificationError", "KnowledgeSource", "KnowledgeRequirement",
    "MethodRequirement", "ToolRequirement", "IntegrationRequirement", "DataContract",
    "QualityMetric", "AgentTestCase", "AgentTechnicalSpecification", "SpecificationRecord",
    "SpecificationReview", "AgentSpecificationDesigner", "SQLiteAgentSpecificationStore",
    "AgentProposalWorkflow",
]


from .agent_team import (
    AgentTeamDesignError, AgentTeamInterface, AgentTeamMember,
    AgentTeamProposal, AgentTeamDesigner,
)

__all__ += [
    "AgentTeamDesignError", "AgentTeamInterface", "AgentTeamMember",
    "AgentTeamProposal", "AgentTeamDesigner",
]


from .competence_evaluation import (
    CompetenceEvaluationError, CompetenceExecutionProfile, CompetenceObservation,
    CompetenceEvaluator, CompetenceTestResult, CompetenceEvaluationReport,
    SQLiteCompetenceReportStore, CompetenceEvaluationRunner,
)

__all__ += [
    "CompetenceEvaluationError", "CompetenceExecutionProfile", "CompetenceObservation",
    "CompetenceEvaluator", "CompetenceTestResult", "CompetenceEvaluationReport",
    "SQLiteCompetenceReportStore", "CompetenceEvaluationRunner",
]


from .model_competence_adapter import (
    ModelExecutionError, ToolExecutionError, ToolExecutor, ModelTransport,
    OpenAICompatibleTransport, JsonFixtureResolver, evaluate_assertions,
    OpenAICompatibleCompetenceEvaluator, SyntheticFHIRBundleValidator,
    SYNTHETIC_FHIR_VALIDATOR_SCHEMA,
)

__all__ += [
    "ModelExecutionError", "ToolExecutionError", "ToolExecutor", "ModelTransport",
    "OpenAICompatibleTransport", "JsonFixtureResolver", "evaluate_assertions",
    "OpenAICompatibleCompetenceEvaluator", "SyntheticFHIRBundleValidator",
    "SYNTHETIC_FHIR_VALIDATOR_SCHEMA",
]


from .opportunity_contract import (
    CONTRACT_ID as OPPORTUNITY_EVALUATION_CONTRACT_ID,
    REQUIRED_OPINIONS as OPPORTUNITY_REQUIRED_OPINIONS,
    OpportunityContractError, build_opportunity_dossier,
    verify_opportunity_dossier,
)

__all__ += [
    "OPPORTUNITY_EVALUATION_CONTRACT_ID", "OPPORTUNITY_REQUIRED_OPINIONS",
    "OpportunityContractError", "build_opportunity_dossier",
    "verify_opportunity_dossier",
]



from .lifecycle_preparation import (
    LifecyclePreparationError, LifecyclePreparationEvidence,
    LifecyclePreparationResult, prepare_lifecycle_work,
)

__all__ += [
    "LifecyclePreparationError", "LifecyclePreparationEvidence",
    "LifecyclePreparationResult", "prepare_lifecycle_work",
]


from .lifecycle_preparation import (
    LifecyclePreparationInputs,
    build_lifecycle_preparation_adapter,
)

__all__ += [
    "LifecyclePreparationInputs",
    "build_lifecycle_preparation_adapter",
]


from .project_intake_store import (
    ProjectIntakeStoreError, SQLiteProjectIntakeStore,
)

__all__ += ["ProjectIntakeStoreError", "SQLiteProjectIntakeStore"]


from .route_a_prefeasibility import (
    PrefeasibilityEvidenceStatus, PrefeasibilityDimensionStatus,
    PrefeasibilityRecommendation, PrefeasibilityReviewDecision,
    PrefeasibilityEvidence, PrefeasibilityDimension, RouteAPrefeasibilityInput,
    RouteAPrefeasibilityDossier, RouteAPrefeasibilityReview,
    RouteAPrefeasibilityError, build_route_a_prefeasibility_dossier,
    record_route_a_prefeasibility_review, verify_route_a_prefeasibility_dossier,
    verify_route_a_prefeasibility_review,
)

__all__ += [
    "PrefeasibilityEvidenceStatus", "PrefeasibilityDimensionStatus",
    "PrefeasibilityRecommendation", "PrefeasibilityReviewDecision",
    "PrefeasibilityEvidence", "PrefeasibilityDimension", "RouteAPrefeasibilityInput",
    "RouteAPrefeasibilityDossier", "RouteAPrefeasibilityReview",
    "RouteAPrefeasibilityError", "build_route_a_prefeasibility_dossier",
    "record_route_a_prefeasibility_review", "verify_route_a_prefeasibility_dossier",
    "verify_route_a_prefeasibility_review",
]

from .route_a_prefeasibility_store import (
    RouteAPrefeasibilityStoreError, SQLiteRouteAPrefeasibilityStore,
)

__all__ += ["RouteAPrefeasibilityStoreError", "SQLiteRouteAPrefeasibilityStore"]



from .impact_analysis import (
    ImpactAssessmentError, ImpactAsset, ImpactChange, ImpactAssessmentInput,
    ImpactAssessment, build_impact_assessment, verify_impact_assessment,
)

__all__ += [
    "ImpactAssessmentError", "ImpactAsset", "ImpactChange", "ImpactAssessmentInput",
    "ImpactAssessment", "build_impact_assessment", "verify_impact_assessment",
]

from .impact_route_adapters import (
    impact_input_from_route_b, impact_input_from_route_c,
    impact_input_from_approved_route_b, impact_input_from_approved_route_c,
)

__all__ += [
    "impact_input_from_route_b", "impact_input_from_route_c",
    "impact_input_from_approved_route_b", "impact_input_from_approved_route_c",
]


from .impact_artifacts import (
    ImpactArtifactError, persist_impact_assessment,
    record_impact_assessment_qcid,
)

__all__ += [
    "ImpactArtifactError", "persist_impact_assessment",
    "record_impact_assessment_qcid",
]
