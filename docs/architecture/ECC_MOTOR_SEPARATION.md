# ECC separation between the two motors

## Architecture decision

ECC is an OpenCode capability library. It is not a second execution runtime
and is not a native CAYU plugin. Both motors share the OpenCode/ECC developer
harness; Motor 1 additionally uses CAYU as its durable operational engine.

- **Motor 1:** CAYU + OpenCode + ECC.
- **Motor 2:** OpenCode + ECC.

## Direct CAYU consumption

**Direct ECC components loaded by the CAYU runtime: none.**

This is deliberate. The inspected CAYU 0.28.0 application declares its own
AgentSpec, native Tool registrations, workflows, configuration and runtime
contracts. No verified CAYU 0.28.0 extension point was found that loads ECC's
OpenCode agents, command files, plugin hooks, custom tools or skill directory
as native CAYU runtime components.

Therefore, ECC is consumed by OpenCode while it works on the CAYU codebase;
it is not imported into CAYU's operational agent. Do not copy ECC assets into
CAYU merely to make the two codebases look symmetrical.

## Small ECC subset used while developing Motor 1

These are OpenCode-side engineering skills, not CAYU runtime skills:

| Skill | Purpose |
|---|---|
| coding-standards | General code quality and repository conventions |
| backend-patterns | Backend implementation/review when the actual stack matches |
| security-review | Security-sensitive changes |
| tdd-workflow | Test-first implementation |
| verification-loop | Repository-pinned build, lint and test verification |
| api-design | API contract design/review |
| eval-harness | Capability and regression evaluation design |

This is a task-activated starter subset, not an exclusive whitelist. OpenCode
can call other ECC skills when a task genuinely requires them. Motor 1 does
not need all ECC skills loaded into CAYU.

## What remains native to CAYU

Do not replace or duplicate:
- AgentSpec and CAYU agent lifecycle;
- tasks, sessions, workflows, workers, leases, retries, persistence and recovery;
- native tools and tool effect/authorization policies;
- model-provider interface and runtime configuration;
- knowledge/memory stores and evidence contracts;
- evaluation execution and operational telemetry.

ECC must not become an alternate CAYU task scheduler, durable state store,
memory store, approval authority or privileged executor.

## Motor 2

Motor 2 receives the complete ECC OpenCode-compatible payload and complete
shared skills catalog. It has no dependency on CAYU task stores, workers,
memory, workflows or recovery.

## Exception process

A direct ECC-to-CAYU adapter is considered only if:
1. a concrete operational requirement is not already covered natively;
2. a documented, stable CAYU extension point exists;
3. the exact ECC asset, dependencies and license are reviewed;
4. SCC authorizes the integration and retains governance/audit authority; and
5. tests prove there is no duplicate task, memory, approval, permission or
   recovery path.

Until then, direct ECC-to-CAYU runtime dependency remains zero.
