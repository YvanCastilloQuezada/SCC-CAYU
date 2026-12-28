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


def _valid_a6_scc_envelope():
    project_id, request_id = "project-a6", "request-a6"
    objective_id, plan_id, task_id = "objective-a6", "plan-a6", "task-a6"
    phases = [
        "RECEPCION_NECESIDAD", "DISCOVERY_PRODUCTO", "PREFACTIBILIDAD",
        "FACTIBILIDAD", "DECISION_INVERSION_SCC",
        "DEFINICION_PRODUCTO_REQUISITOS", "DISENO_UX_UI_ARQUITECTURA",
        "SEGURIDAD_INTEGRACION_PRUEBAS", "REVISION_FORMAL_DISENO",
        "ESPECIFICACION_LINEA_BASE", "AUTORIZACION_SCC_EJECUCION_CAYU",
        "VERIFICACION_ACEPTACION_OPERACION",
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
        "route_phase_name": "DEFINICION_PRODUCTO_REQUISITOS",
        "lifecycle_stage_id": "DEFINICION",
        "intake": intake,
        "intake_digest_sha256": _digest(intake),
        "route_progress": progress,
        "lifecycle_context": lifecycle,
    }
    return {**envelope_body, "context_digest": _digest(envelope_body)}


def test_scc_a6_handoff_verifies_context_and_uses_existing_agent_director_cayu_path(monkeypatch):
    envelope = _valid_a6_scc_envelope()
    calls = {}
    client = SimpleNamespace()

    async def read_context(**kwargs):
        calls["read_context"] = kwargs
        return envelope

    client.get_specification_context = read_context

    def fake_compile(context, route, sections, **kwargs):
        calls["compile"] = (context, route, sections, kwargs)
        return object()

    async def fake_execute(app, plan, **kwargs):
        calls["execute"] = (app, plan, kwargs)
        return {
            "scc_design_artifact_id": "artifact-a6",
            "scc_design_artifact_persisted": True,
            "approval_granted": False,
            "snapshot_created": False,
            "execution_authorized": False,
        }

    monkeypatch.setattr(
        specification_service, "compile_specification_prompt_plan", fake_compile
    )
    monkeypatch.setattr(
        specification_service, "execute_specification_engineering", fake_execute
    )
    app, sections, director = object(), (object(),), object()

    receipt = asyncio.run(
        specification_service.compile_and_execute_specification_engineering_from_scc(
            app,
            project_id="project-a6",
            request_id="request-a6",
            objective_id="objective-a6",
            plan_id="plan-a6",
            task_id="task-a6",
            target_phase_id="A6",
            sections=sections,
            model_profile_ref="model-profile:v1",
            policy_ref="policy:v1",
            tools_ref="tools:v1",
            director=director,
            scc_design_client=client,
        )
    )

    assert calls["read_context"]["target_phase_id"] == "A6"
    compiled_context, route, actual_sections, compile_kwargs = calls["compile"]
    assert route == "A"
    assert actual_sections is sections
    assert compiled_context.project_id == "project-a6"
    assert compiled_context.request_id == "request-a6"
    assert compiled_context.project_phase == "DEFINICION_PRODUCTO_REQUISITOS"
    assert compiled_context.domain == "UNSPECIFIED"
    assert "domain is not recorded in the authoritative SCC context" in compiled_context.unknowns
    assert compiled_context.objectives[0] == "Define product requirements"
    assert compiled_context.lifecycle_context_digest == envelope["context_digest"]
    assert any("scc:route-progress:sha256:" in item for item in compiled_context.authoritative_sources)
    assert compile_kwargs["director"] is director
    assert calls["execute"][0] is app
    assert calls["execute"][2]["scc_design_client"] is client
    assert receipt["scc_specification_context_verified"] is True
    assert receipt["scc_specification_context_phase_id"] == "A6"
    assert receipt["scc_specification_context_digest_sha256"] == envelope["context_digest"]
    assert receipt["approval_granted"] is False
    assert receipt["snapshot_created"] is False
    assert receipt["execution_authorized"] is False


def test_scc_a6_handoff_rejects_tampered_context_digest_before_agent_director(monkeypatch):
    envelope = _valid_a6_scc_envelope()
    envelope["intake"]["description"] = "Tampered intake"
    client = SimpleNamespace(
        get_specification_context=lambda **kwargs: _async_return(envelope)
    )
    compiled = []
    monkeypatch.setattr(
        specification_service, "compile_specification_prompt_plan",
        lambda *args, **kwargs: compiled.append(args),
    )

    with pytest.raises(specification_service.SpecificationCoordinationError, match="contract or digest"):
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
    assert compiled == []


async def _async_return(value):
    return value


def test_scc_handoff_does_not_mislabel_a7_as_requirements_specification():
    with pytest.raises(
        specification_service.SpecificationCoordinationError,
        match="A7 typed artifact mapping",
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
            )
        )


def test_scc_a6_handoff_rejects_a_different_task_even_with_recomputed_envelope_digests():
    envelope = _valid_a6_scc_envelope()
    lifecycle = envelope["lifecycle_context"]
    lifecycle["current_task"]["task_id"] = "task-from-another-plan"
    lifecycle_payload = dict(lifecycle)
    lifecycle_payload.pop("context_digest")
    lifecycle["context_digest"] = _digest(lifecycle_payload)
    envelope_payload = dict(envelope)
    envelope_payload.pop("context_digest")
    envelope["context_digest"] = _digest(envelope_payload)
    client = SimpleNamespace(
        get_specification_context=lambda **kwargs: _async_return(envelope)
    )

    with pytest.raises(
        specification_service.SpecificationCoordinationError,
        match="Project Director records do not share one published project scope",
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


def test_a7_publication_persists_three_typed_drafts_with_exact_scc_context():
    envelope = _valid_a6_scc_envelope()
    envelope["route_phase_id"] = "A7"
    envelope["route_phase_name"] = "DISENO_UX_UI_ARQUITECTURA"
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
