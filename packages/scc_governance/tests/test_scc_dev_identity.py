from __future__ import annotations

import base64
import json

import pytest

from scc_core.dev_identity import (
    DevelopmentIdentityError,
    DevelopmentIdentityProvider,
)


def provider(clock=lambda: 1_800_000_000):
    return DevelopmentIdentityProvider(
        secret="development-only-secret-with-at-least-32-bytes",
        users={
            "developer": {
                "password_hash": DevelopmentIdentityProvider.hash_password("local-development-password", salt=b"0123456789abcdef"),
                "principal_id": "dev:developer",
                "permissions": ["copilot:use", "lifecycle:prepare"],
            }
        },
        issuer="scc-dev-test",
        audience="scc-test",
        token_ttl_seconds=300,
        clock=clock,
    )


def bearer(token):
    return {"HTTP_X_SCC_USER_AUTHORIZATION": "Bearer " + token}


def test_authenticate_and_resolve_uses_server_side_permissions():
    idp = provider()
    token = idp.authenticate("developer", "local-development-password")

    principal = idp.resolve(bearer(token))

    assert principal is not None
    assert principal.principal_id == "dev:developer"
    assert principal.issuer == "scc-dev-test"
    assert principal.permissions == frozenset({"copilot:use", "lifecycle:prepare"})


def test_invalid_password_is_rejected_without_disclosing_username_state():
    idp = provider()
    with pytest.raises(DevelopmentIdentityError, match="invalid development credentials"):
        idp.authenticate("developer", "wrong-password")
    with pytest.raises(DevelopmentIdentityError, match="invalid development credentials"):
        idp.authenticate("unknown", "wrong-password")


def test_token_tampering_and_wrong_audience_are_rejected():
    idp = provider()
    token = idp.authenticate("developer", "local-development-password")
    encoded, signature = token.split(".")
    tampered = encoded[:-1] + ("A" if encoded[-1] != "A" else "B") + "." + signature
    assert idp.resolve(bearer(tampered)) is None

    other_audience = DevelopmentIdentityProvider(
        secret="development-only-secret-with-at-least-32-bytes",
        users={"developer": {
            "password_hash": DevelopmentIdentityProvider.hash_password("local-development-password", salt=b"0123456789abcdef"),
            "principal_id": "dev:developer",
            "permissions": ["copilot:use"],
        }},
        issuer="scc-dev-test",
        audience="different-audience",
        token_ttl_seconds=300,
        clock=lambda: 1_800_000_000,
    )
    assert other_audience.resolve(bearer(token)) is None


def test_expired_token_is_rejected():
    now = [1_800_000_000]
    idp = provider(clock=lambda: now[0])
    token = idp.authenticate("developer", "local-development-password")
    now[0] += 301
    assert idp.resolve(bearer(token)) is None


def test_permissions_injected_into_token_are_not_authoritative():
    idp = provider()
    token = idp.authenticate("developer", "local-development-password")
    encoded, signature = token.split(".")
    payload = json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))
    payload["permissions"] = ["project-profile:approve", "preparation-bundle:approve"]
    altered = base64.urlsafe_b64encode(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).rstrip(b"=").decode()
    assert idp.resolve(bearer(altered + "." + signature)) is None


def test_requires_explicit_development_environment(monkeypatch):
    monkeypatch.setenv("SCC_ENVIRONMENT", "production")
    monkeypatch.setenv("SCC_DEV_IDP_ENABLED", "true")
    with pytest.raises(DevelopmentIdentityError, match="disabled outside"):
        DevelopmentIdentityProvider.from_env()


def test_requires_explicit_enable_flag_and_valid_configuration(monkeypatch):
    monkeypatch.setenv("SCC_ENVIRONMENT", "development")
    monkeypatch.setenv("SCC_DEV_IDP_ENABLED", "false")
    with pytest.raises(DevelopmentIdentityError, match="SCC_DEV_IDP_ENABLED=true"):
        DevelopmentIdentityProvider.from_env()


def test_rejects_weak_secret_and_invalid_ttl():
    with pytest.raises(DevelopmentIdentityError, match="at least 32 bytes"):
        DevelopmentIdentityProvider(secret="short", users={"a": {
            "password_hash": DevelopmentIdentityProvider.hash_password("long-enough-password", salt=b"0123456789abcdef"), "principal_id": "dev:a"
        }})
    with pytest.raises(DevelopmentIdentityError, match="between 60 and 3600"):
        DevelopmentIdentityProvider(
            secret="development-only-secret-with-at-least-32-bytes",
            users={"a": {"password_hash": DevelopmentIdentityProvider.hash_password("long-enough-password", salt=b"0123456789abcdef"), "principal_id": "dev:a"}},
            token_ttl_seconds=30,
        )


