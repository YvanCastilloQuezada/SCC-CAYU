"""Typed accessors for SCC-CAYU secrets; no embedded credentials or defaults."""
from __future__ import annotations

from opc_agents.security.vault_client import vault_client


class SecretManager:
    @staticmethod
    def get_database_password() -> str:
        return vault_client.get_secret("database/scc-cayu", "password").value

    @staticmethod
    def get_llm_api_key() -> str:
        return vault_client.get_secret("llm/deepseek", "api_key").value

    @staticmethod
    def get_llm_base_url() -> str:
        return vault_client.get_secret("llm/deepseek", "base_url").value

    @staticmethod
    def get_jwt_secret() -> str:
        return vault_client.get_secret("auth/jwt", "secret").value


secret_manager = SecretManager()
