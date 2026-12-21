# Maturity Levels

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
Require exact source/version/provenance, configuration/dependency lock, test report and environment, risk-appropriate security review, runtime contract conformance, authorization-path evidence, recovery/failure tests, operational ownership and runbook.

## Basic first, hardening next
The immediate objective is documenting basic architecture, contracts, product concepts and roadmap. Hardening is a separate planned phase, not an implied property. Basic does not mean unrestricted; governance and safe credential handling remain mandatory.
