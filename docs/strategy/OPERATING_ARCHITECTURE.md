# Operating Architecture

## Logical flow

```text
Human owner / authorized requester
             |
             v
      SCC — Governance
 identity, policy, authorization, limits,
 approvals, revocation, audit, canonical memory
             |
             v
      CAYU — Operations
 intake, decomposition, planning, capability
 selection, coordination, lifecycle, evidence
             |
             v
    OpenCode / approved runtime
 technical execution and capability dispatch
             |
             v
 ECC | Superpowers | Ruflo | SkillSpector
 Claude-mem | Kallam | Forge | other capabilities
             |
             v
  result + artifacts + events + metrics
             |
             v
          CAYU -> SCC
```

## Responsibility boundaries

### SCC — governance authority
SCC owns principal/workload identity, policy evaluation, authorization, permission scopes, budgets, approvals, revocation, governance audit, and canonical organizational/project memory.

No runtime, agent, model, plugin or skill may create or expand its own authority.

### CAYU — primary operational orchestrator
CAYU receives governed work, decomposes and plans it, selects capabilities/runtimes, coordinates task lifecycle, handles policy-bounded retries/timeouts/escalations, collects outputs and evidence, and reconciles results for SCC.

Prefer native CAYU 0.28.0 functionality when it meets the requirement. Add adapters only for demonstrated gaps.

### OpenCode — technical execution environment
OpenCode receives bounded work from CAYU and invokes installed capabilities. It is not a governance authority and cannot grant permissions.

Use native OpenCode extension, skill, plugin, MCP or CLI mechanisms where suitable. Avoid duplicate integrations.

### Specialized runtimes and capabilities
Kallam, Forge and other candidates may provide specialized execution behavior. They remain subordinate to CAYU's task/lifecycle contract and SCC authorization decisions.

## Common runtime contract — target
Each runtime adapter should declare/exchange:
- Runtime ID/version and adapter version.
- Capability IDs and supported operations.
- CAYU task ID and parent operation ID.
- SCC authorization reference and exact scope.
- Input schema and immutable input digest.
- Execution ID and idempotency key.
- State and lifecycle events/timestamps.
- Output schema, result and artifact references.
- Evidence/log references.
- Model/provider identifiers when applicable.
- Token/resource usage and cost evidence when available.
- Error classification, retryability and recovery information.
- Cancellation/interrupt status and confirmation.
- Runtime configuration digest.

The contract must distinguish a client connection closing from confirmed termination of a remote execution.

## State ownership
- SCC: governance decisions, authorization history, policy and canonical organizational/project memory.
- CAYU: operational task coordination and lifecycle according to native durable mechanisms.
- Specialized runtime: internal state required to resume its own execution.
- OpenCode: execution-session and capability-dispatch context.
- Evaluation tools: benchmark runs, scores and traces used as evidence.

Runtime state must not silently become canonical business state. Synchronization and reconciliation must be explicit.

## Execution modes
Single runtime; sequential stages; parallel independent work; coordinated multi-agent work when justified; human-paused execution; recovery and reconciliation after uncertain outcomes.

## Failure and recovery principles
- Fail closed when authorization is missing, expired or mismatched.
- Do not blindly resubmit when an external side effect may have occurred.
- Use idempotency keys and execution receipts where supported.
- Treat uncertain submission as a reconciliation case.
- Preserve original evidence and append corrective events.
- Escalate work exceeding authority, budget or confidence thresholds.
