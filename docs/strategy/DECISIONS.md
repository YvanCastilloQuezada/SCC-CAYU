# Architecture Decisions

Initial decision log from the strategic discussion. Implementation conformance remains to be verified.

## DEC-001 — SCC is the sole governance authority
SCC owns identity, policies, authorization, limits, approvals, revocation and governance audit. Runtimes and agents cannot become competing authorities.

## DEC-002 — CAYU is the primary operational orchestrator
CAYU is the default operational engine. Prefer native capabilities before implementing extensions.

## DEC-003 — Specialized runtimes are permitted under CAYU
CAYU may delegate to specialized runtimes through explicit governed adapters when measurable advantages exist.

## DEC-004 — OpenCode is the technical execution environment
SCC requests work through CAYU; CAYU delegates technical work to OpenCode; OpenCode invokes approved capabilities such as ECC, Superpowers, Ruflo and other tools.

## DEC-005 — Kallam is a durable-runtime candidate
Investigate Kallam as a specialized execution component, not a replacement for CAYU or SCC. Qualification of recovery, idempotency, leases, local inference and licensing is pending.

## DEC-006 — Forge is an engineering-workflow candidate
Investigate Forge's OpenCode adapter and stage/recovery model. Qualification of subprocess boundaries, permissions, receipts, workspace isolation and recovery is pending.

## DEC-007 — AgentBench Core and Coder Eval form one evaluation program
Build one canonical task battery and use both tools only where each adds distinct evidence. Qualification of task mapping, Docker isolation, providers, scoring and telemetry is pending.

## DEC-008 — Animus Forge is evaluated selectively
Do not adopt the entire platform; assess individual components against demonstrated gaps.

## DEC-009 — Internal OPC first, broader productization later
Validate SCC-CAYU in the owner's OPC and AI Software Factory before marketing a generic platform.

## DEC-010 — Basic foundation precedes hardening
Document and establish basic concepts and interfaces first; track hardening as a later phase. Basic does not mean unrestricted.
