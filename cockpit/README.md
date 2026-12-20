# SCC-CAYU Cockpit — foundation

Standalone interface foundation for eight modules: Dashboard, Projects, SCC Governance, CAYU Operations, OpenCode, GPU & Models, Artifact Vault, and Audit & Security.

## Current scope

Navigation and initial module views are implemented. This is not an activated control plane. Backend data, authentication, authorization, live events, and operational actions are intentionally not connected. The UI labels these integration points as pending and does not fabricate live status or metrics.

## Run locally for visual review

From this directory run:

    python3 -m http.server 3003

Open http://127.0.0.1:3003. This does not activate SCC, CAYU, OpenCode, ECC, GPU runtimes, or operational endpoints.

## Integration boundaries

- SCC remains the governance authority: identity, policy, authorization, limits, revocation, audit, reconciliation.
- CAYU 0.28.0 remains the execution engine: agents, TaskStore, workers, workflows, sessions, cancellation and recovery.
- OpenCode remains the coding worker; ECC capabilities are consumed from its existing installation and are not reimplemented in the Cockpit.
- GPU/model telemetry must come from verified runtime and host telemetry, not hard-coded values.
- Artifact metadata and integrity must come from authoritative artifact/evidence stores.

## Next phase — activation

1. Confirm deployed endpoints and authentication contracts.
2. Implement typed, read-only adapters and verify source timestamps.
3. Add project and governance actions only after authorization contracts are tested.
4. Connect CAYU observability through supported interfaces, not direct database writes.
5. Connect OpenCode sessions and ECC metadata without duplicating ECC skills.
6. Connect GPU/inference telemetry with GPU identity verified from process/runtime evidence.
7. Connect artifact and audit stores, including cryptographic verification.
8. Add live updates, failure states, timeout handling, and provenance.
9. Perform integration and security acceptance tests before activation.
