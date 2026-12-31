from __future__ import annotations

import asyncio
import hashlib
import json
from types import SimpleNamespace

import pytest

from operations import specification_service


def test_application_entrypoint_uses_environment_workload_client_and_existing_coordinator(monkeypatch):
    async def fake_readback(artifact_id):
        return {
            "artifact_id": artifact_id,
            "project_id": "project-01",
            "artifact_type": "REQUIREMENTS_SPECIFICATION",
            "content": {"requirements": []},
            "content_digest_sha256": "a" * 64,
            "evidence_refs": ["evidence:bundle:01"],
            "review_status": "DRAFT",
        }
    client = SimpleNamespace(get_design_artifact=fake_readback)
    captured = {}

    monkeypatch.setattr(
        specification_service.SCCDispatchClient,
        "from_environment",
        classmethod(lambda cls: client),
    )

    async def fake_execute(app, plan, **kwargs):
        captured.update(app=app, plan=plan, kwargs=kwargs)
        return {
            "contract": "scc.specification.publication-receipt.v1",
            "scc_design_artifact_id": "design-artifact-01",
            "scc_design_artifact_persisted": True,
            "scc_design_artifact_readback_verified": True,
            "project_id": "project-01",
            "scc_design_artifact_content_digest_sha256": "a" * 64,
            "scc_design_artifact_evidence_refs": ["evidence:bundle:01"],
            "approval_granted": False,
            "snapshot_created": False,
            "execution_authorized": False,
        }

    monkeypatch.setattr(specification_service, "execute_specification_plan", fake_execute)
    app, plan = object(), SimpleNamespace(contract="scc.specification.prompt_plan.v1")

    receipt = asyncio.run(
        specification_service.execute_specification_engineering(
            app, plan, timeout_seconds=17, poll_interval_seconds=0.5
        )
    )

    assert captured["app"] is app
    assert captured["plan"] is plan
    assert captured["kwargs"]["scc_design_client"] is client
    assert captured["kwargs"]["timeout_seconds"] == 17
    assert captured["kwargs"]["poll_interval_seconds"] == 0.5
    assert receipt["scc_design_artifact_id"] == "design-artifact-01"


def test_application_entrypoint_accepts_explicit_client_without_constructing_credentials(monkeypatch):
    async def fake_readback(artifact_id):
        return {
            "artifact_id": artifact_id,
            "project_id": "project-01",
            "artifact_type": "REQUIREMENTS_SPECIFICATION",
            "content": {"requirements": []},
            "content_digest_sha256": "a" * 64,
            "evidence_refs": ["evidence:bundle:01"],
            "review_status": "DRAFT",
        }
    client = SimpleNamespace(get_design_artifact=fake_readback)
    captured = {}

    def forbidden_environment_client(cls):
        raise AssertionError("injected client must bypass environment construction")

    monkeypatch.setattr(
        specification_service.SCCDispatchClient,
        "from_environment",
        classmethod(forbidden_environment_client),
    )

    async def fake_execute(app, plan, **kwargs):
        captured.update(kwargs)
        return {
            "scc_design_artifact_id": "design-artifact-02",
            "scc_design_artifact_persisted": True,
            "scc_design_artifact_readback_verified": True,
            "project_id": "project-01",
            "scc_design_artifact_content_digest_sha256": "a" * 64,
            "scc_design_artifact_evidence_refs": ["evidence:bundle:01"],
            "approval_granted": False,
            "snapshot_created": False,
            "execution_authorized": False,
        }

    monkeypatch.setattr(specification_service, "execute_specification_plan", fake_execute)
    asyncio.run(
        specification_service.execute_specification_engineering(
            object(), object(), scc_design_client=client
        )
    )
    assert captured["scc_design_client"] is client


@pytest.mark.parametrize(
    "receipt",
    [
        {
            "scc_design_artifact_id": None,
            "scc_design_artifact_persisted": False,
            "approval_granted": False,
            "snapshot_created": False,
            "execution_authorized": False,
        },
        {
            "scc_design_artifact_id": "design-artifact-03",
            "scc_design_artifact_persisted": True,
            "approval_granted": True,
            "snapshot_created": False,
            "execution_authorized": False,
        },
    ],
)
def test_application_entrypoint_fails_closed_when_scc_persistence_or_governance_boundary_is_invalid(
    monkeypatch, receipt
):
    async def fake_execute(app, plan, **kwargs):
        return receipt

    monkeypatch.setattr(specification_service, "execute_specification_plan", fake_execute)
    monkeypatch.setattr(
        specification_service.SCCDispatchClient,
        "from_environment",
        classmethod(lambda cls: object()),
    )

    with pytest.raises(specification_service.SpecificationCoordinationError):
        asyncio.run(
            specification_service.execute_specification_engineering(object(), object())
        )



