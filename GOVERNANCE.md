# Governance principles

## Authority and ownership

1. **SCC governs; CAYU 0.28.0 executes.** SCC owns business/project authority, policy, identity, authorization, decisions, audit and acceptance. CAYU is the sole operational engine.
2. **The Cockpit is an interface.** SCC-CAYU Cockpit does not create a second authority or runtime.
3. **Capabilities are subordinate.** OpenCode, IK_llama.cpp, agents, frameworks and external tools operate only within bounded CAYU execution and SCC authorization.
4. **No duplicate engines.** Do not create parallel task engines, schedulers, worker pools, model routers, memory stores, registries, dispatchers or lifecycle implementations.

## Authorization and security

5. **Deny by default.** Unknown identity, project, scope, tool, budget or approval state must not authorize execution.
6. **Exact authorization.** One authorization applies to one exact approved Snapshot/digest and is consumed by its governed dispatch.
7. **Authenticated workload identity.** The executor identity must be authenticated, scoped and recorded; caller-provided identity labels are not proof.
8. **Idempotent side effects.** Retries and recovery reconcile the same operation and must not silently create a second authorization or duplicate execution.
9. **Human authority.** Product, financial, legal, production and externally visible decisions remain gated unless explicitly delegated under bounded policy.
10. **Least privilege.** Workers and tools receive only the workspace, permissions and credentials required.

## Evidence and acceptance

11. **Evidence over status labels.** Code presence or a document is not proof of runtime integration.
12. **Scope every claim.** Unit, HTTP, multiprocess, E2E and production evidence are distinct.
13. **Correlated receipts.** Snapshot, digest, authorization, intent, CAYU task/execution, receipt and authenticated executor must be traceable.
14. **Independent quality.** QCID provides quality assurance and continuous improvement; execution and acceptance of a change must not collapse into self-certification.
15. **Append-only governance evidence.** Governance decisions and acceptance records remain durable and distinct from transient runtime logs.

## Operational independence

16. CAYU retains its operational lifecycle and runtime persistence; SCC retains governance decisions and records.
17. Runtime token/compute budgets and business/financial budgets are separate domains.
18. No production activation or external side effect follows merely from documentation consolidation.
19. CAYU 0.27.0 remains quarantined and must not return to the active line.
