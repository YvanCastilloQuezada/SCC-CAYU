# Runtime Strategy

## Decision
CAYU remains the primary operational orchestrator and default execution path. Multiple specialized runtimes are allowed only when they provide a demonstrated advantage and can be governed through explicit adapters and a common contract.

The objective is one operational control plane with fit-for-purpose execution engines, not competing agent platforms.

## Runtime selection policy
CAYU selects based on required capability/interface, authorization and data scope, availability/health, reliability/recovery, idempotency and side-effect behavior, output/evidence quality, model/provider compatibility, latency/throughput, token/compute/monetary cost, security/isolation and historical evaluation results.

Do not use brittle keyword-only routing or activate every runtime for every task.

## Candidate matrix
| Candidate | Intended role | Current observed evidence | Open questions |
|---|---|---|---|
| CAYU 0.28.0 | Primary orchestrator/default execution | Integration work exists across repository branches and PRs | Verify canonical branch and end-to-end operational state |
| Kallam AgentRuntime 0.21.0 | Durable execution candidate | Isolated Python 3.12 install; API exposes AgentRuntime, Task, Resume, SubAgent, run_task, interrupt and stores | Restart recovery, exactly-once claim, lease behavior, transaction boundaries, local inference, license metadata |
| Forge Orchestrator 0.1.0b16 | Engineering workflow candidate | Isolated install; CLI has Architect, Planner, Execute, Critic, Review, Test, Recover; OpenCode adapter listed | Adapter protocol, result receipts, permissions, process cleanup, workspace boundaries, session-resume limitations |
| Animus Forge 1.8.0 | Selective capability source | Isolated install; broad agent, workflow, persistence, MCP, evaluation and self-improvement modules | Overlap with CAYU/Ruflo/Harness²; provider compatibility; security and state ownership |
| OpenCode 2.1.0 | Technical execution environment | Installed locally with two OpenAI-compatible local model endpoints | Verify controlled delegation, tool permissions, cancellation and evidence |
| Ruflo 3.88.0 | Optional coordination capability | Isolated CLI; 400 tools exposed by CLI listing | Strict allowlist; do not connect entire surface by default |

## Proposed routing
| Work type | Default | Specialized route when justified |
|---|---|---|
| Simple requests and operations | Native CAYU | None |
| Long-running resumable tasks | CAYU | Kallam after recovery proof |
| Software development workflows | CAYU -> OpenCode | Forge after governance/evidence proof |
| Skill/extension security | OpenCode capability path | SkillSpector/security scanners |
| Multi-agent coordination | Native CAYU | Ruflo only for demonstrated gaps |
| Model/agent evaluation | Evaluation harness | AgentBench Core + Coder Eval |
| Harness optimization | CAYU-governed experiment | Harness² isolated |

## Conditions to enable a runtime
License/provenance review; static interface inspection; local smoke test; local model compatibility; permission/workspace isolation; interruption and recovery; duplicate submission/idempotency; evidence/artifact read-back; cost/resource metering; SCC authorization and CAYU adapter conformance.

Until then, mark as installed, inspected or experimental — never production-ready.

## Kallam investigation
Verify durable thread/run state across restart, leases, concurrency, durable tool-call deduplication, and reconciliation of interrupted side effects. Package claims are not proof of exactly-once execution.

Installed distribution metadata showed no License field, while the PyPI page shown during discussion displayed Apache-2.0. Verify upstream source LICENSE and distribution metadata before redistribution.

## Forge investigation
The installed adapter listing reports OpenCode support for code edit/read, custom flags, git, shell and structured output. It did not report session resume, browser, Playwright or streaming support for this adapter in the observed output. Inspect implementation and test exact protocol before enabling delegation.

## Animus investigation
Do not adopt the entire framework by default. Examine components only where they provide measurable advantage without creating a second orchestration, memory, scheduling, MCP, governance or self-improvement system.
