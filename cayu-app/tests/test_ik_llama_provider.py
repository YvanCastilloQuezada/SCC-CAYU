from configuration.providers import configured_provider
from configuration.settings import (
    configured_model,
    configured_provider_choice,
    configured_provider_name,
)


def test_ik_llama_is_an_explicit_provider_choice(monkeypatch):
    monkeypatch.setenv("CAYU_PROVIDER", "ik-llama")
    monkeypatch.setenv("CAYU_MODEL", "gemma-4-12B-it-Q4_K_M")
    monkeypatch.setenv("IK_LLAMA_BASE_URL", "http://127.0.0.1:11810/v1")
    monkeypatch.delenv("IK_LLAMA_API_KEY", raising=False)

    assert configured_provider_choice() == "ik-llama"
    assert configured_provider_name() == "ik_llama"
    assert configured_model() == "gemma-4-12B-it-Q4_K_M"

    provider = configured_provider()
    assert provider.name == "ik_llama"


def test_ik_llama_requires_explicit_base_url(monkeypatch):
    monkeypatch.setenv("CAYU_PROVIDER", "ik-llama")
    monkeypatch.setenv("CAYU_MODEL", "local-model")
    monkeypatch.delenv("IK_LLAMA_BASE_URL", raising=False)

    provider = configured_provider()
    try:
        provider.preflight_model_target(model="local-model")
    except RuntimeError as error:
        assert "IK_LLAMA_BASE_URL" in str(error)
    else:
        raise AssertionError("missing IK_LLAMA_BASE_URL must block live inference")


def test_ik_llama_requires_explicit_model_id(monkeypatch):
    monkeypatch.setenv("CAYU_PROVIDER", "ik-llama")
    monkeypatch.setenv("IK_LLAMA_BASE_URL", "http://127.0.0.1:11810/v1")
    monkeypatch.delenv("CAYU_MODEL", raising=False)

    provider = configured_provider()
    try:
        provider.preflight_model_target(model="local-model-unconfigured")
    except RuntimeError as error:
        assert "CAYU_MODEL" in str(error)
    else:
        raise AssertionError("missing CAYU_MODEL must block live inference")
