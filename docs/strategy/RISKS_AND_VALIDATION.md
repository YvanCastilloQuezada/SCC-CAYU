# Risks and Validation Gates

## Important risks
| Risk | Why it matters | Initial control |
|---|---|---|
| Competing orchestrators | Duplicate task state and unclear ownership | CAYU primary; delegate specialized runtimes |
| Multiple sources of truth | Conflicting business/task states | Explicit state ownership and reconciliation |
| False exactly-once assumption | Duplicate external operations | Idempotency keys, receipts, reconciliation |
| Authorization bypass | Runtime may exceed SCC scope | Bind every dispatch to exact authorization |
| Autonomous self-modification | Unapproved productive changes | Isolated experiments and explicit promotion |
| Tool overexposure | Larger attack surface | Minimal allowlists |
| Memory contamination | Auxiliary memory can override canonical context | Explicit memory classes/access policy |
| Untrusted code execution | Host files, credentials and network exposed | Sandbox and least privilege |
| Inaccurate cost evidence | Missing usage may be mistaken for zero | Represent unknown metering explicitly |
| Evaluation bias | Unequal tasks/configs distort comparison | Same battery, budgets, fixtures and assertions |
| Telemetry/egress | Private data may leave environment | Disable by default; verify network behavior |
| License uncertainty | Commercial redistribution may be restricted | Verify source license and notices |

## Qualification evidence
A valid result identifies exact package/version/source revision, environment and dependency lock, model/provider and served model ID, runtime configuration digest, task and fixture digest, authorization reference, timestamps/state, outputs, tool calls/results, tests, artifact digests, usage and recovery events. Unknown usage must remain unknown, not zero.

## Required tests

### Runtime correctness
- Process termination and restart.
- Lease expiry and competing worker.
- Duplicate task submission.
- Interrupted tool operation.
- Uncertain remote side-effect state.
- Cancellation acknowledgement.
- Result persistence and read-back.

### Governance
- Missing/expired authorization.
- Scope mismatch.
- Revocation during execution.
- Budget exhaustion.
- Unauthorized tool invocation.
- Cross-project isolation.

### Security
- Prompt injection through task/retrieved content.
- Tool description poisoning.
- Path traversal and unsafe file operations.
- Shell argument injection.
- Secret exposure.
- Network egress restrictions.
- Malicious skill/MCP configuration.

### Evaluation
- Identical task battery and model-specific configuration.
- Deterministic acceptance assertions.
- Independent qualitative review.
- Separate latency, throughput and token measurements.
- No external telemetry unless explicitly approved.

## Known qualification notes
- Kallam 0.21.0 imports in its isolated Python 3.12.15 environment. Inspected API exposes AgentRuntime, Task, Resume, SubAgent, RunInfo, RunSpend, UsageLedger, SQLite/Postgres stores and run/interrupt functions. This does not prove durability guarantees.
- Kallam installed metadata lacked a License field, while the PyPI page shown during discussion displayed Apache-2.0. Verify source LICENSE before redistribution.
- Forge 0.1.0b16 adapter listing reports OpenCode support for code edit/read, custom flags, git, shell and structured output. It did not report session resume, browser, Playwright or streaming support in the observed output.
- Animus Forge 1.8.0 exposes a broad platform surface. Module presence does not prove safe/compatible behavior.
- AgentBench Core 1.0.0 exposes Docker/local sandbox options and provider labels including Ollama, mock and OpenAI. Custom endpoint compatibility remains unverified.
- Coder Eval 0.12.20 is installed from upstream checkout. Executable found at `~/coder-eval-lab/upstream/.venv/bin/coder-eval`, not `~/coder-eval-lab/.venv/bin/coder-eval`.
- No task execution, local GPU inference, runtime recovery test or end-to-end qualification is claimed here.

## Acceptance rule
CLI help, module names, package installation and marketing claims are not qualification evidence. Require reproducible tests and recorded results before promotion.
