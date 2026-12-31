"""Fail-closed HashiCorp Vault client with explicitly opt-in development fallback."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SecretResult:
    value: str
    source: str
    path: str


class VaultClientError(RuntimeError):
    """Raised when a secret cannot be retrieved or persisted safely."""


class VaultClient:
    def __init__(
        self,
        vault_url: str | None = None,
        vault_token: str | None = None,
        mount_point: str = "secret",
        *,
        environment: str | None = None,
        allow_environment_fallback: bool = False,
        allow_development_defaults: bool = False,
    ) -> None:
        self.environment = (environment or os.getenv("SCC_ENVIRONMENT", "development")).lower()
        if allow_environment_fallback and self.environment != "development":
            raise ValueError("Environment-variable fallback is allowed only in development")
        if allow_development_defaults and self.environment != "development":
            raise ValueError("Development defaults are forbidden outside development")
        self.allow_environment_fallback = allow_environment_fallback
        self.allow_development_defaults = allow_development_defaults
        self.vault_url = vault_url or os.getenv("VAULT_ADDR")
        self.vault_token = vault_token or os.getenv("VAULT_TOKEN")
        self.mount_point = mount_point
        self._client: Any | None = None

        if bool(self.vault_url) != bool(self.vault_token):
            raise VaultClientError("Vault address and token must be configured together")
        if self.vault_url and self.vault_token:
            try:
                import hvac
            except ImportError as exc:
                raise VaultClientError("hvac is required when Vault is configured") from exc
            try:
                client = hvac.Client(url=self.vault_url, token=self.vault_token)
                if not client.is_authenticated():
                    raise VaultClientError("Vault authentication failed")
                self._client = client
            except VaultClientError:
                raise
            except Exception as exc:
                raise VaultClientError("Vault initialization failed") from exc

    def get_secret(
        self, path: str, key: str, default: str | None = None
    ) -> SecretResult:
        if not path or not key or path.startswith("/") or ".." in path.split("/"):
            raise ValueError("A normalized Vault path and key are required")
        if self._client is not None:
            try:
                response = self._client.secrets.kv.v2.read_secret_version(
                    path=path, mount_point=self.mount_point
                )
                value = response["data"]["data"].get(key)
            except Exception as exc:
                # A Vault failure must not silently downgrade to a weaker source.
                raise VaultClientError("Vault secret read failed") from exc
            if isinstance(value, str) and value:
                return SecretResult(value=value, source="vault", path=f"{path}/{key}")
            raise VaultClientError(f"Secret is missing in Vault: {path}/{key}")

        if self.allow_environment_fallback:
            env_key = f"{re.sub(r"[^A-Za-z0-9]+", "_", path).strip("_").upper()}_{key.upper()}"
            value = os.getenv(env_key)
            if value:
                return SecretResult(value=value, source="env", path=env_key)

        if default is not None and self.allow_development_defaults:
            return SecretResult(value=default, source="default", path="development-default")
        raise VaultClientError(f"Secret unavailable: {path}/{key}")

    def set_secret(self, path: str, data: dict[str, Any]) -> None:
        if self._client is None:
            raise VaultClientError("Vault is not configured; secret writes are disabled")
        if not path or path.startswith("/") or ".." in path.split("/") or not data:
            raise ValueError("A normalized path and non-empty secret payload are required")
        try:
            self._client.secrets.kv.v2.create_or_update_secret(
                path=path, secret=data, mount_point=self.mount_point
            )
        except Exception as exc:
            raise VaultClientError("Vault secret write failed") from exc


vault_client = VaultClient()
