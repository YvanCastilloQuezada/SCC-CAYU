from __future__ import annotations

import asyncio
from types import SimpleNamespace

from blueprint_fixture import approved_stage2
from opc_agents.product_blueprint import (
    ArchitectureComponent, BlueprintInput, ProductRequirement, ProductUser,
    ViabilityAssessment, GateStatus, build_product_blueprint,
)
from operations.product_blueprint_artifacts import (
    ProductBlueprintArtifactError, publish_product_blueprint,
    adapt_and_publish_route_a_blueprint,
    adapt_and_publish_route_a_blueprint_from_artifact,
    publish_route_a_blueprint_from_specification_receipt,
)


class _ArtifactStore:
    id = "blueprint-artifact-store-test"

    def __init__(self):
        self.records = {}

    async def put_bytes(self, content, *, artifact_id, filename, content_type,
                        scope, environment_name, agent_name, metadata):
        previous = self.records.get(artifact_id)
        if previous is not None and previous[0] != content:
            raise ValueError("immutable artifact identity conflict")
        self.records[artifact_id] = (content, dict(metadata))
        return SimpleNamespace(id=artifact_id, size_bytes=len(content))

    async def read_bytes(self, artifact_id, *, max_bytes):
        content, metadata = self.records[artifact_id]
        return SimpleNamespace(
            truncated=len(content) > max_bytes,
            content=content,
            metadata=SimpleNamespace(id=artifact_id, metadata=metadata),
        )


class _App:
    def __init__(self):
        self.store = _ArtifactStore()

    def get_environment(self, _name):
        return SimpleNamespace(
            environment=SimpleNamespace(artifact_store=self.store)
        )


def _blueprint_input():
    dossier, review = approved_stage2()
    return BlueprintInput(
        project_id="PRJ-001", request_id="REQ-001",
        product_name="Validated product",
        problem_statement="A documented problem with measurable impact.",
        value_proposition="A bounded capability with measurable benefit.",
        target_users=(ProductUser("Operators", "Fragmented workflow", "Consistent workflow"),),
        in_scope=("Core workflow",), out_of_scope=("External integrations",),
        requirements=(ProductRequirement(
            "REQ-F-001", "Create workspace", "MUST", "Core workflow",
            ("A workspace is created",), verification_method="Automated test",
            component_refs=("core",), depends_on=(),
        ),),
        architecture=(ArchitectureComponent("core", "Core capability"),),
        key_user_journeys=("Complete the core workflow",),
        constraints=("Existing delivery environment",),
        assumptions=("Users have authenticated access",),
        risks=("Adoption risk is tracked",), open_questions=(),
        preinvestment_dossier=dossier, preinvestment_review=review,
        viability=ViabilityAssessment(
            GateStatus.VALIDATED, GateStatus.VALIDATED,
            GateStatus.VALIDATED, GateStatus.VALIDATED,
            dossier.committee_recommendation, dossier.digest_sha256,
        ),
    )


def _blueprint():
    return build_product_blueprint(_blueprint_input())


def test_route_a_blueprint_is_persisted_and_verified_after_artifactstore_readback():
    async def exercise():
        app = _App()
        blueprint = _blueprint()
        first = await publish_product_blueprint(app, blueprint)
        second = await publish_product_blueprint(app, blueprint)
        assert first == second
        assert first["readback_verified"] is True
        assert first["approval_granted"] is False
        assert first["snapshot_created"] is False
        assert first["execution_authorized"] is False
        assert len(app.store.records) == 1
        return first

    receipt = asyncio.run(exercise())
    assert receipt["contract"] == "scc.product-blueprint.publication-receipt.v1"


def test_route_a_blueprint_publication_rejects_invalid_digest_before_write():
    from dataclasses import replace

    async def exercise():
        app = _App()
        invalid = replace(_blueprint(), product_name="Tampered")
        try:
            await publish_product_blueprint(app, invalid)
        except ProductBlueprintArtifactError as exc:
            assert "digest is invalid" in str(exc)
        else:
            raise AssertionError("tampered blueprint must not be published")
        assert not app.store.records

    asyncio.run(exercise())


