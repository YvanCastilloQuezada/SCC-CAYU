"""THE AGENT'S OWN. The settings this Agent reads from its environment when a process starts.

The web app's Settings page lists them under "Need a redeploy", next to the managed
settings Cayu Cloud changes while the Agent runs. Secrets (API keys, the database URL) are
left out: the page would show their values.
"""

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
            help="The provider the Agent's model calls go to. Unset, the Agent has none.",
            why="Chosen when each process builds the app; a change needs a redeploy.",
            current=configured_provider_choice,
        ),
        FixedSetting(
            name="model",
            env_var="CAYU_MODEL",
            label="Model",
            help="The default model, until Cayu Cloud binds the primary model slot.",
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
