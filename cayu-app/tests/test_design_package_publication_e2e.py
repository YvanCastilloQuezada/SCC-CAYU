"""Independent-process SCC/CAYU HTTP E2E for the eleven-type Design Package.

This verifies the real CAYU machine router, real SCC workload-authenticated API,
DesignStandardStore persistence, authenticated readback and exact replay. The
proposal payload is a deterministic fixture; this test does not claim that model
specialists generated its content.
"""
from __future__ import annotations

import asyncio
import json

from e2e_support.orchestrator import ThreeProcessHarness, http_json
from opc_agents.scc_dispatch import SCCDispatchClient
from scc_core.motor_registry import MotorRegistry
from scc_core.store import SQLiteStore


WORKLOAD_SECRET = "design-package-e2e-workload-secret-at-least-32-bytes"
SERVICE_TOKEN = "design-package-e2e-service-token-32-bytes"
CAYU_TOKEN = "design-package-e2e-cayu-machine-token"


def _proposals(project_id: str) -> dict:
    return {
        "PRODUCT_BRIEF": {
            "mandate": "Build a governed service for technical requests.",
            "sponsor": "E2E sponsor",
            "problem_statement": "Requests require durable traceability.",
            "new_product_case": {"need": "new service capability"},
        },
        "REQUIREMENTS_SPECIFICATION": {
            "contract": "scc.design-package.requirements-from-opc.v1",
            "project_id": project_id,
            "request_id": "request-design-package-e2e",
            "route": "A",
            "analysis": {"status": "REVIEW_REQUIRED", "findings": []},
            "contributions": [{"contribution_id": "contribution-e2e-001"}],
            "planned_verification_cases": [{
                "test_case_id": "CASE-E2E-001",
                "requirement_id": "REQ-E2E-001",
                "status": "PLANNED",
            }],
            "verification_status": "PLANNED_NOT_EXECUTED",
        },
        "UX_UI_DESIGN": {
            "ux": {"primary_journey": ["submit", "review", "track"]},
            "ui": {"states": ["idle", "loading", "success", "error"]},
            "accessibility": {"standard": "WCAG 2.2 AA", "validation": "pending"},
            "usability_validation": {"method": "moderated usability test"},
            "design_system_refs": ["design-system:e2e:v1"],
        },
        "ARCHITECTURE_DESIGN": {
            "architecture": {"components": ["CAYU", "SCC", "DesignStandardStore"]},
            "architecture_quality_attributes": {
                "availability": "to-be-validated",
                "integrity": "digest-verified",
            },
        },
        "ADR_REGISTER": {
            "adr_refs": [{"id": "ADR-E2E-001", "decision": "retain SCC as governance authority"}],
        },
        "THREAT_MODEL": {
            "threat_model": {"threats": ["unauthorized submission", "content tampering"]},
            "data_classification": {"project_data": "internal"},
            "security_controls": ["workload identity", "digest verification"],
            "privacy_assessment": {"status": "pending independent review"},
            "failure_modes": ["SCC unavailable", "partial publication"],
            "observability": {"correlation": "project/request/bundle digest"},
        },
        "INTEGRATION_CONTRACTS": {
            "integration_contracts": [{
                "id": "SCC-DESIGN-API",
                "endpoint": "/v1/design/artifacts",
                "auth": "workload identity",
            }],
        },
        "TEST_STRATEGY": {
            "test_strategy": {
                "unit": "typed field validation",
                "integration": "SCC API persistence and readback",
                "e2e": "independent SCC and CAYU processes",
            },
        },
        "OPERATIONAL_DESIGN": {
            "operational_model": {"owner": "to-be-assigned"},
            "observability": {"metrics": ["publication_count", "readback_failures"]},
            "backup_restore": {"restore_test": "required before production"},
            "continuity_recovery": {"rto_rpo": "pending approval"},
            "support_runbooks": ["runbook:design-package-publication"],
        },
        "DESIGN_REVIEW_RECORD": {
            "review_id": "review-design-package-e2e",
            "review_scope": "publication integrity only",
            "findings": ["E2E publication verified; independent design review not performed"],
            "conditions": ["Assign an independent SCC reviewer"],
            "review_status": "PENDING",
        },
        "IMPLEMENTATION_BASELINE": {
            "technical_specification": {"status": "draft"},
            "implementation_plan": {"workstreams": ["specification", "integration", "verification"]},
            "baseline_acceptance_criteria": ["independent review required"],
            "release_strategy": {"strategy": "staged"},
            "rollback_strategy": {"strategy": "revert to previous approved baseline"},
            "resource_baseline": {"status": "estimate"},
            "change_control": {"approval_required": True},
        },
    }