def test_route_a_blueprint_survives_real_artifactstore_sqlite_reopen(tmp_path, monkeypatch):
    import json

    from e2e_support.runtime import build_app as build_e2e_app
    from opc_agents.product_blueprint import verify_product_blueprint_payload

    monkeypatch.setenv("SCC_CAYU_E2E_DATA_DIR", str(tmp_path / "blueprint-e2e-data"))
    blueprint = _blueprint()

    async def publish():
        app = build_e2e_app()
        try:
            return await publish_product_blueprint(app, blueprint)
        finally:
            await app.aclose()

    receipt = asyncio.run(publish())
    assert receipt["readback_verified"] is True

    async def reopen_and_read():
        app = build_e2e_app()
        try:
            artifact_store = app.get_environment("local").environment.artifact_store
            readback = await artifact_store.read_bytes(
                receipt["artifact_id"], max_bytes=1024 * 1024
            )
            assert not readback.truncated
            payload = json.loads(readback.content)
            assert verify_product_blueprint_payload(payload)
            assert payload["project_id"] == blueprint.project_id
            assert payload["request_id"] == blueprint.request_id
            assert payload["digest_sha256"] == blueprint.digest_sha256
            assert readback.metadata.metadata["blueprint_digest_sha256"] == blueprint.digest_sha256
        finally:
            await app.aclose()

    asyncio.run(reopen_and_read())



def test_route_a_bundle_is_adapted_and_published_with_bundle_digest_binding():
    from opc_agents.specification_contribution import (
        SpecificationContribution,
        SpecificationRequirement,
        assemble_specification_bundle,
    )

    requirement = SpecificationRequirement(
        requirement_id="FRBUNDLE-001",
        statement="Create the validated workspace",
        requirement_type="FUNCTIONAL",
        priority="P1",
        source_refs=("evidence:intake-01",),
        acceptance_criteria=("A workspace is created and retrievable",),
        verification_method="Automated integration test",
        component_refs=("core",),
        depends_on=(),
    )
    contribution = SpecificationContribution(
        contract="scc.specification.contribution.v1",
        project_id="PRJ-001",
        request_id="REQ-001",
        route="A",
        contributor_agent_id="sdlc.business_analyst",
        contribution_id="contribution:route-a-functional",
        scope="Validated workspace creation",
        requirements=(requirement,),
        evidence_refs=("evidence:intake-01",),
        dependencies=(),
    )
    bundle = assemble_specification_bundle((contribution,))

    async def exercise():
        app = _App()
        receipt = await adapt_and_publish_route_a_blueprint(
            app, bundle, _blueprint_input()
        )
        assert receipt["readback_verified"] is True
        assert receipt["specification_bundle_digest_sha256"] == bundle.digest_sha256
        stored = app.store.records[receipt["artifact_id"]]
        assert stored[1]["specification_bundle_digest_sha256"] == bundle.digest_sha256
        return receipt

    receipt = asyncio.run(exercise())
    assert receipt["approval_granted"] is False
    assert receipt["snapshot_created"] is False
    assert receipt["execution_authorized"] is False



