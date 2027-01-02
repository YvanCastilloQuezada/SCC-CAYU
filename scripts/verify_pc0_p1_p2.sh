#!/usr/bin/env bash
# Targeted PC0/P1/P2 verification. Run from repository root.
# No production database, CAYU worker or external service is started.

run_suite() {
    suite_name="$1"
    suite_path="$2"
    printf '\n=== %s ===\n' "$suite_name"
    PYTHONPATH="packages/scc_governance/src:packages/opc_agents/src${PYTHONPATH:+:${PYTHONPATH}}" python -m pytest -q "$suite_path"
    return "$?"
}

run_suite "PC0 — Phase 0 baseline" "packages/scc_governance/tests/test_phase_zero_baseline.py"
pc0_status=$?

run_suite "P1 — Durable intake" "packages/scc_governance/tests/test_intake_requests.py"
p1_status=$?

run_suite "P2 — Canonical Route A adapter" "packages/opc_agents/tests/test_canonical_route_a_adapter.py"
p2_adapter_status=$?

run_suite "P2 — Route contract catalogue" "packages/opc_agents/tests/test_route_contract_catalog.py"
p2_catalog_status=$?

run_suite "P2 — Lifecycle governance regression" "packages/opc_agents/tests/test_lifecycle_service.py"
p2_lifecycle_status=$?

printf '\n=== RESULT SUMMARY ===\n'
printf 'PC0_STATUS=%s\n' "$pc0_status"
printf 'P1_STATUS=%s\n' "$p1_status"
printf 'P2_ADAPTER_STATUS=%s\n' "$p2_adapter_status"
printf 'P2_CATALOG_STATUS=%s\n' "$p2_catalog_status"
printf 'P2_LIFECYCLE_STATUS=%s\n' "$p2_lifecycle_status"

if [ "$pc0_status" -ne 0 ] || [ "$p1_status" -ne 0 ] || [ "$p2_adapter_status" -ne 0 ] || [ "$p2_catalog_status" -ne 0 ] || [ "$p2_lifecycle_status" -ne 0 ]; then
    printf 'RESULT=FAILED_OR_BLOCKED\n'
else
    printf 'RESULT=TARGETED_TESTS_PASSED\n'
fi
