# Maturity Levels

Use explicit levels so basic documentation and prototypes are not mistaken for production readiness.

| Level | Name | Minimum meaning |
|---|---|---|
| L0 | Documented | Purpose, ownership, boundaries and intended behavior written down |
| L1 | Basic | Minimal configuration, contracts and local smoke tests |
| L2 | Integrated | Components communicate through explicit interfaces and integration tests |
| L3 | Governed | SCC authorization, identity, budgets, audit, isolation and revocation enforced |
| L4 | Operational | Recovery, observability, reliability, backups, runbooks and incident handling proven |
| L5 | Productized | User validation, deployment, support, upgrades, licensing and commercial operations established |

## Current baseline
This strategy package establishes L0 documentation. It does not elevate any runtime or product to a higher maturity level.

## Promotion requirements
A component advances only with evidence for:
- Exact source/version/provenance.
- Configuration and dependency lock.
- Test report and environment.
- Risk-appropriate security review.
- Runtime contract conformance.
- Authorization path.
- Recovery and failure behavior.
- Operational ownership and runbook.

## Basic first, hardening next
The immediate objective is to document basic architecture, contracts, product concepts and roadmap. Hardening is a separate planned phase, not an implied property of this baseline.

Basic does not mean unrestricted. Governance and safe credential handling are required from the beginning.
