"""Development-only local identity provider for SCC.

Temporary adapter for local development. Passwords are stored as PBKDF2-SHA256
verifiers; access tokens are short-lived HMAC-SHA256 credentials. Not for production.
"""
from __future__ import annotations
import base64, binascii, hashlib, hmac, json, os, secrets, threading, time
from typing import Any
from .identity import AuthenticatedPrincipal

class DevelopmentIdentityError(ValueError):
    """Invalid development identity configuration or credentials."""

class DevelopmentIdentityProvider:
    """Local development identity with hashed passwords and bounded login attempts."""
    PASSWORD_ITERATIONS = 310_000
    PASSWORD_SALT_BYTES = 16
    TOKEN_SIGNATURE_BYTES = hashlib.sha256().digest_size
    MAX_TOKEN_CHARS = 4096
    MAX_USERNAME_CHARS = 128
    MAX_FAILURES = 5
    FAILURE_WINDOW_SECONDS = 60
    LOCKOUT_SECONDS = 60
    _DUMMY_SALT = b"scc-dev-idp-dummy"

    def __init__(self, *, secret: str, users: dict[str, dict[str, Any]],
                 issuer: str = "scc-development", audience: str = "scc-local",
                 token_ttl_seconds: int = 900, clock=time.time,
                 monotonic_clock=time.monotonic) -> None:
        if not isinstance(secret, str) or len(secret.encode("utf-8")) < 32:
            raise DevelopmentIdentityError("development signing secret must be at least 32 bytes")
        if not isinstance(issuer, str) or not issuer.strip() or len(issuer) > 256:
            raise DevelopmentIdentityError("issuer must be a non-empty string of at most 256 characters")
        if not isinstance(audience, str) or not audience.strip() or len(audience) > 256:
            raise DevelopmentIdentityError("audience must be a non-empty string of at most 256 characters")
        if isinstance(token_ttl_seconds, bool) or not isinstance(token_ttl_seconds, int):
            raise DevelopmentIdentityError("token TTL must be an integer")
        if not 60 <= token_ttl_seconds <= 900:
            raise DevelopmentIdentityError("development token TTL must be between 60 and 900 seconds")
        if not isinstance(users, dict) or not users or len(users) > 100:
            raise DevelopmentIdentityError("configure between 1 and 100 development users")
        normalized, principals = {}, set()
        for username, record in users.items():
            if not isinstance(username, str) or not username.strip() or len(username.strip()) > self.MAX_USERNAME_CHARS:
                raise DevelopmentIdentityError("development usernames must contain 1..128 characters")
            if not isinstance(record, dict):
                raise DevelopmentIdentityError(f"invalid development user record: {username}")
            password_hash, principal_id = record.get("password_hash"), record.get("principal_id")
            permissions = record.get("permissions", [])
            self._validate_password_hash(password_hash, username)
            if not isinstance(principal_id, str) or not principal_id.strip() or len(principal_id) > 256:
                raise DevelopmentIdentityError(f"principal_id for {username} must contain 1..256 characters")
            if not isinstance(permissions, list) or len(permissions) > 100 or any(
                not isinstance(p, str) or not p.strip() or len(p) > 128 for p in permissions
            ):
                raise DevelopmentIdentityError(f"permissions for {username} must be a list of bounded strings")
            key, subject = username.strip(), principal_id.strip()
            if key in normalized:
                raise DevelopmentIdentityError(f"duplicate normalized username: {key}")
            if subject in principals:
                raise DevelopmentIdentityError(f"duplicate principal_id: {subject}")
            principals.add(subject)
            normalized[key] = {"password_hash": password_hash, "principal_id": subject,
                                "permissions": frozenset(p.strip() for p in permissions)}
        self._secret, self._users = secret.encode(), normalized
        self.issuer, self.audience = issuer.strip(), audience.strip()
        self.token_ttl_seconds, self._clock = token_ttl_seconds, clock
        self._monotonic_clock = monotonic_clock
        self._failures: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    @classmethod
    def hash_password(cls, password: str, *, salt: bytes | None = None) -> str:
        """Create PBKDF2-SHA256 verifier for SCC_DEV_IDP_USERS_JSON."""
        if not isinstance(password, str) or not 12 <= len(password) <= 1024:
            raise DevelopmentIdentityError("password must contain 12..1024 characters")
        salt = secrets.token_bytes(cls.PASSWORD_SALT_BYTES) if salt is None else salt
        if not isinstance(salt, bytes) or len(salt) != cls.PASSWORD_SALT_BYTES:
            raise DevelopmentIdentityError("password salt must be exactly 16 bytes")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, cls.PASSWORD_ITERATIONS)
        return "pbkdf2_sha256$" + str(cls.PASSWORD_ITERATIONS) + "$" + cls._b64encode(salt) + "$" + cls._b64encode(digest)

    @classmethod
    def _validate_password_hash(cls, encoded: Any, username: str) -> None:
        if not isinstance(encoded, str):
            raise DevelopmentIdentityError(f"password_hash for {username} is required; plaintext passwords are not accepted")
        parts = encoded.split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
            raise DevelopmentIdentityError(f"password_hash for {username} must use pbkdf2_sha256 format")
        try:
            iterations, salt, digest = int(parts[1]), cls._b64decode(parts[2]), cls._b64decode(parts[3])
        except (ValueError, TypeError, binascii.Error):
            raise DevelopmentIdentityError(f"password_hash for {username} is malformed") from None
        if iterations != cls.PASSWORD_ITERATIONS or len(salt) != 16 or len(digest) != 32:
            raise DevelopmentIdentityError(f"password_hash for {username} has unsupported parameters")

    @classmethod
    def from_env(cls) -> "DevelopmentIdentityProvider":
        if os.environ.get("SCC_ENVIRONMENT", "").strip().lower() != "development":
            raise DevelopmentIdentityError("development identity provider is disabled outside SCC_ENVIRONMENT=development")
        if os.environ.get("SCC_DEV_IDP_ENABLED", "").strip().lower() != "true":
            raise DevelopmentIdentityError("set SCC_DEV_IDP_ENABLED=true to enable the development identity provider")
        try:
            users = json.loads(os.environ.get("SCC_DEV_IDP_USERS_JSON", ""))
            ttl = int(os.environ.get("SCC_DEV_IDP_TOKEN_TTL_SECONDS", "900"))
        except json.JSONDecodeError:
            raise DevelopmentIdentityError("SCC_DEV_IDP_USERS_JSON must contain valid JSON") from None
        except (TypeError, ValueError):
            raise DevelopmentIdentityError("SCC_DEV_IDP_TOKEN_TTL_SECONDS must be an integer") from None
        return cls(secret=os.environ.get("SCC_DEV_IDP_SECRET", ""), users=users,
                   issuer=os.environ.get("SCC_DEV_IDP_ISSUER", "scc-development"),
                   audience=os.environ.get("SCC_DEV_IDP_AUDIENCE", "scc-local"),
                   token_ttl_seconds=ttl)

    @staticmethod
    def _b64encode(value: bytes) -> str:
        return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")

    @staticmethod
    def _b64decode(value: str) -> bytes:
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
        if not isinstance(value, str) or not value or any(ch not in alphabet for ch in value):
            raise ValueError("invalid base64url")
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))

    @classmethod
    def _verify_password(cls, encoded: str, password: str) -> bool:
        try:
            _, iterations, salt, digest = encoded.split("$")
            actual = hashlib.pbkdf2_hmac("sha256", password.encode(), cls._b64decode(salt), int(iterations))
            return hmac.compare_digest(actual, cls._b64decode(digest))
        except (ValueError, TypeError, binascii.Error):
            return False

    def _is_locked(self, username: str) -> bool:
        now = self._monotonic_clock()
        with self._lock:
            recent = [t for t in self._failures.get(username, []) if now - t < self.LOCKOUT_SECONDS]
            if not recent:
                self._failures.pop(username, None)
                return False
            self._failures[username] = recent
            return len(recent) >= self.MAX_FAILURES

    def _record_failure(self, username: str) -> None:
        now = self._monotonic_clock()
        with self._lock:
            recent = [t for t in self._failures.get(username, []) if now - t < self.FAILURE_WINDOW_SECONDS]
            recent.append(now)
            self._failures[username] = recent

    def authenticate(self, username: str, password: str) -> str:
        if (not isinstance(username, str) or not isinstance(password, str) or not username.strip()
                or len(username) > self.MAX_USERNAME_CHARS or len(password) > 1024):
            raise DevelopmentIdentityError("invalid development credentials")
        key, record = username.strip(), self._users.get(username.strip())
        if self._is_locked(key):
            raise DevelopmentIdentityError("invalid development credentials; retry after the lockout window")
        if record is None:
            hashlib.pbkdf2_hmac("sha256", password.encode(), self._DUMMY_SALT, self.PASSWORD_ITERATIONS)
            valid = False
        else:
            valid = self._verify_password(record["password_hash"], password)
        if not valid:
            self._record_failure(key)
            raise DevelopmentIdentityError("invalid development credentials")
        with self._lock:
            self._failures.pop(key, None)
        now = int(self._clock())
        payload = {"iss": self.issuer, "aud": self.audience, "sub": record["principal_id"],
                   "iat": now, "nbf": now, "exp": now + self.token_ttl_seconds,
                   "jti": secrets.token_urlsafe(24)}
        encoded = self._b64encode(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())
        signature = hmac.new(self._secret, encoded.encode("ascii"), hashlib.sha256).digest()
        return encoded + "." + self._b64encode(signature)

    def resolve(self, environ: dict[str, Any]) -> AuthenticatedPrincipal | None:
        header = environ.get("HTTP_X_SCC_USER_AUTHORIZATION")
        if not isinstance(header, str) or len(header) > self.MAX_TOKEN_CHARS + 7:
            return None
        scheme, sep, token = header.partition(" ")
        if not sep or scheme.lower() != "bearer" or not token or " " in token or token.count(".") != 1:
            return None
        try:
            encoded, signature_text = token.split(".")
            signature = self._b64decode(signature_text)
            if len(signature) != self.TOKEN_SIGNATURE_BYTES:
                return None
            expected = hmac.new(self._secret, encoded.encode("ascii"), hashlib.sha256).digest()
            if not hmac.compare_digest(signature, expected):
                return None
            payload = json.loads(self._b64decode(encoded))
            required = {"iss", "aud", "sub", "iat", "nbf", "exp", "jti"}
            if not isinstance(payload, dict) or set(payload) != required:
                return None
            now = int(self._clock())
            if payload["iss"] != self.issuer or payload["aud"] != self.audience:
                return None
            if not isinstance(payload["sub"], str) or not payload["sub"]:
                return None
            if not isinstance(payload["jti"], str) or len(payload["jti"]) < 20:
                return None
            for field in ("iat", "nbf", "exp"):
                if isinstance(payload[field], bool) or not isinstance(payload[field], int):
                    return None
            if payload["iat"] > now + 30 or payload["nbf"] > now + 30:
                return None
            if payload["nbf"] < payload["iat"] - 30 or payload["exp"] <= now:
                return None
            if payload["exp"] <= payload["iat"] or payload["exp"] - payload["iat"] > self.token_ttl_seconds:
                return None
            record = next((r for r in self._users.values() if r["principal_id"] == payload["sub"]), None)
            if record is None:
                return None
            return AuthenticatedPrincipal(principal_id=record["principal_id"], issuer=self.issuer,
                                          permissions=record["permissions"])
        except (ValueError, TypeError, KeyError, UnicodeDecodeError, json.JSONDecodeError, binascii.Error):
            return None

    def principal_resolver(self):
        return self.resolve


def build_development_principal_resolver_from_env():
    return DevelopmentIdentityProvider.from_env().principal_resolver()


def main() -> None:
    import getpass, sys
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
    print("Use as X-SCC-User-Authorization: Bearer <token>; keep Authorization for the SCC service token.", file=sys.stderr)


if __name__ == "__main__":
    main()
