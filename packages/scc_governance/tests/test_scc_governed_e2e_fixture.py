from scc_core.e2e_fixture import prepare_governed_e2e_fixture


def test_governed_e2e_fixture_prepares_snapshot_authorization_and_intent(tmp_path):
    fixture = prepare_governed_e2e_fixture(tmp_path / "scc-e2e.sqlite3")

    assert fixture["project_id"]
    assert fixture["plan_id"]
    assert fixture["task_id"]
    assert fixture["request_id"]
    assert fixture["snapshot"]["snapshot_id"]
    assert fixture["authorization"].authorization_id == fixture["intent"].authorization_id
    assert fixture["dispatch_payload"]["authorization_ref"] == fixture["authorization"].authorization_id
    assert fixture["dispatch_payload"]["snapshot_id"] == fixture["snapshot"]["snapshot_id"]
