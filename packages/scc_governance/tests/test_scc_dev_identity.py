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
                "password": "local-development-password",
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
            "password": "local-development-password",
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
            "password": "long-enough-password", "principal_id": "dev:a"
        }})
    with pytest.raises(DevelopmentIdentityError, match="between 60 and 3600"):
        DevelopmentIdentityProvider(
            secret="development-only-secret-with-at-least-32-bytes",
            users={"a": {"password": "long-enough-password", "principal_id": "dev:a"}},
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
                'one': {'password': 'long-password-one', 'principal_id': 'same'},
                'two': {'password': 'long-password-two', 'principal_id': 'same'},
            },
        )
