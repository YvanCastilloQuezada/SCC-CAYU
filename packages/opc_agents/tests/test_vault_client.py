from __future__ import annotations

import pytest

from opc_agents.security.vault_client import VaultClient, VaultClientError


def test_environment_fallback_requires_explicit_development_opt_in(monkeypatch):
    monkeypatch.setenv("DATABASE_SCC_CAYU_PASSWORD", "local-only")
    client = VaultClient(
        environment="development",
        allow_environment_fallback=True,
    )
    result = client.get_secret("database/scc-cayu", "password")
    assert result.value == "local-only"
    assert result.source == "env"


def test_environment_fallback_is_rejected_outside_development():
    with pytest.raises(ValueError, match="only in development"):
        VaultClient(environment="production", allow_environment_fallback=True)


def test_missing_secret_fails_closed_without_fallback(monkeypatch):
    monkeypatch.delenv("DATABASE_SCC_CAYU_PASSWORD", raising=False)
    client = VaultClient(environment="development")
    with pytest.raises(VaultClientError, match="Secret unavailable"):
        client.get_secret("database/scc-cayu", "password")


def test_development_default_requires_explicit_opt_in():
    client = VaultClient(environment="development")
    with pytest.raises(VaultClientError):
        client.get_secret("database/scc-cayu", "password", default="unsafe-default")

    opted_in = VaultClient(environment="development", allow_development_defaults=True)
    result = opted_in.get_secret("database/scc-cayu", "password", default="local-test")
    assert result.value == "local-test"
    assert result.source == "default"


def test_vault_path_traversal_is_rejected():
    client = VaultClient(environment="development")
    with pytest.raises(ValueError):
        client.get_secret("../auth", "secret")
