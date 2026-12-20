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