def test_route_a_blueprint_resolves_exact_bundle_from_durable_artifact():
    import hashlib
    import json

    from opc_agents.specification_contribution import (
        SpecificationContribution,
        SpecificationRequirement,
        assemble_specification_bundle,
    )

    requirement = SpecificationRequirement(
        requirement_id="FRDURABLE-001",
        statement="Create the validated workspace",
        requirement_type="FUNCTIONAL",
        priority="P1",
        source_refs=("evidence:intake-durable",),
        acceptance_criteria=("The workspace can be retrieved",),
        verification_method="Automated integration test",
        component_refs=("core",),
        depends_on=(),
    )
    contribution = SpecificationContribution(
        contract="scc.specification.contribution.v1",
        project_id="PRJ-001",
        request_id="REQ-001",
        route="A",
        contributor_agent_id="sdlc.business_analyst",
        contribution_id="contribution:durable-route-a",
        scope="Validated workspace creation",
        requirements=(requirement,),
        evidence_refs=("evidence:intake-durable",),
        dependencies=(),
    )
    bundle = assemble_specification_bundle((contribution,))
    payload = {
        "contract": "scc.specification.bundle.v1",
        "project_id": bundle.project_id,
        "request_id": bundle.request_id,
        "route": "A",
        "contributions": [item.canonical_payload() for item in bundle.contributions],
        "requirement_ids": list(bundle.requirement_ids),
        "bundle_digest_sha256": bundle.digest_sha256,
        "governance_status": "PENDING_SCC_REVIEW",
        "approval_granted": False,
        "snapshot_created": False,
        "execution_authorized": False,
    }
    content = json.dumps(
        payload, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    content_digest = hashlib.sha256(content).hexdigest()
    artifact_id = "art_specification_bundle_test"
    app = _App()

    async def exercise():
        await app.store.put_bytes(
            content, artifact_id=artifact_id, filename="specification-bundle.json",
            content_type="application/json", scope=None, environment_name="local",
            agent_name="scc-specification-coordinator",
            metadata={
                "contract": payload["contract"], "project_id": bundle.project_id,
                "request_id": bundle.request_id, "route": "A",
                "bundle_digest_sha256": bundle.digest_sha256,
                "content_digest_sha256": content_digest,
            },
        )
        receipt = await adapt_and_publish_route_a_blueprint_from_artifact(
            app, bundle_artifact_id=artifact_id,
            expected_bundle_digest_sha256=bundle.digest_sha256,
            native_input=_blueprint_input(),
        )
        assert receipt["readback_verified"] is True
        assert receipt["specification_bundle_digest_sha256"] == bundle.digest_sha256
        assert receipt["approval_granted"] is False
        assert receipt["snapshot_created"] is False
        assert receipt["execution_authorized"] is False
        return receipt

    receipt = asyncio.run(exercise())
    assert receipt["contract"] == "scc.product-blueprint.publication-receipt.v1"


def test_route_a_blueprint_durable_bundle_resolver_rejects_digest_mismatch():
    from operations.product_blueprint_artifacts import (
        adapt_and_publish_route_a_blueprint_from_artifact,
    )

    app = _App()

    async def exercise():
        try:
            await adapt_and_publish_route_a_blueprint_from_artifact(
                app, bundle_artifact_id="missing",
                expected_bundle_digest_sha256="0" * 64,
                native_input=_blueprint_input(),
            )
        except ProductBlueprintArtifactError as exc:
            assert "could not be resolved" in str(exc)
        else:
            raise AssertionError("missing durable bundle must be rejected")
        assert not app.store.records

    asyncio.run(exercise())



def test_route_a_composition_consumes_coordinator_publication_receipt():
    import hashlib
    import json

    from opc_agents.specification_contribution import (
        SpecificationContribution, SpecificationRequirement,
        assemble_specification_bundle,
    )

    requirement = SpecificationRequirement(
        requirement_id="FRRECEIPT-001",
        statement="Create the validated workspace",
        requirement_type="FUNCTIONAL",
        priority="P1",
        source_refs=("evidence:receipt",),
        acceptance_criteria=("Workspace is retrievable",),
        verification_method="Automated integration test",
        component_refs=("core",),
        depends_on=(),
    )
    contribution = SpecificationContribution(
        contract="scc.specification.contribution.v1",
        project_id="PRJ-001", request_id="REQ-001", route="A",
        contributor_agent_id="sdlc.business_analyst",
        contribution_id="contribution:receipt-route-a",
        scope="Validated workspace",
        requirements=(requirement,),
        evidence_refs=("evidence:receipt",), dependencies=(),
    )
    bundle = assemble_specification_bundle((contribution,))
    payload = {
        "contract": "scc.specification.bundle.v1",
        "project_id": bundle.project_id, "request_id": bundle.request_id,
        "route": "A",
        "contributions": [item.canonical_payload() for item in bundle.contributions],
        "requirement_ids": list(bundle.requirement_ids),
        "bundle_digest_sha256": bundle.digest_sha256,
        "governance_status": "PENDING_SCC_REVIEW",
        "approval_granted": False, "snapshot_created": False,
        "execution_authorized": False,
    }
    content = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False).encode("utf-8")
    content_digest = hashlib.sha256(content).hexdigest()
    artifact_id = "art_specification_receipt_test"
    app = _App()

    async def exercise():
        await app.store.put_bytes(
            content, artifact_id=artifact_id, filename="specification-bundle.json",
            content_type="application/json", scope=None, environment_name="local",
            agent_name="scc-specification-coordinator",
            metadata={
                "contract": payload["contract"], "project_id": bundle.project_id,
                "request_id": bundle.request_id, "route": "A",
                "bundle_digest_sha256": bundle.digest_sha256,
                "content_digest_sha256": content_digest,
            },
        )
        coordinator_receipt = {
            "contract": "scc.specification.publication-receipt.v1",
            "project_id": bundle.project_id, "request_id": bundle.request_id,
            "route": "A", "bundle_digest_sha256": bundle.digest_sha256,
            "artifact_id": artifact_id, "artifact_store_id": app.store.id,
            "content_digest_sha256": content_digest, "readback_verified": True,
            "governance_status": "PENDING_SCC_REVIEW",
            "approval_granted": False, "snapshot_created": False,
            "execution_authorized": False,
        }
        receipt = await publish_route_a_blueprint_from_specification_receipt(
            app, specification_receipt=coordinator_receipt,
            native_input=_blueprint_input(),
        )
        assert receipt["readback_verified"] is True
        assert receipt["specification_bundle_digest_sha256"] == bundle.digest_sha256
        assert receipt["approval_granted"] is False
        assert receipt["snapshot_created"] is False
        assert receipt["execution_authorized"] is False

    asyncio.run(exercise())


