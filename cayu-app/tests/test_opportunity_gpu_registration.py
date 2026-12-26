from __future__ import annotations

import io
import json

import pytest

from cayu import CayuApp

from agents.opportunity_gpu_registration import (
    GPU3060_PROVIDER,
    GPU_A400_PROVIDER,
    ROLE_TARGETS,
    register_opportunity_gpu_agents,
    preflight_opportunity_gpu_targets,
)

GPU3060_BASE_URL = "http://127.0.0.1:11810/v1"
GPU3060_MODEL = (
    "/home/arki/ARE-AI-MODEL-LAB-C5.1-GIT/models/GEMMA-Q6/"
    "GEMMA-12B-AGENTIC-V2-Q6/gemma4-v2-Q6_K.gguf"
)
GPU_A400_BASE_URL = "http://127.0.0.1:11811/v1"
GPU_A400_MODEL = (
    "/home/arki/ARE-AI-MODEL-LAB-C5.1-GIT/models/GEMMA-Q6/"
    "GEMMA-E2B-Q6/google_gemma-4-E2B-it-Q6_K.gguf"
)


def _clear_targets(monkeypatch) -> None:
    for name in (
        "SCC_OPC_GPU3060_BASE_URL",
        "SCC_OPC_GPU3060_MODEL",
        "SCC_OPC_GPU_A400_BASE_URL",
        "SCC_OPC_GPU_A400_MODEL",
        "SCC_OPC_GPU3060_API_KEY",
        "SCC_OPC_GPU_A400_API_KEY",
    ):
        monkeypatch.delenv(name, raising=False)


def _configure_targets(monkeypatch) -> None:
    monkeypatch.setenv("SCC_OPC_GPU3060_BASE_URL", GPU3060_BASE_URL)
    monkeypatch.setenv("SCC_OPC_GPU3060_MODEL", GPU3060_MODEL)
    monkeypatch.setenv("SCC_OPC_GPU_A400_BASE_URL", GPU_A400_BASE_URL)
    monkeypatch.setenv("SCC_OPC_GPU_A400_MODEL", GPU_A400_MODEL)


def test_opportunity_gpu_registration_is_optional_when_unconfigured(monkeypatch) -> None:
    _clear_targets(monkeypatch)
    app = CayuApp(enable_logging=False)
    assert register_opportunity_gpu_agents(app) == {}
    assert GPU3060_PROVIDER not in app.list_providers()
    assert GPU_A400_PROVIDER not in app.list_providers()


def test_opportunity_gpu_registration_refuses_partial_configuration(monkeypatch) -> None:
    _clear_targets(monkeypatch)
    monkeypatch.setenv("SCC_OPC_GPU3060_BASE_URL", GPU3060_BASE_URL)
    monkeypatch.setenv("SCC_OPC_GPU3060_MODEL", GPU3060_MODEL)
    app = CayuApp(enable_logging=False)
    with pytest.raises(RuntimeError, match="both OPC GPU targets"):
        register_opportunity_gpu_agents(app)


def test_opportunity_gpu_registration_restricts_plain_http_to_loopback(monkeypatch) -> None:
    _clear_targets(monkeypatch)
    monkeypatch.setenv("SCC_OPC_GPU3060_BASE_URL", GPU3060_BASE_URL)
    monkeypatch.setenv("SCC_OPC_GPU3060_MODEL", GPU3060_MODEL)
    monkeypatch.setenv("SCC_OPC_GPU_A400_BASE_URL", "http://192.0.2.10:11811/v1")
    monkeypatch.setenv("SCC_OPC_GPU_A400_MODEL", GPU_A400_MODEL)
    app = CayuApp(enable_logging=False)
    with pytest.raises(RuntimeError, match="plain HTTP is restricted to loopback"):
        register_opportunity_gpu_agents(app)


def test_opportunity_gpu_registration_registers_all_six_agents_across_two_providers(monkeypatch) -> None:
    _clear_targets(monkeypatch)
    _configure_targets(monkeypatch)

    app = CayuApp(enable_logging=False)
    result = register_opportunity_gpu_agents(app)

    assert set(app.list_providers()) == {GPU3060_PROVIDER, GPU_A400_PROVIDER}
    assert set(app.list_agents()) == set(ROLE_TARGETS)
    assert ROLE_TARGETS == {
        "opc.strategy": GPU3060_PROVIDER,
        "sdlc.financial_feasibility": GPU3060_PROVIDER,
        "sdlc.technical_feasibility": GPU_A400_PROVIDER,
        "sdlc.red_team": GPU_A400_PROVIDER,
        "sdlc.committee_moderator": GPU3060_PROVIDER,
        "scc.reviewer": GPU_A400_PROVIDER,
    }
    assert result["gpu3060"] == GPU3060_BASE_URL
    assert result["gpu_a400"] == GPU_A400_BASE_URL
    assert result["agents"].split(",") == list(ROLE_TARGETS)


def test_gpu_preflight_requires_both_live_model_ids(monkeypatch) -> None:
    _clear_targets(monkeypatch)
    _configure_targets(monkeypatch)
    model_ids = iter((GPU3060_MODEL, GPU_A400_MODEL))

    def fake_urlopen(request, timeout):
        assert request.full_url.endswith("/models")
        assert timeout == 4.0
        return io.BytesIO(
            json.dumps({"object": "list", "data": [{"id": next(model_ids)}]}).encode()
        )

    monkeypatch.setattr(
        "agents.opportunity_gpu_registration.urlopen", fake_urlopen
    )
    assert preflight_opportunity_gpu_targets() == {
        "gpu3060": GPU3060_MODEL,
        "gpu_a400": GPU_A400_MODEL,
    }


def test_gpu_preflight_rejects_a_model_id_not_served_by_its_endpoint(monkeypatch) -> None:
    _clear_targets(monkeypatch)
    _configure_targets(monkeypatch)

    def fake_urlopen(request, timeout):
        return io.BytesIO(
            json.dumps({"object": "list", "data": [{"id": "wrong-model"}]}).encode()
        )

    monkeypatch.setattr(
        "agents.opportunity_gpu_registration.urlopen", fake_urlopen
    )
    with pytest.raises(RuntimeError, match="does not match /models"):
        preflight_opportunity_gpu_targets()
