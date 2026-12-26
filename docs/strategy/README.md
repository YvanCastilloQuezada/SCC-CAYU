# SCC-CAYU — Strategic Foundation

**Status:** Initial baseline / working document  
**Date:** 2026-12-21  
**Maturity:** Basic documentation; technical validation and hardening pending.

## Purpose
Consolidate the strategic direction for SCC-CAYU: vision, operating model, runtime strategy, capability ecosystem, product concepts, maturity levels and roadmap.

This is a planning baseline. It does **not** claim that every described capability is implemented, integrated, secure or production-ready.

## Document map
- [Vision and intended uses](VISION_AND_USE_CASES.md)
- [Operating architecture](OPERATING_ARCHITECTURE.md)
- [Runtime strategy](RUNTIME_STRATEGY.md)
- [Capability ecosystem](CAPABILITY_ECOSYSTEM.md)
- [Product portfolio](PRODUCT_PORTFOLIO.md)
- [Maturity levels](MATURITY_LEVELS.md)
- [Roadmap](ROADMAP.md)
- [Architecture decisions](DECISIONS.md)
- [Risks and validation](RISKS_AND_VALIDATION.md)

## Software engineering operating standard\n\nThe detailed, owner-approved software-company operating model is maintained in [AI Software Factory Operating Standard](https://github.com/YvanCastilloQuezada/SCC-CAYU/blob/docs/project-direction-and-memory-architecture-20261221/docs/AI-SOFTWARE-FACTORY-OPERATING-STANDARD.md) on SCC-CAYU PR #18. It defines the software-production departments, six transversal capabilities (including the independent Quality & Continuous Improvement Director), lifecycle quality gates, metrics, scientific-calculator acceptance and D0–D7 implementation sequence. This strategy document remains the strategic layer; the operating standard is the normative software-production procedure. Both are design documents, not implementation evidence.\n\n## Strategic direction
1. SCC remains the sole governance and authorization authority.
2. CAYU remains the primary operational orchestrator and default execution engine.
3. OpenCode is the technical execution environment that invokes approved capabilities.
4. Specialized runtimes may be delegated to by CAYU through explicit adapters and a common execution contract.
5. AgentBench Core and Coder Eval are evaluation candidates, not operational authorities.
6. First validate SCC-CAYU in the owner's OPC and an AI Software Factory; consider standalone commercialization later.

## Current evidence versus target
| Area | Current evidence | Target |
|---|---|---|
| Governance | SCC governance work exists across repository branches/PRs | One authoritative, verified policy and authorization path |
| Operations | CAYU 0.28.0 integration work exists across repository branches/PRs | CAYU selects and coordinates execution capabilities |
| Coding execution | OpenCode installed locally and registered as execution environment | Governed dispatch with evidence |
| Durable runtime | Kallam 0.21.0 installed in isolated Python 3.12 environment; public API inspected | Prove restart recovery, idempotency and state ownership |
| Engineering workflow | Forge 0.1.0b16 installed; OpenCode adapter listed | Prove safe delegated workflows and verifiable results |
| Agent framework | Animus Forge 1.8.0 installed in isolation | Evaluate components; do not adopt full platform by default |
| Evaluation | Coder Eval 0.12.20 and AgentBench Core 1.0.0 installed separately | One shared, reproducible task battery |
| Products | Concepts documented here | Validate one internal use case before productization |

## Documentation rules
- Distinguish documented, installed, inspected, tested, integrated and production-ready.
- Never treat package installation or CLI help as proof of operational correctness.
- Do not commit secrets, credentials, private keys or real customer data.
- Preserve existing implementation branches, worktrees, backups and PRs.
- This documentation baseline introduces no GitHub Actions workflows.
- Security hardening, threat modeling, compatibility testing and operational controls remain follow-up work.
