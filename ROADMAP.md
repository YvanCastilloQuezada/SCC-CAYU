# Roadmap

## F0 — Clean foundation (this commit)
- [x] New repository, independent from SCC.
- [x] Pin Cayu 0.28.0 and use the official generator.
- [x] Deployment/bootstrap/validation scaffolding.
- [x] Document ownership, security, and acceptance boundaries.
- [ ] Run bootstrap on the target host and retain output.
- [ ] Verify generated files and lockfile.

## F1 — Cayu native operation
- [ ] Choose and configure the primary model provider (local or remote).
- [ ] Run Cayu provider diagnostics.
- [ ] Execute a real agent inference request.
- [ ] Prove task/session persistence across process restart.
- [ ] Prove approval-required side effects remain paused until approved.
- [ ] Verify recovery after interruption.
- [ ] Verify resource-access policy for every actor and project boundary.
- [ ] Run generated behavioral evaluations.

## F2 — Container deployment
- [ ] Build and validate image.
- [ ] Verify persistent volume and backup/restore.
- [ ] Verify loopback-only exposure and operator authentication.
- [ ] Verify sandbox network isolation and workspace scoping.
- [ ] Run restart and failure-injection tests.

## F3 — SCC governance integration
- [ ] Define versioned API contract between SCC and Cayu.
- [ ] Map SCC project identity to authenticated Cayu resource authorization.
- [ ] Implement submit/status/cancel/result/artifact references through public APIs.
- [ ] Persist SCC decisions and financial budgets in SCC-owned storage.
- [ ] Test CAYU-offline and SCC-offline behavior.
- [ ] Add governance acceptance and audit trail.

## F4 — Project direction and transversal Copilot
- [ ] Inventory SCC project records, project memory and governance decisions on the canonical branches.
- [ ] Review integration-branch AgentDirector, AgentTeamDesigner, AgentNeedAssessment and DeliveryLifecycle; decide what is reusable and what must be revised before integration.
- [ ] Define the canonical project baseline contract: charter, requirements, architecture, work breakdown, dependencies, milestones, schedule, risks, decisions and evidence references.
- [ ] Assign project-record ownership and persistence to existing SCC project/governance storage; do not duplicate CAYU task/session/memory state.
- [ ] Map work packages to native CAYU tasks, workflows, sessions, workers and artifacts through supported public interfaces.
- [ ] Specify Project Director lifecycle coordination, replanning, evidence gates and SCC change-authorization boundaries.
- [ ] Connect the transversal SCC-CAYU Copilot to the same canonical project records and coordination interfaces.
- [ ] Prove restart continuity, project isolation, requirement-to-evidence traceability, dependency handling, recovery, re-planning and authorization with reproducible tests.
- [ ] Mark the Project Director implemented only after end-to-end evidence passes.

## F5 — Production hardening
- [ ] Backup/restore drills.
- [ ] Upgrade/rollback runbook.
- [ ] Observability and alerts.
- [ ] Access review and incident response.
- [ ] Capacity and cost limits validated with real workload data.

## Completion rule

A checkbox is not complete because code exists. It requires command output, test result, or a reproducible operational record.

The Project Director is not complete merely because agent selection, task execution, memory retrieval, or milestone data structures exist independently. The end-to-end lifecycle and evidence gates must be demonstrated.