def test_project_director_handoff_compiles_then_executes_the_exact_plan(monkeypatch):
    context = object()
    sections = (object(),)
    director = object()
    plan = object()
    app = object()
    client = object()
    calls = {}

    def fake_compile(actual_context, route, actual_sections, **kwargs):
        calls["compile"] = (actual_context, route, actual_sections, kwargs)
        return plan

    async def fake_execute(actual_app, actual_plan, **kwargs):
        calls["execute"] = (actual_app, actual_plan, kwargs)
        return {"artifact_id": "bundle-01"}

    monkeypatch.setattr(
        specification_service, "compile_specification_prompt_plan", fake_compile
    )
    monkeypatch.setattr(
        specification_service, "execute_specification_engineering", fake_execute
    )

    receipt = asyncio.run(
        specification_service.compile_and_execute_specification_engineering(
            app,
            context=context,
            route="B",
            sections=sections,
            model_profile_ref="model-profile:v1",
            policy_ref="policy:v1",
            tools_ref="tools:v1",
            director=director,
            scc_design_client=client,
            environment_name="local",
            timeout_seconds=91,
            poll_interval_seconds=0.75,
        )
    )

    compiled = calls["compile"]
    assert compiled[0] is context
    assert compiled[1] == "B"
    assert compiled[2] is sections
    assert compiled[3] == {
        "model_profile_ref": "model-profile:v1",
        "policy_ref": "policy:v1",
        "tools_ref": "tools:v1",
        "director": director,
    }
    executed = calls["execute"]
    assert executed[0] is app
    assert executed[1] is plan
    assert executed[2] == {
        "scc_design_client": client,
        "environment_name": "local",
        "timeout_seconds": 91,
        "poll_interval_seconds": 0.75,
    }
    assert receipt == {"artifact_id": "bundle-01"}


