# Capability Ecosystem

## Design principle
A capability is a bounded function made available to OpenCode or another approved execution environment. A capability is not automatically an agent, runtime, authority or independent service.

Prefer native CAYU/OpenCode functionality before introducing new components.

## Existing and candidate capabilities
| Component | Intended function | Boundary |
|---|---|---|
| ECC (Everything Claude Code) | Agent, skill, rule, hook and engineering resource library | Capability library, not governance or primary orchestrator |
| Superpowers | Engineering methodology: discovery, planning, TDD, review, closure | Methodology; avoid duplicate ECC skills |
| Ruflo | Optional multi-agent coordination/swarm | Allowlisted specialist; do not connect all 400 CLI-listed tools by default |
| SkillSpector | Static-first scanning for skills and agent extensions | Security preflight, not general executor |
| Claude-mem | Auxiliary cross-session context retrieval | Not canonical memory; no unauthorized sensitive-context injection |
| Harness² | Experimental harness optimization | Isolated research; cannot directly change productive agents/configuration |
| Coder Eval | Task-based coding-agent evaluation and criteria | Evidence/scoring, not orchestrator |
| AgentBench Core | Coding-agent benchmarks, traces and comparisons | Complementary evaluator; overlap with Coder Eval must be measured |
| AgentSeal | Candidate scanning of skills/MCP/agent configurations | Isolated security tool; license/scope review required |
| SecureAI-Scan | Static analysis of AI/agent/MCP code and data-flow risks | Inspect installation/deployment details before adoption |
| OpenTelemetry | Standard trace instrumentation | Telemetry standard, not governance authority |
| Langfuse | Candidate observability backend | Consider after trace and retention requirements are defined |
| TraceBrain | Research reference for trace retrieval/analysis | Do not create a second canonical memory/trace authority |
| AgentCompass | Broad agent benchmark platform | Defer until external benchmark breadth is needed |

## Capability declaration — target
Each capability should declare:
- Stable ID/version, publisher/source and provenance.
- License and redistribution constraints.
- Description and supported operations.
- Interface/protocol: OpenCode plugin, skill, CLI, API, MCP or service.
- Input/output schemas.
- Runtime/model compatibility.
- Required permissions and data scopes.
- Network/filesystem access.
- Resource/time limits and cost semantics.
- Health and availability.
- Risk classification and threat model.
- Test/validation evidence.
- Memory read/write policy.
- Human-approval requirements.
- Version pinning and update policy.

This registry must not duplicate SCC Model Registry. It catalogs capabilities and contracts; SCC remains governance authority.

## Memory boundaries
- SCC owns canonical approved organizational/project memory.
- CAYU owns operational task context according to its implementation.
- Kallam/Animus/Ruflo may hold runtime-specific state only when authorized.
- Claude-mem may retrieve auxiliary history but cannot override canonical memory or inject restricted data without authorization.

## Security rules
- Installation does not grant permission.
- Do not expose an entire MCP tool surface when a small allowlist is sufficient.
- Scan third-party skills and agent definitions before activation.
- Treat model output, tool descriptions, retrieved content and task artifacts as untrusted.
- Keep cloud sync, remote telemetry, external messaging and external model providers disabled unless separately authorized.
- Pin versions and record provenance.
