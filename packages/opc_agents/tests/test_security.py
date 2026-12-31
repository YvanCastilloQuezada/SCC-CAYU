"""Tests de seguridad - Expediente 73 (Vault fail-closed)."""
import os
import json
import pytest
from pathlib import Path as P
from opc_agents.security.vault_client import VaultClient, VaultClientError
from opc_agents.security.secret_manager import SecretManager


class TestVaultClientFailClosed:
    def test_raises_when_no_vault_no_fallback(self):
        c = VaultClient()
        with pytest.raises(VaultClientError):
            c.get_secret('x/y', 'z')

    def test_raises_when_no_default(self):
        c = VaultClient()
        with pytest.raises(VaultClientError):
            c.get_secret('x/y', 'z', default=None)

    def test_raises_even_with_default(self):
        c = VaultClient()
        with pytest.raises(VaultClientError):
            c.get_secret('x/y', 'z', default='fallback_value')

    def test_environment_fallback_requires_explicit_flag(self):
        os.environ['X_Y_Z'] = 'env_val'
        c = VaultClient()
        with pytest.raises(VaultClientError):
            c.get_secret('x/y', 'z')
        del os.environ['X_Y_Z']

    def test_environment_fallback_with_flag(self, monkeypatch):
        monkeypatch.setenv('X_Y_Z', 'env_val')
        c = VaultClient(allow_environment_fallback=True)
        r = c.get_secret('x/y', 'z')
        assert r.value == 'env_val'
        assert r.source == 'env'

    def test_set_raises_no_vault(self):
        c = VaultClient()
        with pytest.raises(VaultClientError):
            c.set_secret('x', {'k': 'v'})


class TestSecretManager:
    def test_raises_without_vault(self):
        with pytest.raises(VaultClientError):
            SecretManager().get_database_password()


class TestSBOM:
    def test_spdx_exists(self):
        assert P('sbom/scc-cayu-spdx.json').exists()

    def test_cyclonedx_exists(self):
        assert P('sbom/scc-cayu-cyclonedx.json').exists()

    def test_spdx_structure(self):
        with open('sbom/scc-cayu-spdx.json') as f:
            d = json.load(f)
        assert 'spdxVersion' in d and 'packages' in d

    def test_cyclonedx_structure(self):
        with open('sbom/scc-cayu-cyclonedx.json') as f:
            d = json.load(f)
        assert d['bomFormat'] == 'CycloneDX'


class TestVaultClientErrorPaths:
    """Tests para cubrir ramas de error de VaultClient de forma segura."""
    
    def test_set_secret_fails_when_not_configured(self):
        # Cuando no hay VAULT_ADDR/VAULT_TOKEN, set_secret lanza VaultClientError
        c = VaultClient()
        with pytest.raises(VaultClientError, match="Vault is not configured"):
            c.set_secret('valid/path', {'k': 'v'})
            
    def test_get_secret_fails_when_not_configured(self):
        # Cuando no hay VAULT_ADDR/VAULT_TOKEN, get_secret lanza VaultClientError
        c = VaultClient()
        with pytest.raises(VaultClientError, match="Secret unavailable"):
            c.get_secret('valid/path', 'key')
