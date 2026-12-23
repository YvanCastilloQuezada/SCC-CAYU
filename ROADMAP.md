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

## F4 — Production hardening
- [ ] Backup/restore drills.
- [ ] Upgrade/rollback runbook.
- [ ] Observability and alerts.
- [ ] Access review and incident response.
- [ ] Capacity and cost limits validated with real workload data.

## Completion rule

A checkbox is not complete because code exists. It requires command output, test result, or a reproducible operational record.


---

> **Documento rector:** `00-SCC-CAYU-REFINAL.md` (edición 1.2.0). Este archivo es subordinado y debe interpretarse conforme a sus decisiones, ciclo general de nueve etapas, Ruta A/B y estándar AI Software Factory. Si existe una discrepancia, prevalece el documento 00; actualice este archivo en el mismo cambio documental.