def _digest(payload):
    return hashlib.sha256(json.dumps(
        payload, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()



def test_a7_assembler_derives_requirements_and_requires_all_nine_specialist_types():
    from operations.specification_service import assemble_a7_design_package_proposals

    content = {
        "contract": "scc.design-package.requirements-from-opc.v1",
        "project_id": "project-a7", "request_id": "request-a7", "route": "A",
        "analysis": {"status": "REVIEW_REQUIRED"},
        "contributions": [{"contribution_id": "contrib-a7"}],
        "planned_verification_cases": [{"test_case_id": "case-a7"}],
        "verification_status": "PLANNED_NOT_EXECUTED",
        "source_bundle_digest_sha256": "a" * 64,
        "specification_plan_digest_sha256": "b" * 64,
    }
    artifact = {
        "artifact_id": "requirements-a7", "artifact_type": "REQUIREMENTS_SPECIFICATION",
        "project_id": "project-a7", "content": content, "content_digest_sha256": _digest(content),
    }
    specialists = {
        "PRODUCT_BRIEF": {"mandate": "Build service", "sponsor": "Sponsor", "problem_statement": "Problem"},
        "UX_UI_DESIGN": {"ux": {"journey": ["start"]}, "ui": {"states": ["ready"]}, "accessibility": {"target": "WCAG"}, "usability_validation": {"method": "test"}, "design_system_refs": ["ds:v1"]},
        "ARCHITECTURE_DESIGN": {"architecture": {"components": ["SCC", "CAYU"]}, "architecture_quality_attributes": {"integrity": "required"}},
        "ADR_REGISTER": {"adr_refs": [{"id": "ADR-001"}]},
        "THREAT_MODEL": {"threat_model": {"threats": ["unauthorized access"]}, "data_classification": {"scope": "internal"}, "security_controls": ["workload identity"], "privacy_assessment": {"status": "pending"}, "failure_modes": ["SCC unavailable"], "observability": {"correlation": "request"}},
        "INTEGRATION_CONTRACTS": {"integration_contracts": [{"id": "contract-1"}]},
        "TEST_STRATEGY": {"test_strategy": {"approach": "risk-based"}},
        "OPERATIONAL_DESIGN": {"operational_model": {"owner": "pending"}, "observability": {"metrics": ["availability"]}, "backup_restore": {"restore_test": "required"}, "continuity_recovery": {"status": "planned"}, "support_runbooks": ["runbook:1"]},
        "IMPLEMENTATION_BASELINE": {"technical_specification": {"status": "draft"}, "implementation_plan": {"workstreams": ["build"]}, "baseline_acceptance_criteria": ["review"], "release_strategy": {"strategy": "staged"}, "rollback_strategy": {"strategy": "revert"}, "resource_baseline": {"status": "estimate"}, "change_control": {"approval_required": True}},
    }
    proposals = assemble_a7_design_package_proposals(
        project_id="project-a7", request_id="request-a7",
        requirements_artifact=artifact, specialist_artifacts=specialists,
        review_context={"context_digest_sha256": "c" * 64},
    )
    assert len(proposals) == 11
    assert proposals["REQUIREMENTS_SPECIFICATION"]["verification_status"] == "PLANNED_NOT_EXECUTED"
    assert proposals["DESIGN_REVIEW_RECORD"]["review_status"] == "PENDING"
    assert proposals["DESIGN_REVIEW_RECORD"]["independent_reviewer_assigned"] is False


def test_a7_assembler_rejects_missing_specialist_types_before_publication():
    from operations.specification_service import assemble_a7_design_package_proposals, SpecificationCoordinationError
    content = {
        "contract": "scc.design-package.requirements-from-opc.v1",
        "project_id": "project-a7", "request_id": "request-a7", "route": "A",
        "analysis": {"status": "REVIEW_REQUIRED"},
        "contributions": [{"contribution_id": "contrib-a7"}],
        "planned_verification_cases": [{"test_case_id": "case-a7"}],
        "verification_status": "PLANNED_NOT_EXECUTED",
        "source_bundle_digest_sha256": "a" * 64,
        "specification_plan_digest_sha256": "b" * 64,
    }
    artifact = {
        "artifact_id": "requirements-a7", "artifact_type": "REQUIREMENTS_SPECIFICATION",
        "project_id": "project-a7", "content": content, "content_digest_sha256": _digest(content),
    }
    with pytest.raises(SpecificationCoordinationError, match="specialist outputs incomplete"):
        assemble_a7_design_package_proposals(
            project_id="project-a7", request_id="request-a7",
            requirements_artifact=artifact, specialist_artifacts={},
            review_context={"context_digest_sha256": "c" * 64},
        )


def test_a7_assembler_rejects_requirements_digest_or_scope_drift():
    from operations.specification_service import assemble_a7_design_package_proposals, SpecificationCoordinationError
    content = {"contract": "scc.design-package.requirements-from-opc.v1",
        "project_id": "project-a7", "request_id": "request-a7", "route": "A",
        "verification_status": "PLANNED_NOT_EXECUTED"}
    artifact = {"artifact_id": "requirements-a7", "artifact_type": "REQUIREMENTS_SPECIFICATION",
        "project_id": "project-a7", "content": content, "content_digest_sha256": "0" * 64}
    with pytest.raises(SpecificationCoordinationError, match="digest"):
        assemble_a7_design_package_proposals(
            project_id="project-a7", request_id="request-a7",
            requirements_artifact=artifact, specialist_artifacts={},
            review_context={"context_digest_sha256": "c" * 64},
        )

def _valid_a6_scc_envelope():
    project_id, request_id = "project-a6", "request-a6"
    objective_id, plan_id, task_id = "objective-a6", "plan-a6", "task-a6"
    phases = [
        "RECEPCION_CONTINUIDAD", "INVESTIGACION_CLASIFICACION", "DISCOVERY",
        "PREFACTIBILIDAD", "FACTIBILIDAD", "DECISION_INVERSION_SCC",
        "DEFINICION_PRODUCTO_REQUISITOS", "SNAPSHOT_AUTORIZACION",
        "DISPATCH_EJECUCION", "RESULTADOS_EVIDENCIA",
        "QCID_ACEPTACION", "REPLANIFICACION_CONTINUIDAD",
    ]
    intake = {
        "project_id": project_id, "request_id": request_id,
        "project_kind": "NEW", "description": "A governed product.",
        "lifecycle_route": "A", "status": "ROUTE_SELECTED",
        "lifecycle_phases": phases,
    }
    phase_records = [
        {
            "phase_id": f"A{index}",
            "state": "ACCEPTED" if index <= 5 else "PENDING",
            "digest_sha256": f"{index:064x}" if index <= 5 else None,
            "decided_by": "scc-reviewer" if index <= 5 else None,
            "decided_at": "2026-12-28T00:00:00+00:00" if index <= 5 else None,
        }
        for index in range(1, 13)
    ]
    progress_body = {
        "schema_version": 1, "project_id": project_id,
        "request_id": request_id, "route_id": "A", "phase_count": 12,
        "accepted_count": 5, "next_phase_id": "A6",
        "status": "IN_PROGRESS", "phases": phase_records,
    }
    progress = {**progress_body, "progress_digest": _digest(progress_body)}
    lifecycle_body = {
        "schema_version": 1, "principal_id": "cayu-spec-worker",
        "request_id": request_id, "stage_id": "DEFINICION",
        "route_id": None, "route_phase_id": None, "enterprise_stage": None,
        "route_progress": None,
        "project": {
            "project_id": project_id, "name": "Governed product",
            "description": "A product project.", "status": "ACTIVE",
            "created_at": "2026-12-28T00:00:00+00:00",
        },
        "objective": {
            "objective_id": objective_id, "project_id": project_id,
            "title": "Define product requirements",
            "description": "Deliver a measurable product specification.",
            "status": "ACTIVE", "created_at": "2026-12-28T00:00:00+00:00",
        },
        "plan_revision": {
            "plan_id": plan_id, "objective_id": objective_id,
            "project_id": project_id, "request_id": request_id,
            "revision": 1, "status": "PUBLISHED",
            "created_at": "2026-12-28T00:00:00+00:00",
            "published_at": "2026-12-28T00:00:00+00:00",
            "ordered_task_ids": [task_id], "waves": [[task_id]],
            "dependency_count": 0,
        },
        "plan_tasks": [{"task_id": task_id, "depends_on": [], "priority": 80}],
        "current_task": {
            "task_id": task_id, "project_id": project_id,
            "title": "Produce A6 requirements", "description": "Draft the A6 deliverable.",
            "status": "TODO", "priority": 80,
            "created_at": "2026-12-28T00:00:00+00:00",
        },
        "project_memory": [], "copilot_session_id": None, "copilot_history": [],
    }
    lifecycle = {
        **lifecycle_body,
        "context_digest": _digest(lifecycle_body),
    }
    envelope_body = {
        "contract": "scc.specification.context.v1",
        "schema_version": 1,
        "principal_id": "cayu-spec-worker",
        "project_id": project_id,
        "request_id": request_id,
        "route_id": "A",
        "route_phase_id": "A6",
        "route_phase_name": "DECISION_INVERSION_SCC",
        "lifecycle_stage_id": "DEFINICION",
        "phase_identity": {"phase_id": "route_a.canonical.a6.v1", "sequence_id": "route_a.canonical.v1", "route": "A", "stage": 6, "generation": "canonical"},
        "intake": intake,
        "intake_digest_sha256": _digest(intake),
        "route_progress": progress,
        "lifecycle_context": lifecycle,
    }
    return {**envelope_body, "context_digest": _digest(envelope_body)}


def test_canonical_a6_handoff_is_blocked_before_scc_context_or_cayu_execution():
    calls = []
    client = SimpleNamespace(
        get_specification_context=lambda **kwargs: calls.append(kwargs)
    )
    with pytest.raises(
        specification_service.SpecificationCoordinationError,
        match="canonical A6 is the SCC-owned decision gate",
    ):
        asyncio.run(
            specification_service.compile_and_execute_specification_engineering_from_scc(
                object(),
                project_id="project-a6",
                request_id="request-a6",
                objective_id="objective-a6",
                plan_id="plan-a6",
                task_id="task-a6",
                target_phase_id="A6",
                sections=(),
                model_profile_ref="model-profile:v1",
                policy_ref="policy:v1",
                tools_ref="tools:v1",
                scc_design_client=client,
            )
        )
    assert calls == []


def test_scc_context_rejects_noncanonical_phase_identity_even_with_recomputed_digest():
    envelope = _valid_a6_scc_envelope()
    envelope["phase_identity"] = {
        "phase_id": "route_a.historical.stage_delivery_06.v1",
        "sequence_id": "route_a.historical.v1",
        "route": "A", "stage": 6, "generation": "historical",
    }
    body = dict(envelope)
    body.pop("context_digest")
    envelope["context_digest"] = _digest(body)
    with pytest.raises(
        specification_service.SpecificationCoordinationError,
        match="identity or phase scope differs",
    ):
        specification_service._project_context_from_scc_envelope(
            envelope,
            project_id="project-a6",
            request_id="request-a6",
            objective_id="objective-a6",
            plan_id="plan-a6",
            task_id="task-a6",
            target_phase_id="A6",
        )


def test_requirements_only_handoff_cannot_be_used_as_a7_definition_package():
    calls = []
    client = SimpleNamespace(
        get_specification_context=lambda **kwargs: calls.append(kwargs)
    )
    with pytest.raises(
        specification_service.SpecificationCoordinationError,
        match="A7 publication requires the complete definition/planning package",
    ):
        asyncio.run(
            specification_service.compile_and_execute_specification_engineering_from_scc(
                object(),
                project_id="project-a7",
                request_id="request-a7",
                objective_id="objective-a7",
                plan_id="plan-a7",
                task_id="task-a7",
                target_phase_id="A7",
                sections=(),
                model_profile_ref="model-profile:v1",
                policy_ref="policy:v1",
                tools_ref="tools:v1",
                scc_design_client=client,
            )
        )
    assert calls == []


def test_scc_handoff_rejects_unknown_or_historical_phase_scope():
    with pytest.raises(
        specification_service.SpecificationCoordinationError,
        match="explicitly supported canonical Route A phase",
    ):
        asyncio.run(
            specification_service.compile_and_execute_specification_engineering_from_scc(
                object(),
                project_id="project-x",
                request_id="request-x",
                objective_id="objective-x",
                plan_id="plan-x",
                task_id="task-x",
                target_phase_id="A8",
                sections=(),
                model_profile_ref="model-profile:v1",
                policy_ref="policy:v1",
                tools_ref="tools:v1",
            )
        )


def test_a7_publication_persists_three_typed_drafts_with_exact_scc_context():
    envelope = _valid_a6_scc_envelope()
    envelope["route_phase_id"] = "A7"
    envelope["route_phase_name"] = "DEFINICION_PRODUCTO_REQUISITOS"
    envelope["phase_identity"] = {"phase_id": "route_a.canonical.a7.v1", "sequence_id": "route_a.canonical.v1", "route": "A", "stage": 7, "generation": "canonical"}
    progress = envelope["route_progress"]
    progress_body = dict(progress)
    progress_body.pop("progress_digest")
    progress_body["next_phase_id"] = "A7"
    progress_body["accepted_count"] = 6
    progress_body["phases"][5]["state"] = "ACCEPTED"
    progress_body["phases"][5]["digest_sha256"] = "6" * 64
    progress_body["phases"][6]["state"] = "PENDING"
    progress["next_phase_id"] = "A7"
    progress["accepted_count"] = 6
    progress["phases"][5]["state"] = "ACCEPTED"
    progress["phases"][5]["digest_sha256"] = "6" * 64
    progress["phases"][6]["state"] = "PENDING"
    progress["progress_digest"] = _digest(progress_body)
    envelope_body = dict(envelope)
    envelope_body.pop("context_digest")
    envelope["context_digest"] = _digest(envelope_body)

    persisted = {}
    client = SimpleNamespace()

    async def read_context(**kwargs):
        assert kwargs["target_phase_id"] == "A7"
        return envelope

    async def submit(payload):
        artifact_id = "artifact-" + payload["artifact_type"].lower()
        persisted[artifact_id] = payload
        return {"artifact_id": artifact_id}

    async def readback(artifact_id):
        payload = persisted[artifact_id]
        content_json = json.dumps(
            payload["content"], ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        )
        return {
            "artifact_id": artifact_id,
            "project_id": payload["project_id"],
            "artifact_type": payload["artifact_type"],
            "content": payload["content"],
            "content_digest_sha256": hashlib.sha256(content_json.encode("utf-8")).hexdigest(),
            "evidence_refs": payload["evidence_refs"],
            "review_status": "DRAFT",
        }

    client.get_specification_context = read_context
    client.record_design_artifact = submit
    client.get_design_artifact = readback

    receipt = asyncio.run(
        specification_service.publish_a7_specification_artifacts_from_scc(
            project_id="project-a6",
            request_id="request-a6",
            objective_id="objective-a6",
            plan_id="plan-a6",
            task_id="task-a6",
            artifact_proposals={
                "UX_UI_DESIGN": {
                    "ux": "Task journeys", "ui": "Component system",
                    "accessibility": "WCAG 2.2 AA",
                    "usability_validation": "Moderated test plan",
                    "design_system_refs": ["design-system:v1"],
                },
                "ARCHITECTURE_DESIGN": {
                    "architecture": "Modular service architecture",
                    "architecture_quality_attributes": {
                        "availability": "99.9%", "latency_p95": "200ms",
                    },
                },
                "ADR_REGISTER": {"adr_refs": ["ADR-001", "ADR-002"]},
            },
            evidence_refs=["evidence:a7:design"],
            scc_design_client=client,
        )
    )

    assert [item["artifact_type"] for item in receipt["artifacts"]] == [
        "UX_UI_DESIGN", "ARCHITECTURE_DESIGN", "ADR_REGISTER",
    ]
    assert all(item["review_status"] == "DRAFT" for item in receipt["artifacts"])
    assert receipt["publication_status"] == "DRAFT_PARTIAL"
    assert receipt["design_package_complete"] is False
    assert receipt["a7_accepted"] is False
    assert receipt["approval_granted"] is False
    assert receipt["snapshot_created"] is False
    assert receipt["execution_authorized"] is False
    assert all(
        payload["content"]["route_phase_id"] == "A7"
        and payload["content"]["request_id"] == "request-a6"
        for payload in persisted.values()
    )


def test_a7_publication_rejects_incomplete_typed_proposal_before_scc_call():
    client = SimpleNamespace(
        get_specification_context=lambda **kwargs: _async_return({})
    )
    with pytest.raises(
        specification_service.SpecificationCoordinationError,
        match="ADR_REGISTER proposal fields differ from its typed contract",
    ):
        asyncio.run(
            specification_service.publish_a7_specification_artifacts_from_scc(
                project_id="project-a6",
                request_id="request-a6",
                objective_id="objective-a6",
                plan_id="plan-a6",
                task_id="task-a6",
                artifact_proposals={
                    "UX_UI_DESIGN": {
                        "ux": "Task journeys", "ui": "Component system",
                        "accessibility": "WCAG 2.2 AA",
                        "usability_validation": "Moderated test plan",
                        "design_system_refs": ["design-system:v1"],
                    },
                    "ARCHITECTURE_DESIGN": {
                        "architecture": "Modular architecture",
                        "architecture_quality_attributes": {"availability": "99.9%"},
                    },
                    "ADR_REGISTER": {},
                },
                evidence_refs=["evidence:a7:design"],
                scc_design_client=client,
            )
        )


def _design_package_proposals():
    return {
        "PRODUCT_BRIEF": {"mandate":"Deliver a governed product.","sponsor":"Project sponsor","problem_statement":"A documented user problem exists.","new_product_case":{"need":"documented"}},
        "REQUIREMENTS_SPECIFICATION": {"contract":"scc.design-package.requirements-from-opc.v1","project_id":"project-11","request_id":"request-11","route":"A","analysis":{"status":"REVIEW_REQUIRED"},"contributions":[{"id":"FR-001"}],"planned_verification_cases":[],"verification_status":"PLANNED_NOT_EXECUTED"},
        "UX_UI_DESIGN": {"ux":{"journeys":["primary"]},"ui":{"states":["loading","error"]},"accessibility":{"standard":"WCAG"},"usability_validation":{"method":"test"},"design_system_refs":["design-system:v1"]},
        "ARCHITECTURE_DESIGN": {"architecture":{"components":["api","worker"]},"architecture_quality_attributes":{"availability":"measured"}},
        "ADR_REGISTER": {"adr_refs":[{"id":"ADR-001","decision":"documented"}]},
        "THREAT_MODEL": {"threat_model":{"threats":["unauthorized access"]},"data_classification":{"records":"internal"},"security_controls":["workload identity"],"privacy_assessment":{"status":"review"},"failure_modes":["dependency unavailable"],"observability":{"traces":True}},
        "INTEGRATION_CONTRACTS": {"integration_contracts":[{"id":"INT-001","version":"v1"}]},
        "TEST_STRATEGY": {"test_strategy":{"unit":True,"integration":True,"e2e":True}},
        "OPERATIONAL_DESIGN": {"operational_model":{"owner":"operations"},"observability":{"metrics":True},"backup_restore":{"restore_test":"required"},"continuity_recovery":{"rto_rpo":"to-be-approved"},"support_runbooks":["runbook:service"]},
        "DESIGN_REVIEW_RECORD": {"review_id":"review-pending-001","review_scope":"draft completeness","findings":["Independent review not yet performed"],"conditions":["Assign independent reviewer"],"review_status":"PENDING"},
        "IMPLEMENTATION_BASELINE": {"technical_specification":{"baseline":"draft"},"implementation_plan":{"workstreams":[]},"baseline_acceptance_criteria":["reviewed baseline"],"release_strategy":{"strategy":"staged"},"rollback_strategy":{"strategy":"revert"},"resource_baseline":{"status":"estimate"},"change_control":{"required":True}},
    }


def test_full_design_package_publishes_eleven_typed_artifacts_and_verifies_readback():
    class Client:
        def __init__(self): self.artifacts = {}; self.calls = []
        async def record_design_artifact(self, payload):
            artifact_id = f"artifact-{payload['artifact_type'].lower()}"
            self.artifacts[artifact_id] = {"artifact_id":artifact_id,"project_id":payload["project_id"],"artifact_type":payload["artifact_type"],"content":payload["content"],"content_digest_sha256":_digest(payload["content"]),"evidence_refs":payload["evidence_refs"],"review_status":"DRAFT"}
            self.calls.append(payload["artifact_type"])
            return {"artifact_id":artifact_id}
        async def get_design_artifact(self, artifact_id): return self.artifacts[artifact_id]
    client = Client()
    receipt = asyncio.run(specification_service.publish_design_package_artifacts_from_scc(
        project_id="project-11", request_id="request-11", route="A",
        artifact_proposals=_design_package_proposals(),
        evidence_refs=["evidence:discovery:001","evidence:research:002"], scc_design_client=client))
    assert receipt["artifact_count"] == 11
    assert len(receipt["artifacts"]) == len(client.calls) == 11
    assert receipt["publication_status"] == "DRAFT_COMPLETE_PENDING_INDEPENDENT_REVIEW"
    assert receipt["independent_review_completed"] is False
    assert receipt["approval_granted"] is False and receipt["snapshot_created"] is False
    assert receipt["execution_authorized"] is False
    review_record = next(item for item in receipt["artifacts"] if item["artifact_type"] == "DESIGN_REVIEW_RECORD")
    persisted_review = client.artifacts[review_record["artifact_id"]]
    assert len(persisted_review["content"]["package_manifest"]["artifacts"]) == 10
    assert persisted_review["content"]["package_manifest_digest_sha256"] == _digest(
        persisted_review["content"]["package_manifest"]
    )


def test_full_design_package_rejects_missing_type_before_first_write():
    class Client:
        calls = 0
        async def record_design_artifact(self, payload): self.calls += 1; return {"artifact_id":"unexpected"}
        async def get_design_artifact(self, artifact_id): return {}
    client = Client()
    proposals = _design_package_proposals(); proposals.pop("THREAT_MODEL")
    with pytest.raises(specification_service.SpecificationCoordinationError, match="exactly eleven"):
        asyncio.run(specification_service.publish_design_package_artifacts_from_scc(
            project_id="project-11", request_id="request-11", route="A",
            artifact_proposals=proposals, evidence_refs=["evidence:001"], scc_design_client=client))
    assert client.calls == 0


def test_full_design_package_rejects_tampered_readback():
    class Client:
        async def record_design_artifact(self, payload): return {"artifact_id":"artifact-1"}
        async def get_design_artifact(self, artifact_id):
            return {"artifact_id":artifact_id,"project_id":"project-11","artifact_type":"PRODUCT_BRIEF","content":{"tampered":True},"content_digest_sha256":"0"*64,"evidence_refs":["evidence:001"],"review_status":"DRAFT"}
    with pytest.raises(specification_service.SpecificationCoordinationError, match="readback/digest"):
        asyncio.run(specification_service.publish_design_package_artifacts_from_scc(
            project_id="project-11", request_id="request-11", route="A",
            artifact_proposals=_design_package_proposals(), evidence_refs=["evidence:001"], scc_design_client=Client()))


def test_a7_extractor_requires_real_typed_payloads_from_all_nine_specialists():
    from operations.specification_service import (
        A7_SPECIALIST_ARTIFACT_TYPES,
        extract_a7_specialist_artifacts_from_requirements_artifact,
        SpecificationCoordinationError,
    )
    contributions = [
        {"artifact_type": artifact_type, "artifact_payload": {
            field: {"source": "specialist-output"} for field in
            specification_service.DESIGN_PACKAGE_ARTIFACT_FIELDS[artifact_type]
        }}
        for artifact_type in A7_SPECIALIST_ARTIFACT_TYPES
    ]
    artifact = {"content": {"contributions": contributions}}
    extracted = extract_a7_specialist_artifacts_from_requirements_artifact(artifact)
    assert set(extracted) == set(A7_SPECIALIST_ARTIFACT_TYPES)
    incomplete = {"content": {"contributions": contributions[:-1]}}
    with pytest.raises(SpecificationCoordinationError, match="specialist outputs incomplete"):
        extract_a7_specialist_artifacts_from_requirements_artifact(incomplete)


def test_a7_specialist_section_requests_use_registered_opc_catalog_agents():
    from operations.specification_service import build_a7_specialist_section_requests
    from opc_agents.agent_director import AgentDirector
    sections = build_a7_specialist_section_requests()
    director = AgentDirector()
    assert len(sections) == 9
    assert len({section.section_id for section in sections}) == 9
    assert all(director.profile(section.agent_id) for section in sections)


def test_a7_extractor_requires_all_nine_typed_payloads_and_rejects_duplicates():
    from operations.specification_service import (
        A7_SPECIALIST_ARTIFACT_TYPES, DESIGN_PACKAGE_ARTIFACT_FIELDS,
        extract_a7_specialist_artifacts_from_requirements_artifact,
        SpecificationCoordinationError,
    )
    contributions = [{
        "artifact_type": kind,
        "artifact_payload": {field: {"source": "specialist-output"} for field in DESIGN_PACKAGE_ARTIFACT_FIELDS[kind]},
    } for kind in A7_SPECIALIST_ARTIFACT_TYPES]
    result = extract_a7_specialist_artifacts_from_requirements_artifact({"content": {"contributions": contributions}})
    assert set(result) == set(A7_SPECIALIST_ARTIFACT_TYPES)
    with pytest.raises(SpecificationCoordinationError, match="duplicate"):
        extract_a7_specialist_artifacts_from_requirements_artifact({"content": {"contributions": contributions + [contributions[0]]}})
    with pytest.raises(SpecificationCoordinationError, match="incomplete"):
        extract_a7_specialist_artifacts_from_requirements_artifact({"content": {"contributions": contributions[:-1]}})


def test_a7_specialist_section_requests_use_registered_opc_catalog_agents():
    from operations.specification_service import build_a7_specialist_section_requests
    from opc_agents.agent_director import AgentDirector
    sections = build_a7_specialist_section_requests()
    director = AgentDirector()
    assert len(sections) == 9
    assert len({section.section_id for section in sections}) == 9
    assert all(director.profile(section.agent_id) for section in sections)


def test_a7_extractor_requires_all_nine_typed_payloads_and_rejects_duplicates():
    from operations.specification_service import (
        A7_SPECIALIST_ARTIFACT_TYPES, DESIGN_PACKAGE_ARTIFACT_FIELDS,
        extract_a7_specialist_artifacts_from_requirements_artifact,
        SpecificationCoordinationError,
    )
    contributions = [{
        "artifact_type": kind,
        "artifact_payload": {field: {"source": "specialist-output"} for field in DESIGN_PACKAGE_ARTIFACT_FIELDS[kind]},
    } for kind in A7_SPECIALIST_ARTIFACT_TYPES]
    result = extract_a7_specialist_artifacts_from_requirements_artifact({"content": {"contributions": contributions}})
    assert set(result) == set(A7_SPECIALIST_ARTIFACT_TYPES)
    with pytest.raises(SpecificationCoordinationError, match="duplicate"):
        extract_a7_specialist_artifacts_from_requirements_artifact({"content": {"contributions": contributions + [contributions[0]]}})
    with pytest.raises(SpecificationCoordinationError, match="incomplete"):
        extract_a7_specialist_artifacts_from_requirements_artifact({"content": {"contributions": contributions[:-1]}})