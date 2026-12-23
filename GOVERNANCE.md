# Governance principles

1. **CAYU executes; SCC governs.** Do not duplicate native runtime capabilities in SCC.
2. **Evidence over status labels.** No feature is green without an executable acceptance test and retained evidence.
3. **Deny by default.** Unknown identity, project, tool, budget, or approval state must not authorize execution.
4. **Separation of budgets.** Runtime token/compute budgets are not project financial budgets.
5. **Human authority.** Product, financial, legal, production, and externally visible decisions remain gated until explicitly delegated under a bounded policy.
6. **No hidden host access.** Workers and tools receive only the minimum workspace and credentials required.
7. **Idempotent side effects.** External writes require stable idempotency keys and provider-side deduplication where supported.
8. **Append-only evidence.** Governance decisions and acceptance evidence are retained separately from transient execution logs.
9. **Independent operation.** CAYU must not depend on SCC for its own lifecycle; SCC must not depend on CAYU for persistence of governance decisions.
10. **No speculative integration.** SCC integration begins only after Cayu API, auth, resource access, recovery, and persistence behavior have been exercised.


---

> **Documento rector:** `00-SCC-CAYU-REFINAL.md` (edición 1.2.0). Este archivo es subordinado y debe interpretarse conforme a sus decisiones, ciclo general de nueve etapas, Ruta A/B y estándar AI Software Factory. Si existe una discrepancia, prevalece el documento 00; actualice este archivo en el mismo cambio documental.
