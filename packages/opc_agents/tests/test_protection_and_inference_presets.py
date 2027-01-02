"""Smoke tests for imported repository-protection and local GPU service assets."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def test_repository_protection_capabilities_import_without_side_effects():
    from opc_agents.protected_resurrection_workflow import ProtectedResurrectionWorkflow
    from opc_agents.protection import (
        ChangeAuditor,
        CodeQuarantine,
        SecurityGuard,
        SecurityOrchestrator,
        VulnerabilityScanner,
    )

    assert all((
        ProtectedResurrectionWorkflow,
        ChangeAuditor,
        CodeQuarantine,
        SecurityGuard,
        SecurityOrchestrator,
        VulnerabilityScanner,
    ))


def test_dual_gpu_service_units_are_separate_and_use_current_ports():
    root = _repo_root()
    gpu3060 = (root / "deploy/inference/scc-llama-3060.service").read_text()
    a400 = (root / "deploy/inference/scc-llama-a400.service").read_text()
    env = (root / "deploy/inference/scc-llama.env.example").read_text()

    assert "--device ${SCC_LLAMA_3060_DEVICE}" in gpu3060
    assert "SCC_LLAMA_3060_DEVICE=CUDA0" in env
    assert "--port 11800" in gpu3060
    assert "--device ${SCC_LLAMA_A400_DEVICE}" in a400
    assert "SCC_LLAMA_A400_DEVICE=CUDA1" in env
    assert "--port 11801" in a400
    assert "--tensor-split" not in gpu3060 + a400
    assert "--split-mode" not in gpu3060 + a400


def test_inference_shell_scripts_are_valid_and_avoid_set_or_exit():
    root = _repo_root()
    for relative in (
        "deploy/inference/install.sh",
        "deploy/inference/verify.sh",
    ):
        path = root / relative
        result = subprocess.run(
            ["bash", "-n", str(path)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        commands = [
            line for line in path.read_text().splitlines()
            if re.match(r"^\s*(?:set|exit)(?:\s|$)", line)
        ]
        assert commands == [], f"{relative} contains forbidden shell commands: {commands}"
