"""Explicit two-device local inference registration for the OPC committee.

Each llama-server endpoint is an independent OpenAI-compatible provider. The
application never combines GPU memory or assumes that a port belongs to a GPU:
the operator maps each endpoint to a device after checking nvidia-smi.
"""
from __future__ import annotations

import os
from urllib.parse import urlsplit

from cayu import AgentSpec, CayuApp
from cayu.providers import ChatCompletionsProvider

GPU3060_PROVIDER = "opc_gpu3060"
GPU_A400_PROVIDER = "opc_gpu_a400"

# Initial committee load deliberately spans both independent inference servers.
ROLE_TARGETS = {
    "opc.strategy": GPU3060_PROVIDER,
    "sdlc.financial_feasibility": GPU3060_PROVIDER,
    "sdlc.technical_feasibility": GPU_A400_PROVIDER,
    "sdlc.red_team": GPU_A400_PROVIDER,
    "sdlc.committee_moderator": GPU3060_PROVIDER,
}


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is required to enable the two-GPU OPC committee")
    return value


def register_opportunity_gpu_agents(app: CayuApp) -> dict[str, str]:
    """Register both local providers and all five workflow agents, or none.

    Environment:
      SCC_OPC_GPU3060_BASE_URL, SCC_OPC_GPU3060_MODEL
      SCC_OPC_GPU_A400_BASE_URL, SCC_OPC_GPU_A400_MODEL

    The URLs must point to separate local OpenAI-compatible llama-server
    instances. Device affinity is configured on those server processes, not
    inferred or controlled by this Python application.
    """
    base_3060 = os.environ.get("SCC_OPC_GPU3060_BASE_URL", "").strip()
    base_a400 = os.environ.get("SCC_OPC_GPU_A400_BASE_URL", "").strip()
    model_3060 = os.environ.get("SCC_OPC_GPU3060_MODEL", "").strip()
    model_a400 = os.environ.get("SCC_OPC_GPU_A400_MODEL", "").strip()

    configured = (base_3060, base_a400, model_3060, model_a400)
    if not any(configured):
        return {}
    if not all(configured):
        raise RuntimeError(
            "Configure both OPC GPU targets completely: each needs BASE_URL and MODEL"
        )
    for variable, base_url in (
        ("SCC_OPC_GPU3060_BASE_URL", base_3060),
        ("SCC_OPC_GPU_A400_BASE_URL", base_a400),
    ):
        parsed = urlsplit(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise RuntimeError(f"{variable} must be an absolute HTTP(S) URL")
        if parsed.scheme == "http" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise RuntimeError(f"{variable}: plain HTTP is restricted to loopback")

    app.register_provider(
        ChatCompletionsProvider(
            name=GPU3060_PROVIDER,
            api_key=os.environ.get("SCC_OPC_GPU3060_API_KEY", "local-runtime-no-secret"),
            base_url=base_3060,
            allow_http=urlsplit(base_3060).scheme == "http",
        )
    )
    app.register_provider(
        ChatCompletionsProvider(
            name=GPU_A400_PROVIDER,
            api_key=os.environ.get("SCC_OPC_GPU_A400_API_KEY", "local-runtime-no-secret"),
            base_url=base_a400,
            allow_http=urlsplit(base_a400).scheme == "http",
        )
    )

    models = {
        GPU3060_PROVIDER: model_3060,
        GPU_A400_PROVIDER: model_a400,
    }
    for agent_name, provider_name in ROLE_TARGETS.items():
        app.register_agent(
            AgentSpec(
                name=agent_name,
                model=models[provider_name],
                provider_name=provider_name,
            )
        )
    return {
        "gpu3060": base_3060,
        "gpu_a400": base_a400,
        "agents": ",".join(ROLE_TARGETS),
    }
