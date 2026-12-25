# Roadmap — SCC-CAYU

This roadmap is a qualification and consolidation plan, not a declaration that previously implemented capabilities are missing. The consolidated owner matrix remains implemented; work below verifies evidence or closes concrete integration gaps only.

## P0 — Canonical repository and documentation

- [x] Establish SCC as governance authority and CAYU 0.28.0 as sole operational engine.
- [x] Establish SCC-CAYU Cockpit as interface, not another runtime.
- [x] Record the six transversal capabilities and nine lifecycle stages as integrated according to the owner's consolidated matrix.
- [x] Complete three-pass GitHub audit of Route A/B, OPC committee, Project Director, QCID, administrative profiles, workload identity and available CI evidence; see docs/INTEGRATION-AUDIT-ROUTES-A-B-20261225.md.
- [ ] Reconcile open PRs and branch histories selectively; absorb unique changes once and retain historical evidence until verified.
- [ ] Port lifecycle preparation from PR #23 onto the canonical base after dependency reconciliation; its current base is divergent from main.
- [ ] Establish a single document index and mark superseded documentation without deleting unique evidence prematurely.
- [x] Establish the common Software Design Standard for Routes A, B and C, with one 11-artifact Design Package and explicit review/approval gate; see section 22 of 00-SCC-CAYU-REFINAL.md.
- [x] Define the pre-investment study and feasibility decision before technical execution specification and CAYU dispatch; see section 22 of 00-SCC-CAYU-REFINAL.md.
- [x] Define Route C as a hybrid classification of new and existing scope, reusing the common standard rather than creating a parallel lifecycle.
- [ ] Verify the actual runtime production of all 11 Design Package artifacts, their versioning and traceability to approved Snapshot/authorization; document evidence per artifact.
- [ ] Verify whether existing design/quality/governance capabilities enforce the design gate in the live lifecycle; documentation alone does not prove enforcement.

## P1 — Evidence qualification of integrated capabilities

- [x] Memory Manager, Copilot, Project Director, Agent Selector and Prompt Director integrated in lifecycle.
- [x] QCID integrated as transversal quality and continuous-improvement function.
- [x] Nine lifecycle stages integrated.
- [ ] Verify concrete end-to-end seams only where a decision or change depends on them; do not redesign or reimplement these capabilities.
- [x] Consolidated implementation matrix, including workload identity, governed dispatch, native worker, receipt correlation, UCE and scientific calculator pilot, treated as implemented per owner direction.

## P2 — Runtime and capability qualification

- [x] CAYU 0.28.0 is the sole operational engine.
- [x] IK_llama.cpp explicit provider integration and capability-selection primitive are present on their feature branch.
- [x] HTTP contract test against an isolated OpenAI-compatible server is present on the stacked test branch.
- [ ] Qualify actual local inference separately from the HTTP mock contract.
- [ ] Verify capability adapters and health/discovery behavior only where an operational consumer requires them.
- [ ] Preserve native CAYU task/session/worker lifecycle; do not add a parallel dispatcher or runtime.

## P3 — Cross-process acceptance evidence

- [ ] Reconcile and retain exact evidence for SCC workload identity, one-time token use and replay rejection.
- [ ] Qualify the full SCC authorization → CAYU native dispatch → worker → durable receipt/readback/recovery chain with exact correlation; PR #32 currently proves only a bounded cross-process/HTTP and native-task-creation slice.
- [ ] Demonstrate recovery without second authorization or duplicate task under ambiguous outcomes.
- [ ] Keep Human Review tenant-isolation claims within the limits of the tests actually performed.

## P4 — Operational hardening

- [ ] Connect Project Director monitoring to durable CAYU task/workflow state using existing SCC evidence persistence; preserve immutable published plan revisions.
- [ ] Bind OPC administrative profiles to authenticated SCC principals, scoped capabilities, policy limits and audited operations; profile names alone grant no authority.
- [ ] Reconcile deployment, backup/restore, observability, security and incident runbooks with the actual deployed topology.
- [ ] Validate production readiness only against explicit operational acceptance criteria.
- [ ] Maintain Gitea-compatible local validation; do not add GitHub Actions as a default dependency.

## Completion rule

A checkbox is completed only with evidence appropriate to its scope. Do not reopen owner-confirmed implementation as missing work; verify a concrete seam when necessary. Do not claim production readiness from source presence or isolated tests.

## Change record — 2026-12-25 — World-class software design standard

- Added the common 11-artifact Design Package and nine critical control domains.
- Added pre-investment discovery, prefeasibility, feasibility and investment decision before technical specification and governed CAYU execution.
- Added hybrid Route C classification without a third engine or duplicate lifecycle.
- Marked the standard's normative definition as documented, while leaving runtime artifact generation, traceability and enforcement as evidence-qualification work.
- Detailed normative contract: section 22 of [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md).
