# ECC Autonomous Evaluation Lab

## Objective

ECC is installed as a complete, inspectable capability library so the two local
GPU-backed model endpoints can assess what is useful, redundant, unsafe,
incompatible, or worth testing. Humans should not manually curate thousands
of files before the models can inspect them.

## Evaluation pipeline

1. **Acquire**: pin and retain the complete ECC upstream source.
2. **Discover**: inventory every file and classify candidate capabilities.
3. **Static review**: both local models independently inspect the same evidence.
4. **Compare**: preserve both assessments, evidence, uncertainty, and disagreement.
5. **Design tests**: models propose reproducible tests and acceptance criteria.
6. **Authorize**: SCC decides which proposed tests may execute and with what scope.
7. **Sandbox test**: run only approved tests in an isolated workspace with no
   credentials, no network by default, bounded CPU/RAM/time/disk, and no access
   to the host or production repositories.
8. **Measure**: record functional results, security findings, latency, token use,
   VRAM/RAM use, dependencies, failures, and reproducibility.
9. **Decide**: retain, reject, adapt, or defer each capability with evidence.
10. **Integrate**: only SCC-approved capabilities enter active OpenCode/CAYU use.

## Two-model protocol

Both endpoints receive identical capability metadata and source excerpts.
Each evaluator returns structured JSON. One model must not see the other's
conclusion before submitting its assessment. Agreement is not proof; disagreement
triggers a third adjudication step or an explicit human/SCC review. Model reports
are hypotheses until verified by tests.

The endpoints are configured in `config/ecc-evaluation.json`. Their URLs and
model identifiers are configuration, not assumptions about which GPU is faster.
The initial defaults use the two known local OpenAI-compatible ports; verify
the live server/model identity before starting a full run.

## Evidence record

Each assessment must preserve:
- upstream commit, path, SHA-256, category, and file metadata;
- model endpoint and reported model identity;
- prompt/config version, timestamp, latency, token usage when available;
- structured assessment and raw response;
- test proposal, authorization reference, sandbox image/environment;
- command, exit status, logs, resource measurements, and artifact hashes;
- final SCC decision and rationale.

## Scoring

Do not rank by model opinion alone. Evaluate:
- usefulness for a defined project task;
- correctness and reproducibility;
- security and permission footprint;
- overlap with native OpenCode, ECC, CAYU, or SCC functions;
- integration and maintenance cost;
- performance on the actual hardware/model configuration.

A capability can be useful but unsafe to activate, or safe but redundant. Keep
those dimensions separate.

## Safety and authority

The first implementation performs **static review only**. It does not import,
execute, install, or activate ECC code. A later sandbox runner must require
an SCC authorization record and enforce deny-by-default permissions.

- SCC: governance, policy, approval, budget, audit, acceptance.
- CAYU: durable operational tasks/workers/leases/workflows/recovery in Motor 1.
- OpenCode: developer harness and native tool permissions.
- ECC: candidate engineering capabilities.

ECC hooks, model conclusions, and generated test plans are not security
boundaries and cannot grant themselves authorization.

## Current implementation boundary

`scripts/ecc_capability_evaluator.py` discovers files and asks two configured
OpenAI-compatible endpoints for independent static assessments. It records
inventory and model reports. It is not yet a sandbox executor, benchmark
framework, or production integration mechanism. Validate it against a small
sample before running the complete catalog.

## Test proposal and SCC authorization boundary

The static-review response schema also accepts model-proposed tests. Each proposal
must specify a test type, objective, procedure, acceptance criteria, risk level,
and required environment. Supported types are static analysis, unit test,
integration test, performance test, security review, and manual review. Model
responses must not contain executable shell commands or claim that a test ran.

Run `scripts/ecc_test_plan_manager.py` after static evaluation to convert those
proposals into individual JSON review records under
`var/ecc-evaluation/test-proposals/`. The records are always created with
`status=pending_scc_review`, `authorized=false`, and `executed=false`.
They contain the capability source hash and evaluator provenance. This is a
proposal generator, not an authorization verifier or test runner.

### Required SCC authorization record before any future execution

A future sandbox executor must accept authorization only from an authenticated
SCC decision interface, never from model output or a user-editable local JSON
file alone. The authorization must bind all of the following:

- exact proposal ID and immutable capability/source hash;
- explicit approved decision and SCC authorization ID;
- exact sandbox profile and immutable sandbox image/runtime identity;
- exact command and argument allowlist (no free-form shell);
- explicit read-only source mounts and dedicated writable output directory;
- network denied by default, credentials absent, and no host socket/device mounts;
- hard CPU, memory, process-count, disk, and wall-clock limits;
- expiration time, issuer identity, audit event, and one-time execution nonce;
- output artifact hashes and terminal status returned to SCC.

Any changed source hash, command, image, scope, or expired authorization must
invalidate the approval. A proposal is not executable merely because both
models agree or because it has a high score.

### Current phase boundary

Implemented stages: complete source inventory, logical capability grouping,
two-model independent static review, structured model-proposed tests, and
pending-SCC proposal records.

Not implemented: authenticated SCC authorization API, sandbox provisioning,
command runner, resource enforcement, artifact attestation, and runtime/GPU
benchmark collection. No execution is possible through the proposal manager.
