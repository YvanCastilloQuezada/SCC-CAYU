"""THE AGENT'S OWN. Startup settings displayed by the Developer dashboard."""

from __future__ import annotations

from configuration.settings import (
    configured_ik_llama_base_url,
    configured_model,
    configured_provider_choice,
)
from integrations.http.generated import FixedSetting


def fixed_settings() -> tuple[FixedSetting, ...]:
    return (
        FixedSetting(
            name="provider",
            env_var="CAYU_PROVIDER",
            label="Model provider",
            help="Explicit provider selection, including ik-llama.",
            why="Chosen when each process builds the app; a change needs a redeploy.",
            current=configured_provider_choice,
        ),
        FixedSetting(
            name="model",
            env_var="CAYU_MODEL",
            label="Model",
            help="Explicit model id; for ik-llama use an id returned by /v1/models.",
            why="The agent is built with its model when each process starts; a change needs a redeploy.",
            current=configured_model,
        ),
        FixedSetting(
            name="ik_llama_base_url",
            env_var="IK_LLAMA_BASE_URL",
            label="IK_llama.cpp API base URL",
            help="OpenAI-compatible /v1 base URL. API keys are intentionally not displayed.",
            why="Used only when CAYU_PROVIDER=ik-llama; a change needs a redeploy.",
            current=configured_ik_llama_base_url,
        ),
    )
