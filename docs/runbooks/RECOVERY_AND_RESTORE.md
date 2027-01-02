# Recovery and Restore Runbook

**Status:** procedure baseline; not yet a completed restore drill.  
**Authority:** SCC. **Operational engine:** CAYU 0.28.0.

## Safety conditions

- Declare an incident owner and maintenance window.
- Stop new governed dispatches through the approved SCC control path.
- Do not delete, overwrite or repair the only copy of a database.
- Do not restart or replace a worker in a way that bypasses CAYU's native task identity, lease or fencing contract. P4 remains blocked until that contract is satisfied.
- Never include tokens, credentials, prompts or private project payloads in incident notes.

## Governance API unavailable

1. Confirm service health, process status, storage availability and recent deployment/change history.
2. Preserve sanitized logs and correlation IDs for the failing request.
3. Do not bypass SCC authorization or replay dispatches with a newly generated authorization.
4. Confirm CAYU's behavior is fail-closed for governed effects.
5. Restore SCC service from the approved deployment procedure and verify authenticated health/readiness.
6. Reconcile pending dispatches and receipts by their existing operation IDs and digests; do not create duplicate logical operations.
7. Record incident timeline, affected IDs, recovery evidence and unresolved risks.

## Worker unavailable or lease expires

1. Inspect the native CAYU task state, task ID, lease/claim generation and operation digest.
2. Preserve the existing task and journal evidence.
3. Do not mutate `restartable`, create a replacement task, or start a second worker as a workaround.
4. If native CAYU restartability/fencing is unavailable, leave the operation blocked and escalate to the P4 dependency owner.
5. Reconcile only through supported native CAYU and SCC APIs.

## SQLite backup and restore

1. Identify the authoritative database path from the active service configuration; do not infer it from a development default.
2. Quiesce the owning service using its approved operational procedure before filesystem-level copying. If online backup is required, use SQLite's supported backup API/CLI against the live database.
3. Store the backup in an access-controlled location with encryption and a recorded checksum. Preserve the original database unchanged.
4. Restore to a separate candidate path, never over the only source copy.
5. Run `PRAGMA integrity_check;` on the candidate database and require the result `ok`.
6. Start the service against the candidate in an isolated environment; verify schema/version, critical read paths, identity bindings and receipt/artifact digests.
7. Obtain the required SCC/operator approval before switching the service to the restored database.
8. Preserve the pre-restore copy until post-restore validation is complete and the retention policy permits disposal.

## Recovery evidence to record

- Incident and change IDs, service and exact build SHA.
- Database path identifier (do not publish secrets or private paths), backup timestamp, backup digest and restore candidate digest.
- Integrity-check output, schema/version check and readback checks.
- Start/end timestamps, observed data-loss window and service restoration timestamp.
- Measured RTO/RPO only when timestamps and data boundaries support the calculation.
- Any replay, fencing or reconciliation outcomes, linked by operation/receipt IDs.

## Drill status

No RTO, RPO or successful disaster-recovery drill is claimed by this runbook. A controlled isolated restore exercise must be performed and recorded before marking recovery demonstrated.
