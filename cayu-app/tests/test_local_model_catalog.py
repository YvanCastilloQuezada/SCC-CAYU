from configuration.model_catalog import (
    LOCAL_IK_LLAMA_CONTEXT_WINDOW,
    LOCAL_IK_LLAMA_OUTPUT_CAP,
    model_catalog_for_agent,
    provider_options_for_agent,
)


MODEL = (
    "/home/arki/ARE-AI-MODEL-LAB-C5.1-GIT/models/GEMMA-Q4/"
    "GEMMA-12B-IT-Q4/gemma-4-12B-it-Q4_K_M.gguf"
)


def test_local_ik_llama_catalog_uses_inspected_context_and_application_cap() -> None:
    catalog = model_catalog_for_agent(provider_name="ik_llama", model=MODEL)

    assert catalog is not None
    info = catalog.match(provider_name="ik_llama", model=MODEL)

    assert info is not None
    assert info.context_window == LOCAL_IK_LLAMA_CONTEXT_WINDOW == 32_768
    assert info.max_output_tokens == LOCAL_IK_LLAMA_OUTPUT_CAP == 4_096
    assert info.provenance.source.startswith("SCC-CAYU local runtime inspection")


def test_provider_options_follow_the_effective_provider() -> None:
    assert provider_options_for_agent(provider_name="ik_llama") == {
        "ik_llama": {"max_tokens": 4_096}
    }
    assert provider_options_for_agent(provider_name="openai_chat") == {}


def test_local_catalog_does_not_claim_other_provider_capacity() -> None:
    assert model_catalog_for_agent(provider_name="openai_chat", model="some-model") is None


def test_local_catalog_keeps_default_models_available() -> None:
    catalog = model_catalog_for_agent(provider_name="ik_llama", model=MODEL)

    assert catalog is not None
    assert catalog.models
    assert catalog.match(provider_name="ik_llama", model=MODEL) is not None