def test_eleven_type_design_package_publishes_and_reads_back_across_real_scc_cayu_processes(tmp_path):
    scc_database = tmp_path / "scc-design-package.sqlite3"
    cayu_database = tmp_path / "cayu-design-package.sqlite3"
    data_root = tmp_path / "cayu-data"
    project = SQLiteStore(scc_database).create_project("Eleven-type Design Package E2E")
    MotorRegistry(scc_database).bootstrap_motor_binding(
        "cayu-028",
        "cayu-0.28.0",
        "scc-workloads",
        "cayu-specification",
        created_by="operator:design-package-e2e",
    )

    environment = __import__("os").environ.copy()
    environment.update({
        "SCC_ENVIRONMENT": "development",
        "SCC_DATABASE_PATH": str(scc_database),
        "SCC_API_BEARER_TOKEN": SERVICE_TOKEN,
        "SCC_WORKLOAD_TOKEN_KEYS": json.dumps({
            "design-package-key": {
                "secret": WORKLOAD_SECRET,
                "issuer": "scc-workloads",
                "principal_id": "cayu-specification",
                "motor_id": "cayu-028",
                "permissions": ["design:submit", "design:read"],
            }
        }),
        "SCC_WORKLOAD_TOKEN_AUDIENCE": "scc-workload-api",
        "SCC_CAYU_E2E_DATA_DIR": str(data_root),
        "CAYU_DATABASE_URL": f"sqlite:///{cayu_database}",
        "CAYU_SCC_DISPATCH_TOKEN": CAYU_TOKEN,
        "SCC_API_TIMEOUT_SECONDS": "5",
        "SCC_API_ALLOW_INTERNAL_HTTP": "true",
        "SCC_WORKLOAD_KEY_ID": "design-package-key",
        "SCC_WORKLOAD_HMAC_SECRET": WORKLOAD_SECRET,
        "SCC_WORKLOAD_ISSUER": "scc-workloads",
        "SCC_WORKLOAD_PRINCIPAL_ID": "cayu-specification",
        "SCC_WORKLOAD_MOTOR_ID": "cayu-028",
    })

    with ThreeProcessHarness(environment=environment) as harness:
        environment["SCC_API_BASE_URL"] = f"http://127.0.0.1:{harness.ports['scc']}"
        harness.environment.update(environment)
        harness.start_scc()
        cayu_url = harness.start_cayu()

        payload = {
            "project_id": project.project_id,
            "request_id": "request-design-package-e2e",
            "route": "A",
            "artifact_proposals": _proposals(project.project_id),
            "evidence_refs": ["evidence:e2e:discovery", "evidence:e2e:research"],
        }
        status, first = http_json(
            "POST",
            cayu_url + "/app/internal/scc/design-package-publications",
            body=payload,
            bearer_token=CAYU_TOKEN,
            timeout=10,
        )
        assert status == 200, first
        assert first["artifact_count"] == 11
        assert first["publication_status"] == "DRAFT_COMPLETE_PENDING_INDEPENDENT_REVIEW"
        assert first["approval_granted"] is False
        assert first["snapshot_created"] is False
        assert first["execution_authorized"] is False

        client = SCCDispatchClient(
            base_url=f"http://127.0.0.1:{harness.ports['scc']}",
            bearer_token=SERVICE_TOKEN,
            allow_insecure_internal_http=True,
            workload_key_id="design-package-key",
            workload_secret=WORKLOAD_SECRET,
            workload_issuer="scc-workloads",
            workload_principal_id="cayu-specification",
            workload_motor_id="cayu-028",
        )
        recovered = {}
        for item in first["artifacts"]:
            artifact = asyncio.run(client.get_design_artifact(item["artifact_id"]))
            assert artifact["project_id"] == project.project_id
            assert artifact["artifact_type"] == item["artifact_type"]
            assert artifact["review_status"] == "DRAFT"
            assert artifact["content_digest_sha256"] == item["content_digest_sha256"]
            assert artifact["content"]["source_bundle_digest_sha256"] == first["source_bundle_digest_sha256"]
            assert artifact["evidence_refs"] == payload["evidence_refs"]
            recovered[artifact["artifact_type"]] = artifact
        assert len(recovered) == 11
        review = recovered["DESIGN_REVIEW_RECORD"]["content"]
        assert review["review_status"] == "PENDING"
        assert len(review["package_manifest"]["artifacts"]) == 10
        assert review["package_manifest_digest_sha256"]

        # Exact replay must reuse the same eleven append-only artifact identities.
        replay_status, replay = http_json(
            "POST",
            cayu_url + "/app/internal/scc/design-package-publications",
            body=payload,
            bearer_token=CAYU_TOKEN,
            timeout=10,
        )
        assert replay_status == 200, replay
        assert [item["artifact_id"] for item in replay["artifacts"]] == [
            item["artifact_id"] for item in first["artifacts"]
        ]
        assert replay["manifest_digest_sha256"] == first["manifest_digest_sha256"]
