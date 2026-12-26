# SCC-CAYU Cockpit — functional structure

## Purpose

Provide one operator interface for the SCC governance authority and CAYU 0.28.0 execution engine, with visibility into OpenCode and local GPU/model infrastructure.

## Modules

| Module | Responsibility | Authoritative source |
|---|---|---|
| Dashboard | System status, operations, alerts, activity | Aggregated, timestamped service adapters |
| Projects | Create, plan, authorize, supervise projects | SCC project/governance records |
| SCC Governance | Identity, policies, authorizations, limits, revocations | SCC governance store and API |
| CAYU Operations | Agents, tasks, workers, workflows, executions | CAYU 0.28.0 APIs and native stores through supported interfaces |
| OpenCode | Coding jobs, sessions, results, ECC usage | OpenCode worker/session interface |
| GPU & Models | RTX 3060, RTX A400, models, runtimes, utilization | Host telemetry and inference runtime endpoints |
| Artifact Vault | Artifacts, versions, hashes, traceability | Authoritative artifact/evidence store |
| Audit & Security | Audit, integrity, vulnerabilities, quarantine | SCC audit and security evidence |

## Responsibility boundaries

- SCC decides whether an operation is authorized and within governance constraints.
- CAYU executes authorized work and owns task/session/worker lifecycle.
- OpenCode performs coding work and uses ECC capabilities installed in its environment.
- The Cockpit is a presentation and controlled command surface; it must not become a second workflow engine or authority store.

## UI implementation status

The standalone static UI in cockpit/ implements navigation and initial module views. It does not claim to be connected to any backend. All integration status is explicitly marked pending.

## Activation gates

1. Confirm deployed endpoints and authentication mechanisms; do not infer ports from old screenshots.
2. Implement typed, read-only adapters and verify source timestamps.
3. Connect project creation and governance actions only after authorization contracts are tested.
4. Connect CAYU task and workflow status using supported interfaces, not direct database writes.
5. Connect OpenCode sessions and ECC metadata without duplicating ECC skills.
6. Connect host GPU and inference telemetry with GPU identity verified from process/runtime evidence.
7. Connect artifact and audit stores, including cryptographic verification rather than hash display alone.
8. Add live updates, failure states, timeout handling, and operator-visible provenance.
9. Perform integration and security acceptance tests before deployment or activation.

## Non-goals

- No changes to generated CAYU web UI.
- No replacement task engine, worker framework, model router, or ECC skill catalog.
- No live service claims or fabricated operational metrics.
- No enabling, restarting, or changing running services in this phase.