def test_route_a_composition_rejects_coordinator_receipt_with_wrong_store_or_identity():
    app = _App()
    receipt = {
        "contract": "scc.specification.publication-receipt.v1",
        "project_id": "PRJ-001", "request_id": "REQ-001", "route": "A",
        "bundle_digest_sha256": "a" * 64, "artifact_id": "art_missing",
        "artifact_store_id": "another-store", "content_digest_sha256": "b" * 64,
        "readback_verified": True, "governance_status": "PENDING_SCC_REVIEW",
        "approval_granted": False, "snapshot_created": False,
        "execution_authorized": False,
    }

    async def exercise():
        try:
            await publish_route_a_blueprint_from_specification_receipt(
                app, specification_receipt=receipt, native_input=_blueprint_input(),
            )
        except ProductBlueprintArtifactError as exc:
            assert "different ArtifactStore" in str(exc)
        else:
            raise AssertionError("receipt from another ArtifactStore must be rejected")

    asyncio.run(exercise())



def test_route_a_composition_rejects_untyped_stage2_input():
    app = _App()
    receipt = {
        "contract": "scc.specification.publication-receipt.v1",
        "project_id": "PRJ-001", "request_id": "REQ-001", "route": "A",
        "bundle_digest_sha256": "a" * 64, "artifact_id": "art_missing",
        "artifact_store_id": app.store.id, "content_digest_sha256": "b" * 64,
        "readback_verified": True, "governance_status": "PENDING_SCC_REVIEW",
        "approval_granted": False, "snapshot_created": False,
        "execution_authorized": False,
    }

    async def exercise():
        try:
            await publish_route_a_blueprint_from_specification_receipt(
                app, specification_receipt=receipt,
                native_input={"project_id": "PRJ-001", "request_id": "REQ-001"},
            )
        except ProductBlueprintArtifactError as exc:
            assert "native Stage 2 BlueprintInput identity differs" in str(exc)
        else:
            raise AssertionError("untyped Stage 2 input must be rejected")

    asyncio.run(exercise())
