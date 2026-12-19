from __future__ import annotations

import pytest

from cayu import CayuApp

from agents.opportunity_gpu_registration import (
    GPU3060_PROVIDER,
    GPU_A400_PROVIDER,
    ROLE_TARGETS,
    register_opportunity_gpu_agents,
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


def test_opportunity_gpu_registration_is_optional_when_unconfigured(monkeypatch) -> None:
    _clear_targets(monkeypatch)
    app = CayuApp(enable_logging=False)
    assert register_opportunity_gpu_agents(app) == {}
    assert GPU3060_PROVIDER not in app.list_providers()
    assert GPU_A400_PROVIDER not in app.list_providers()


def test_opportunity_gpu_registration_refuses_partial_configuration(monkeypatch) -> None:
    _clear_targets(monkeypatch)
    monkeypatch.setenv("SCC_OPC_GPU3060_BASE_URL", "http://127.0.0.1:11800/v1")
    monkeypatch.setenv("SCC_OPC_GPU3060_MODEL", "gemma-local")
    app = CayuApp(enable_logging=False)
    with pytest.raises(RuntimeError, match="both OPC GPU targets"):
        register_opportunity_gpu_agents(app)


def test_opportunity_gpu_registration_restricts_plain_http_to_loopback(monkeypatch) -> None:
    _clear_targets(monkeypatch)
    monkeypatch.setenv("SCC_OPC_GPU3060_BASE_URL", "http://127.0.0.1:11800/v1")
    monkeypatch.setenv("SCC_OPC_GPU3060_MODEL", "gemma-3060")
    monkeypatch.setenv("SCC_OPC_GPU_A400_BASE_URL", "http://192.0.2.10:11801/v1")
    monkeypatch.setenv("SCC_OPC_GPU_A400_MODEL", "gemma-a400")
    app = CayuApp(enable_logging=False)
    with pytest.raises(RuntimeError, match="plain HTTP is restricted to loopback"):
        register_opportunity_gpu_agents(app)


def test_opportunity_gpu_registration_registers_all_five_agents_across_two_providers(monkeypatch) -> None:
    _clear_targets(monkeypatch)
    monkeypatch.setenv("SCC_OPC_GPU3060_BASE_URL", "http://127.0.0.1:11800/v1")
    monkeypatch.setenv("SCC_OPC_GPU3060_MODEL", "gemma-3060")
    monkeypatch.setenv("SCC_OPC_GPU_A400_BASE_URL", "http://127.0.0.1:11801/v1")
    monkeypatch.setenv("SCC_OPC_GPU_A400_MODEL", "gemma-a400")

    app = CayuApp(enable_logging=False)
    result = register_opportunity_gpu_agents(app)

    assert set(app.list_providers()) == {GPU3060_PROVIDER, GPU_A400_PROVIDER}
    assert set(app.list_agents()) == set(ROLE_TARGETS)
    assert result["gpu3060"] == "http://127.0.0.1:11800/v1"
    assert result["gpu_a400"] == "http://127.0.0.1:11801/v1"
    assert result["agents"].split(",") == list(ROLE_TARGETS)
