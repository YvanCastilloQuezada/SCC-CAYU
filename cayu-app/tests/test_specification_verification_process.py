from __future__ import annotations

import asyncio

import pytest

from e2e_support.orchestrator import E2EProcessError, ThreeProcessHarness


def test_harness_requires_verification_worker_readiness_marker():
    harness = ThreeProcessHarness(environment={})
    with pytest.raises(
        E2EProcessError,
        match="SCC_CAYU_E2E_SPECIFICATION_VERIFICATION_WORKER_READY_FILE",
    ):
        harness.start_specification_verification_worker()
    assert harness.processes == []


def test_verification_worker_process_fails_closed_without_trusted_probe_config(
    tmp_path, monkeypatch,
):
    from e2e_support.process import run_native_specification_verification_worker
    from opc_agents.specification_test_cases import SpecificationTestCaseError

    marker = tmp_path / "verification-worker.ready"
    monkeypatch.setenv("CAYU_DATABASE_URL", f"sqlite:///{tmp_path / 'cayu.sqlite3'}")
    monkeypatch.setenv("SCC_CAYU_E2E_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv(
        "SCC_CAYU_E2E_SPECIFICATION_VERIFICATION_WORKER_READY_FILE", str(marker)
    )
    monkeypatch.delenv("SCC_SPECIFICATION_VERIFICATION_PROBES_JSON", raising=False)

    with pytest.raises(
        SpecificationTestCaseError,
        match="SCC_SPECIFICATION_VERIFICATION_PROBES_JSON is required",
    ):
        asyncio.run(run_native_specification_verification_worker())

    # A process must not announce readiness until its trusted runner registry
    # has been loaded and validated successfully.
    assert not marker.exists()
