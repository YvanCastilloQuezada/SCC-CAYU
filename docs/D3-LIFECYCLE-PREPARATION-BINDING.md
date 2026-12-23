# D3 — SCC lifecycle context to OPC preparation binding

Date: 2026-12-23

## Branch dependency finding

PR #20 and PR #22 are divergent, not a linear stack:
- PR #20 head: `3f5bf1f962a90992609caa1a59d579217f884cd6`, based on `integration/scc-cayu-workload-identity-20261220`.
- PR #22 head: `3116efe10ff57af1f14950d8a637ddfa437d1a25`, based on `architecture/scc-governance-consolidation-20261219`.
- Git compare: `diverged`; 66 commits unique to PR #20 and 111 unique to PR #22.

A wholesale merge/cherry-pick would import unrelated worker, transport, governance and application changes. D3 is therefore developed on a branch based on PR #22, porting only the OPC governed-preparation seam required for this integration.

## Implemented D3-A boundary

1. Ported the existing `GovernedAgentPreparation` module from PR #20. It composes the existing `AgentNeedAnalyzer` and `AgentDirector`; no parallel selector or prompt director was introduced.
2. Extended OPC `ProjectContext` with optional validated lifecycle evidence and the authoritative SCC context digest.
3. Prompt compilation includes the complete SCC context payload as explicitly untrusted source data, including project memory provenance and principal-scoped Copilot history. The authoritative D2 digest is included in the prompt manifest layers; the OPC assignment context digest covers the lifecycle-enriched context.
4. Added `lifecycle_preparation.py` to:
   - recompute and verify the canonical D2 context digest;
   - validate project, objective, PUBLISHED plan revision, task membership, principal, request and stage references;
   - reject mismatched OPC project/request identity;
   - pass one lifecycle-enriched `ProjectContext` to both AgentDirector selection and prompt compilation;
   - verify assignment context digests and prompt-manifest linkage to the SCC context digest;
   - return an immutable, digest-protected preparation evidence envelope with plan/task/revision, agent selection, manifest digests, model/policy/tool references and prompt-test outcomes.
5. The result remains `PREPARED_PENDING_SCC_APPROVAL`. This adapter does not authorize, consume permits, enqueue, start workers, advance lifecycle state or dispatch CAYU work.
6. Added focused tests for selector/prompt digest continuity, context tampering, cross-project rejection and the no-authorization/no-dispatch boundary.
7. Updated CI branch filters to include `feat/**`, so stacked feature PRs targeting a feature branch are actually tested.

## Deliberate limitation

The evidence envelope is currently immutable and digest-protected in memory. It is not yet persisted in the canonical SCC lifecycle dossier/evidence store. No parallel database is introduced. The next phase must inspect the existing canonical dossier write/read-back contract and add only a narrow persistence adapter. Until that passes read-back and tamper tests, D3 is not complete end-to-end.

## Commit ledger

- `ffeaddbfd9a769a115a5b688f8ca372fbbca01f7` — port existing governed preparation seam.
- `96524f18378e9a1579a5c94df7e400a5bc70b931` — include lifecycle context evidence/digest in prompt compilation.
- `9fc03bc31b1a1a459b04655dd5fa7874b241e360` — immutable evidence collections.
- `550b03aeecd39e3508e602cdbaf355cd048f5083` — export lifecycle preparation adapter.
- `ea276d2396963c1e46009a4a938e3ce6592bb088` — digest-bound lifecycle preparation adapter.
- `54f01e6a3daffe64206713bfb016c525c8645a72` — focused lifecycle preparation tests.
- `99549c93c68fc5710df6d23b7fc63e0bba43196e` — CI support for stacked feature branches.

CI run, final head SHA, and test count must be appended after GitHub reports the completed workflow. No PR merge or productive execution enablement is authorized by this change.