def test_user_token_uses_dedicated_header_not_service_authorization():
    idp = provider()
    token = idp.authenticate('developer', 'local-development-password')
    assert idp.resolve({'HTTP_AUTHORIZATION': 'Bearer ' + token}) is None
    principal = idp.resolve({'HTTP_X_SCC_USER_AUTHORIZATION': 'Bearer ' + token})
    assert principal is not None
    assert principal.principal_id == 'dev:developer'


def test_malformed_base64_token_is_rejected():
    idp = provider()
    assert idp.resolve({'HTTP_X_SCC_USER_AUTHORIZATION': 'Bearer !!!.%%%'}) is None


def test_duplicate_principal_ids_are_rejected():
    with pytest.raises(DevelopmentIdentityError, match='duplicate principal_id'):
        DevelopmentIdentityProvider(
            secret='development-only-secret-with-at-least-32-bytes',
            users={
                'one': {'password_hash': DevelopmentIdentityProvider.hash_password('long-password-one', salt=b'0123456789abcdef'), 'principal_id': 'same'},
                'two': {'password_hash': DevelopmentIdentityProvider.hash_password('long-password-two', salt=b'fedcba9876543210'), 'principal_id': 'same'},
            },
        )


def test_interactive_cli_issues_token_only_when_development_is_enabled(monkeypatch, capsys):
    import getpass
    from scc_core import dev_identity

    monkeypatch.setenv("SCC_ENVIRONMENT", "development")
    monkeypatch.setenv("SCC_DEV_IDP_ENABLED", "true")
    monkeypatch.setenv("SCC_DEV_IDP_SECRET", "development-only-secret-with-at-least-32-bytes")
    monkeypatch.setenv(
        "SCC_DEV_IDP_USERS_JSON",
        json.dumps({"developer": {
            "password_hash": DevelopmentIdentityProvider.hash_password("local-development-password", salt=b"0123456789abcdef"),
            "principal_id": "dev:developer",
            "permissions": ["copilot:use"],
        }}),
    )
    monkeypatch.setattr("builtins.input", lambda _prompt: "developer")
    monkeypatch.setattr(getpass, "getpass", lambda _prompt: "local-development-password")

    dev_identity.main()

    captured = capsys.readouterr()
    token = captured.out.strip()
    assert token.count(".") == 1
    assert "X-SCC-User-Authorization" in captured.err
    idp = DevelopmentIdentityProvider.from_env()
    assert idp.resolve({"HTTP_X_SCC_USER_AUTHORIZATION": "Bearer " + token}) is not None


def test_interactive_cli_fails_closed_outside_development(monkeypatch, capsys):
    from scc_core import dev_identity

    monkeypatch.setenv("SCC_ENVIRONMENT", "production")
    monkeypatch.setenv("SCC_DEV_IDP_ENABLED", "true")
    dev_identity.main()
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "not issued" in captured.err


def test_plaintext_password_configuration_is_rejected():
    with pytest.raises(DevelopmentIdentityError, match="plaintext passwords are not accepted"):
        DevelopmentIdentityProvider(
            secret="development-only-secret-with-at-least-32-bytes",
            users={"developer": {"password_hash": DevelopmentIdentityProvider.hash_password("local-development-password", salt=b"0123456789abcdef"),
                                 "principal_id": "dev:developer"}},
        )


def test_login_attempts_are_locked_after_five_failures():
    now = [100.0]
    idp = DevelopmentIdentityProvider(
        secret="development-only-secret-with-at-least-32-bytes",
        users={"developer": {
            "password_hash": DevelopmentIdentityProvider.hash_password(
                "local-development-password", salt=b"0123456789abcdef"
            ),
            "principal_id": "dev:developer",
        }},
        monotonic_clock=lambda: now[0],
    )
    for _ in range(5):
        with pytest.raises(DevelopmentIdentityError, match="invalid development credentials"):
            idp.authenticate("developer", "wrong-password")
    with pytest.raises(DevelopmentIdentityError, match="lockout window"):
        idp.authenticate("developer", "local-development-password")
    now[0] += 61
    assert idp.authenticate("developer", "local-development-password")


def test_token_with_extra_claim_is_rejected():
    idp = provider()
    token = idp.authenticate("developer", "local-development-password")
    encoded, signature = token.split(".")
    payload = json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))
    payload["permissions"] = ["execution:dispatch"]
    changed = base64.urlsafe_b64encode(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).rstrip(b"=").decode()
    assert idp.resolve(bearer(changed + "." + signature)) is None


def test_token_ttl_is_capped_at_fifteen_minutes():
    with pytest.raises(DevelopmentIdentityError, match="60 and 900"):
        DevelopmentIdentityProvider(
            secret="development-only-secret-with-at-least-32-bytes",
            users={"developer": {
                "password_hash": DevelopmentIdentityProvider.hash_password(
                    "local-development-password", salt=b"0123456789abcdef"
                ),
                "principal_id": "dev:developer",
            }},
            token_ttl_seconds=1800,
        )
