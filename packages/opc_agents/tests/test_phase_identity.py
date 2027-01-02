import pytest

from opc_agents.phase_identity import (
    PhaseIdentityError, canonical_route_a, historical_identity, validate_identity,
)


@pytest.mark.parametrize("stage", range(1, 13))
def test_canonical_route_a_has_distinct_semantic_identity(stage):
    identity = canonical_route_a(stage)
    assert identity.phase_id == f"route_a.canonical.a{stage}.v1"
    assert identity.sequence_id == "route_a.canonical.v1"
    assert identity.generation == "canonical"


@pytest.mark.parametrize("stage", range(1, 13))
def test_historical_route_a_never_aliases_canonical(stage):
    legacy = historical_identity("A", stage)
    canonical = canonical_route_a(stage)
    assert legacy.stage == canonical.stage
    assert legacy.phase_id != canonical.phase_id
    assert legacy.sequence_id != canonical.sequence_id
    assert legacy.generation == "historical"


@pytest.mark.parametrize(("route", "limit"), [("A", 12), ("B", 7), ("C", 12)])
def test_historical_routes_have_isolated_sequences(route, limit):
    identities = [historical_identity(route, stage) for stage in range(1, limit + 1)]
    assert len({item.phase_id for item in identities}) == limit
    assert {item.sequence_id for item in identities} == {
        f"route_{route.lower()}.historical.v1"
    }


def test_a5_historical_and_canonical_are_not_interchangeable():
    legacy = historical_identity("A", 5)
    canonical = canonical_route_a(5)
    assert validate_identity(
        route="A", stage=5, phase_id=legacy.phase_id,
        sequence_id=legacy.sequence_id,
    ) == legacy
    assert validate_identity(
        route="A", stage=5, phase_id=canonical.phase_id,
        sequence_id=canonical.sequence_id,
    ) == canonical
    with pytest.raises(PhaseIdentityError):
        validate_identity(
            route="A", stage=5, phase_id=legacy.phase_id,
            sequence_id=canonical.sequence_id,
        )


@pytest.mark.parametrize(("route", "stage"), [("D", 1), ("A", 13), ("B", 8), ("C", 0)])
def test_invalid_route_and_stage_fail_closed(route, stage):
    with pytest.raises(PhaseIdentityError):
        historical_identity(route, stage)


def test_bool_is_not_accepted_as_stage():
    with pytest.raises(PhaseIdentityError):
        canonical_route_a(True)


def test_canonical_only_validation_rejects_historical_identity():
    legacy = historical_identity("A", 5)
    with pytest.raises(PhaseIdentityError, match="not canonical"):
        validate_identity(
            route="A", stage=5, phase_id=legacy.phase_id,
            sequence_id=legacy.sequence_id, allow_historical=False,
        )
