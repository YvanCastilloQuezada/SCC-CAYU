#!/usr/bin/env bash
# Targeted local verification for Phase 0 and P1.
# Run from the SCC-CAYU repository root. No database or production service is touched.

printf '\n=== PC0: baseline catalogue ===\n'
PYTHONPATH="packages/scc_governance/src${PYTHONPATH:+:${PYTHONPATH}}" python -m pytest -q packages/scc_governance/tests/test_phase_zero_baseline.py

PC0_STATUS=$?

printf '\n=== P1: durable intake request store ===\n'
PYTHONPATH="packages/scc_governance/src${PYTHONPATH:+:${PYTHONPATH}}" python -m pytest -q packages/scc_governance/tests/test_intake_requests.py

P1_STATUS=$?

printf '\n=== RESULT SUMMARY ===\n'
printf 'PC0_STATUS=%s\n' "$PC0_STATUS"
printf 'P1_STATUS=%s\n' "$P1_STATUS"

if [ "$PC0_STATUS" -ne 0 ] || [ "$P1_STATUS" -ne 0 ]; then
    printf 'RESULT=FAILED_OR_BLOCKED\n'
else
    printf 'RESULT=TARGETED_TESTS_PASSED\n'
fi
