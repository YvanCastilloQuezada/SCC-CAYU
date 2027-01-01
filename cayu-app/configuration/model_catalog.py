"""Application-owned model capacity metadata for explicitly configured providers."""

from cayu.budgets.pricing import ModelCatalog, ModelInfo, Provenance, default_model_catalog

LOCAL_IK_LLAMA_CONTEXT_WINDOW = 32_768
# Application-enforced request ceiling, not a claim about Gemma's native maximum.
LOCAL_IK_LLAMA_OUTPUT_CAP = 4_096
_LOCAL_CATALOG_VERSION = "scc-cayu-local-runtime-v1"


def provider_options_for_agent(*, provider_name: str) -> dict[str, dict[str, int]]:
    """Return only provider-scoped controls supported by the configured adapter."""

    if provider_name == "ik_llama":
        return {"ik_llama": {"max_tokens": LOCAL_IK_LLAMA_OUTPUT_CAP}}
    return {}


def model_catalog_for_agent(*, provider_name: str, model: str) -> ModelCatalog | None:
    """Return an explicit catalog only for the inspected local IK-LLama target.

    The local server's --ctx-size and /v1/models response establish the 32,768
    context window. The 4,096 output value is an SCC-CAYU operational request
    ceiling, not a claim about the model's native generation capacity. Other
    providers retain Cayu's default/served-catalog behavior.
    """

    if provider_name != "ik_llama":
        return None

    base = default_model_catalog()
    local_model = ModelInfo(
        provider_name="ik_llama",
        model=model,
        match="exact",
        context_window=LOCAL_IK_LLAMA_CONTEXT_WINDOW,
        max_output_tokens=LOCAL_IK_LLAMA_OUTPUT_CAP,
        modalities_in=("text",),
        modalities_out=("text",),
        provenance=Provenance(
            source="SCC-CAYU local runtime inspection and application output cap",
            url="https://github.com/YvanCastilloQuezada/SCC-CAYU",
            as_of="2026-12-31",
        ),
    )
    existing = tuple(
        item
        for item in base.models
        if not (
            item.provider_name == local_model.provider_name
            and item.model == local_model.model
        )
    )
    return ModelCatalog(
        catalog_version=f"{base.catalog_version}+{_LOCAL_CATALOG_VERSION}",
        generated_at=base.generated_at,
        models=(*existing, local_model),
    )
