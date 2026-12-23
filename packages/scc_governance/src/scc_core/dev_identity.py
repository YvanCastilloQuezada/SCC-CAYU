"""Development-only local identity provider for SCC.

This is a temporary development adapter, not a production identity system.
It issues short-lived HMAC-signed bearer tokens. Permissions are never read
from token claims: they are resolved from server-side user configuration.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any

from .identity import AuthenticatedPrincipal


class DevelopmentIdentityError(ValueError):
    """Raised when development identity configuration or credentials are invalid."""


class DevelopmentIdentityProvider:
    """Small local user/password provider with server-side permission grants."""

    def __init__(
        self,
        *,
        secret: str,
        users: dict[str, dict[str, Any]],
        issuer: str = "scc-development",
        audience: str = "scc-local",
        token_ttl_seconds: int = 900,
        clock=time.time,
    ) -> None:
        if not isinstance(secret, str) or len(secret.encode("utf-8")) < 32:
            raise DevelopmentIdentityError("development signing secret must be at least 32 bytes")
        if not isinstance(issuer, str) or not issuer.strip():
            raise DevelopmentIdentityError("issuer must be a non-empty string")
        if not isinstance(audience, str) or not audience.strip():
            raise DevelopmentIdentityError("audience must be a non-empty string")
        if isinstance(token_ttl_seconds, bool) or not isinstance(token_ttl_seconds, int):
            raise DevelopmentIdentityError("token TTL must be an integer")
        if not 60 <= token_ttl_seconds <= 3600:
            raise DevelopmentIdentityError("development token TTL must be between 60 and 3600 seconds")
        if not isinstance(users, dict) or not users:
            raise DevelopmentIdentityError("at least one development user must be configured")

        normalized: dict[str, dict[str, Any]] = {}
        configured_principals: set[str] = set()
        for username, record in users.items():
            if not isinstance(username, str) or not username.strip():
                raise DevelopmentIdentityError("development usernames must be non-empty strings")
            if not isinstance(record, dict):
                raise DevelopmentIdentityError(f"invalid development user record: {username}")
            password = record.get("password")
            principal_id = record.get("principal_id")
            permissions = record.get("permissions", [])
            if not isinstance(password, str) or len(password) < 12:
                raise DevelopmentIdentityError(f"development password for {username} must be at least 12 characters")
            if not isinstance(principal_id, str) or not principal_id.strip():
                raise DevelopmentIdentityError(f"principal_id for {username} is required")
            if not isinstance(permissions, list) or any(
                not isinstance(item, str) or not item.strip() for item in permissions
            ):
                raise DevelopmentIdentityError(f"permissions for {username} must be a list of strings")
            normalized_username = username.strip()
            if normalized_username in normalized:
                raise DevelopmentIdentityError(f"duplicate normalized username: {normalized_username}")
            normalized_principal = principal_id.strip()
            if normalized_principal in configured_principals:
                raise DevelopmentIdentityError(f"duplicate principal_id: {normalized_principal}")
            configured_principals.add(normalized_principal)
            normalized[normalized_username] = {
                "password": password,
                "principal_id": normalized_principal,
                "permissions": frozenset(item.strip() for item in permissions),
            }

        self._secret = secret.encode("utf-8")
        self._users = normalized
        self.issuer = issuer.strip()
        self.audience = audience.strip()
        self.token_ttl_seconds = token_ttl_seconds
        self._clock = clock

    @classmethod
    def from_env(cls) -> "DevelopmentIdentityProvider":
        """Load only when explicitly enabled in a development environment."""
        if os.environ.get("SCC_ENVIRONMENT", "").strip().lower() != "development":
            raise DevelopmentIdentityError("development identity provider is disabled outside SCC_ENVIRONMENT=development")
        if os.environ.get("SCC_DEV_IDP_ENABLED", "").strip().lower() != "true":
            raise DevelopmentIdentityError("set SCC_DEV_IDP_ENABLED=true to enable the development identity provider")
        raw_users = os.environ.get("SCC_DEV_IDP_USERS_JSON", "")
        try:
            users = json.loads(raw_users)
        except json.JSONDecodeError:
            raise DevelopmentIdentityError("SCC_DEV_IDP_USERS_JSON must contain valid JSON") from None
        ttl_raw = os.environ.get("SCC_DEV_IDP_TOKEN_TTL_SECONDS", "900")
        try:
            ttl = int(ttl_raw)
        except (TypeError, ValueError):
            raise DevelopmentIdentityError("SCC_DEV_IDP_TOKEN_TTL_SECONDS must be an integer") from None
        return cls(
            secret=os.environ.get("SCC_DEV_IDP_SECRET", ""),
            users=users,
            issuer=os.environ.get("SCC_DEV_IDP_ISSUER", "scc-development"),
            audience=os.environ.get("SCC_DEV_IDP_AUDIENCE", "scc-local"),
            token_ttl_seconds=ttl,
        )

    @staticmethod
    def _b64encode(value: bytes) -> str:
        return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")

    @staticmethod
    def _b64decode(value: str) -> bytes:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))

    def authenticate(self, username: str, password: str) -> str:
        """Validate configured credentials and issue a short-lived access token."""
        if not isinstance(username, str) or not isinstance(password, str):
            raise DevelopmentIdentityError("invalid development credentials")
        record = self._users.get(username.strip())
        candidate = password.encode("utf-8")
        expected = record["password"].encode("utf-8") if record else secrets.token_bytes(32)
        if record is None or not hmac.compare_digest(candidate, expected):
            raise DevelopmentIdentityError("invalid development credentials")

        now = int(self._clock())
        payload = {
            "iss": self.issuer,
            "aud": self.audience,
            "sub": record["principal_id"],
            "iat": now,
            "nbf": now,
            "exp": now + self.token_ttl_seconds,
            "jti": secrets.token_urlsafe(16),
        }
        encoded = self._b64encode(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        )
        signature = hmac.new(self._secret, encoded.encode("ascii"), hashlib.sha256).digest()
        return encoded + "." + self._b64encode(signature)

    def resolve(self, environ: dict[str, Any]) -> AuthenticatedPrincipal | None:
        """Resolve a verified token into the existing SCC principal contract."""
        header = environ.get("HTTP_X_SCC_USER_AUTHORIZATION")
        if not isinstance(header, str):
            return None
        scheme, separator, token = header.partition(" ")
        if not separator or scheme.lower() != "bearer" or not token or " " in token:
            return None
        try:
            encoded, signature_text = token.split(".", 1)
            supplied_signature = self._b64decode(signature_text)
            expected_signature = hmac.new(
                self._secret, encoded.encode("ascii"), hashlib.sha256
            ).digest()
            if not hmac.compare_digest(supplied_signature, expected_signature):
                return None
            payload = json.loads(self._b64decode(encoded))
            if not isinstance(payload, dict):
                return None
            now = int(self._clock())
            if payload.get("iss") != self.issuer or payload.get("aud") != self.audience:
                return None
            if not isinstance(payload.get("sub"), str):
                return None
            if isinstance(payload.get("iat"), bool) or not isinstance(payload.get("iat"), int):
                return None
            if isinstance(payload.get("nbf"), bool) or not isinstance(payload.get("nbf"), int):
                return None
            if isinstance(payload.get("exp"), bool) or not isinstance(payload.get("exp"), int):
                return None
            if payload["iat"] > now + 30 or payload["nbf"] > now or payload["exp"] <= now:
                return None
            if payload["exp"] - payload["iat"] > self.token_ttl_seconds:
                return None
            record = next(
                (item for item in self._users.values()
                 if item["principal_id"] == payload["sub"]),
                None,
            )
            if record is None:
                return None
            return AuthenticatedPrincipal(
                principal_id=record["principal_id"],
                issuer=self.issuer,
                permissions=record["permissions"],
            )
        except (ValueError, TypeError, KeyError, UnicodeDecodeError, json.JSONDecodeError, binascii.Error):
            return None

    def principal_resolver(self):
        """Return the callback expected by create_copilot_http_app/create_app."""
        return self.resolve


def build_development_principal_resolver_from_env():
    """Build a development resolver; never silently fall back to this provider."""
    return DevelopmentIdentityProvider.from_env().principal_resolver()


def main() -> None:
    """Issue a development user token interactively; never expose a network login route."""
    import getpass
    import sys

    try:
        provider = DevelopmentIdentityProvider.from_env()
        username = input("SCC development username: ").strip()
        password = getpass.getpass("SCC development password: ")
        token = provider.authenticate(username, password)
    except (DevelopmentIdentityError, EOFError, KeyboardInterrupt) as exc:
        message = "authentication cancelled" if isinstance(exc, KeyboardInterrupt) else str(exc)
        print(f"SCC development token not issued: {message}", file=sys.stderr)
        return

    print(token)
    print(
        "Use as X-SCC-User-Authorization: Bearer <token>; "
        "keep Authorization for the SCC service token.",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
