# SCC–OPC Prompt Validation Policy Integration Tests

**Status:** implementation committed; CI verification pending  
**Scope:** real SCC SQLite governance resolver consumed by OPC prompt validation  
**Boundary:** this integration prepares and validates prompt manifests only. It does not approve execution, create an execution authorization, dispatch CAYU work, or activate a worker.

## Ownership and data flow

1. SCC Governance owns the immutable `prompt_validation_policy_revision`, its provenance, approval and revocation ledger.
2. `ApprovedGovernanceResourceResolver` resolves the current revision from the canonical file-backed `SQLiteStore`, validates the resource schema and source provenance, and returns only a live approval bound to the exact project, resource type, resource ID, revision and content digest.
3. OPC `PromptManifestValidator` consumes that read-only binding and independently recomputes the nine allowlisted manifest checks.
4. A collection of manifests is ready for the SCC approval stage only when every required result passes. One failed result blocks the collection.
5. A PASS is validation evidence only. It is not human approval, execution authorization, permission to dispatch, or evidence of completed CAYU execution.

No parallel approval ledger, resolver, or policy runtime is introduced.

## Integration test coverage

File: `packages/opc_agents/tests/test_prompt_validation_scc_integration.py`

The tests use a real temporary file-backed SCC SQLite database, `GovernanceResourceStore`, `GovernanceDecisionService`, `ApprovedGovernanceResourceResolver`, and OPC `PromptManifestValidator`. They do not replace the resolver method with a mock.

| Case | Expected result |
|---|---|
| Exact live SCC approval | Resolver returns the exact approved revision; OPC validates the manifest |
| Approval revoked in SCC ledger | Resolver denies the resource; OPC receives no policy binding |
| New current revision supersedes approved revision | Resolver denies the old approval as non-current/unapproved |
| Approval expiry | Resolver returns no live approval; OPC cannot evaluate |
| Multiple manifests, one invalid | Valid manifest passes, invalid manifest fails, aggregate gate fails |

## Execution and acceptance

The integration suite must run in the repository's existing CI matrix alongside `opc_agents`, `scc_governance`, `cayu-app`, and `scc-container`.

Acceptance requires:
- all five integration tests pass;
- all existing CI jobs pass on the resulting branch HEAD;
- the PR remains unmerged until a separate review/approval decision;
- no production worker or dispatch path is enabled by these tests.

## Explicit limitations

These tests establish SCC approval resolution and OPC policy evaluation across the real shared SQLite persistence boundary. They do not demonstrate the complete SCC → CAYU → SCC execution lifecycle, production identity-provider wiring, a concurrent HTTP deployment, Snapshot authorization, dispatch, receipt correlation, or QCID acceptance. Those remain separate gates.
