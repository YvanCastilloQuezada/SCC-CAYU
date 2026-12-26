"""Short-lived HMAC workload credentials for SCC; permissions remain server-side."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from typing import Any

from .errors import AuthorizationError, ValidationError
from .identity import AuthenticatedPrincipal

KID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
DEFAULT_AUDIENCE = "scc-workload-api"


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64d(value: str) -> bytes:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 16384
        or not re.fullmatch(r"[A-Za-z0-9_-]+", value)
    ):
        raise ValueError("invalid base64 value")
    decoded = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    # Reject non-canonical encodings, including altered unused padding bits.
    if _b64e(decoded) != value:
        raise ValueError("non-canonical base64 value")
    return decoded


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def issue_workload_token(*, key_id: str, secret: str, issuer: str,
                         principal_id: str, motor_id: str,
                         audience: str = DEFAULT_AUDIENCE,
                         lifetime_seconds: int = 60, now: int | None = None) -> str:
    """Issue a unique token for exactly one request. Never reuse a token."""
    if (not isinstance(key_id, str) or not KID_RE.fullmatch(key_id)
            or not isinstance(secret, str) or len(secret.encode()) < 32):
        raise ValidationError("invalid workload key id or secret (minimum 32 bytes)")
    if isinstance(lifetime_seconds, bool) or not isinstance(lifetime_seconds, int) or not 1 <= lifetime_seconds <= 300:
        raise ValidationError("token lifetime must be 1..300 seconds")
    for name, value in (("issuer", issuer), ("principal_id", principal_id),
                        ("motor_id", motor_id), ("audience", audience)):
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{name} must be a non-empty string")
    issued = int(time.time()) if now is None else int(now)
    header = {"alg": "HS256", "typ": "SCC-WORKLOAD", "kid": key_id}
    claims = {"iss": issuer, "sub": principal_id, "motor_id": motor_id,
              "aud": audience, "iat": issued, "exp": issued + lifetime_seconds,
              "jti": secrets.token_urlsafe(24)}
    signing = _b64e(_canonical(header)) + "." + _b64e(_canonical(claims))
    signature = hmac.new(secret.encode(), signing.encode("ascii"), hashlib.sha256).digest()
    return signing + "." + _b64e(signature)


class WorkloadTokenVerifier:
    """Verify workload credentials and atomically reject jti replay in SCC SQLite."""

    def __init__(self, database: str | Path, key_config: dict[str, Any], *,
                 audience: str = DEFAULT_AUDIENCE, clock_skew_seconds: int = 15):
        self.database = str(database)
        self.audience = audience
        self.clock_skew_seconds = clock_skew_seconds
        if self.database == ":memory:" or not isinstance(key_config, dict) or not key_config:
            raise ValidationError("workload verifier requires file-backed DB and non-empty key configuration")
        self.keys: dict[str, dict[str, Any]] = {}
        for kid, cfg in key_config.items():
            if not isinstance(kid, str) or not KID_RE.fullmatch(kid) or not isinstance(cfg, dict):
                raise ValidationError("invalid workload key entry")
            secret, issuer = cfg.get("secret"), cfg.get("issuer")
            subject, motor_id, permissions = cfg.get("principal_id"), cfg.get("motor_id"), cfg.get("permissions")
            if not isinstance(secret, str) or len(secret.encode()) < 32:
                raise ValidationError(f"{kid}: secret must contain at least 32 bytes")
            if not all(isinstance(v, str) and v.strip() for v in (issuer, subject, motor_id)):
                raise ValidationError(f"{kid}: issuer, principal_id and motor_id are required")
            if (not isinstance(permissions, list) or not permissions
                    or any(not isinstance(p, str) or not p.strip() for p in permissions)):
                raise ValidationError(f"{kid}: explicit permissions are required")
            self.keys[kid] = {"secret": secret, "issuer": issuer,
                              "principal_id": subject, "motor_id": motor_id,
                              "permissions": frozenset(permissions)}
        Path(self.database).expanduser().parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as conn:
            conn.execute("PRAGMA busy_timeout=10000")
            conn.execute("""CREATE TABLE IF NOT EXISTS scc_workload_token_jti (
                jti_hash TEXT PRIMARY KEY, expires_at INTEGER NOT NULL, consumed_at INTEGER NOT NULL
            )""")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_scc_workload_token_expiry "
                         "ON scc_workload_token_jti(expires_at)")
            conn.commit()

    @classmethod
    def from_environment(cls, database: str | Path):
        raw = os.environ.get("SCC_WORKLOAD_TOKEN_KEYS", "").strip()
        if not raw:
            return None
        try:
            config = json.loads(raw)
        except json.JSONDecodeError:
            raise ValidationError("SCC_WORKLOAD_TOKEN_KEYS must be valid JSON") from None
        audience = os.environ.get("SCC_WORKLOAD_TOKEN_AUDIENCE", DEFAULT_AUDIENCE).strip() or DEFAULT_AUDIENCE
        return cls(database, config, audience=audience)

    def resolve(self, environ: dict[str, Any]) -> AuthenticatedPrincipal | None:
        token = environ.get("HTTP_X_SCC_WORKLOAD_TOKEN", "")
        if not isinstance(token, str) or not token:
            return None
        try:
            parts = token.split(".")
            if len(parts) != 3:
                raise ValueError("token format")
            header, claims = json.loads(_b64d(parts[0])), json.loads(_b64d(parts[1]))
            if not isinstance(header, dict) or not isinstance(claims, dict):
                raise ValueError("token JSON")
            kid = header.get("kid")
            if header != {"alg": "HS256", "typ": "SCC-WORKLOAD", "kid": kid}:
                raise ValueError("token header")
            key = self.keys.get(kid)
            if key is None:
                raise ValueError("unknown key")
            signed = (parts[0] + "." + parts[1]).encode("ascii")
            expected = hmac.new(key["secret"].encode(), signed, hashlib.sha256).digest()
            if not hmac.compare_digest(expected, _b64d(parts[2])):
                raise ValueError("signature")
            now, issued, expiry = int(time.time()), claims.get("iat"), claims.get("exp")
            if (isinstance(issued, bool) or not isinstance(issued, int)
                    or isinstance(expiry, bool) or not isinstance(expiry, int)
                    or issued > now + self.clock_skew_seconds
                    or expiry <= now - self.clock_skew_seconds
                    or expiry <= issued or expiry - issued > 300):
                raise ValueError("token time")
            if (claims.get("iss"), claims.get("sub"), claims.get("motor_id"), claims.get("aud")) != (
                key["issuer"], key["principal_id"], key["motor_id"], self.audience
            ):
                raise ValueError("token identity")
            jti = claims.get("jti")
            if not isinstance(jti, str) or not 20 <= len(jti) <= 128:
                raise ValueError("token jti")
            digest = hashlib.sha256(jti.encode()).hexdigest()
            with closing(sqlite3.connect(self.database, timeout=10, isolation_level=None)) as conn:
                conn.execute("PRAGMA busy_timeout=10000")
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("DELETE FROM scc_workload_token_jti WHERE expires_at < ?", (now,))
                try:
                    conn.execute("INSERT INTO scc_workload_token_jti VALUES(?,?,?)",
                                 (digest, expiry, now))
                except sqlite3.IntegrityError:
                    conn.rollback()
                    raise ValueError("token replay") from None
                conn.commit()
            return AuthenticatedPrincipal(
                key["principal_id"], key["permissions"], key["issuer"], key["motor_id"]
            )
        except (ValueError, TypeError, KeyError, UnicodeDecodeError,
                json.JSONDecodeError, sqlite3.Error):
            raise AuthorizationError("workload credential is invalid, expired, or already used") from None
