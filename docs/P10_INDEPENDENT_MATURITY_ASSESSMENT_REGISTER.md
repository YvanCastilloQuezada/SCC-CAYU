# P10 — Independent maturity assessment register

**Programme:** P1–P10 World-Class Engineering  
**Authority:** SCC  
**Assessment owner:** Independent assessor (to be appointed)  
**Status:** PREPARED — NOT ASSESSED  
**Assessment boundary:** exact repository commit, named environments, explicit evidence references and sampling dates.

## 1. Independence and claim control

This register is a preparation artifact. It is not an audit opinion, certification, compliance statement or maturity score. Project authors may maintain evidence and propose dispositions, but they must not mark their own controls as independently assessed.

No assessor identity, assessment date, sample result or certification status may be inferred. Until an independent assessor is appointed and evidence is sampled, the result remains NOT_DEMONSTRATED.

## 2. Result vocabulary

- DEMONSTRATED — implementation and objective evidence were sampled and accepted by the independent assessor.
- PARTIAL — evidence supports only part of the criterion.
- NOT_DEMONSTRATED — evidence is absent, stale, insufficient or not sampled.
- NOT_APPLICABLE — the assessor documented scope rationale and approval.

## 3. Control register

| Control ID | Criterion | Framework reference | Owner | Evidence reference / digest | Assessor | Result | Risk / finding | Remediation | Reassessment date |
|---|---|---|---|---|---|---|---|---|---|
| P10-GOV-01 | SCC authority, separation of duties and authorization boundaries | ISO/IEC 27001; NIST SSDF | SCC governance | PENDING | NOT_ASSIGNED | NOT_DEMONSTRATED | Independent sampling absent | Appoint assessor; sample authorization and denial paths | NOT_SET |
| P10-ARCH-02 | Single CAYU operational engine and canonical persistence boundaries | ISO/IEC 25010; NIST SSDF | Architecture | PENDING | NOT_ASSIGNED | NOT_DEMONSTRATED | Runtime boundary not independently sampled | Review ADRs, imports, stores and process traces | NOT_SET |
| P10-SEC-03 | Identity, secrets, least privilege, negative tests and supply-chain controls | ISO/IEC 27001; NIST SSDF | Security | PENDING | NOT_ASSIGNED | NOT_DEMONSTRATED | P5 has documented gaps | Close P5 gates and sample real HTTP/process denials | NOT_SET |
| P10-QUAL-04 | Unit, contract, integration, E2E, prompt and SBOM quality gates | ISO/IEC 25010; NIST SSDF | Engineering quality | PENDING | NOT_ASSIGNED | NOT_DEMONSTRATED | P8 configured gates have exact-HEAD CI evidence (Tests run 53091168101; P8 quality run 53091168114); package coverage baseline and independent evidence sampling remain open | Run all P8 gates and sample retained artifacts | NOT_SET |
| P10-OPS-05 | Cross-process observability, recovery, backup and restore | ISO/IEC 25010; ISO/IEC 27001 | Operations | PENDING | NOT_ASSIGNED | NOT_DEMONSTRATED | P4/P7 evidence incomplete | Close supported recovery/trace gaps; execute isolated restore drill | NOT_SET |
| P10-UX-06 | Authenticated operator experience, accessibility and auditability | ISO/IEC 25010; ISO/IEC 27001 | Product / SCC | PENDING | NOT_ASSIGNED | NOT_DEMONSTRATED | P9 cockpit is currently a disconnected prototype | Implement authenticated read-only adapters and test authorization | NOT_SET |
| P10-TRACE-07 | Requirement-to-contract-to-code-to-test-to-evidence traceability | NIST SSDF | Architecture / QCID | PENDING | NOT_ASSIGNED | NOT_DEMONSTRATED | Evidence references not sampled end-to-end | Build sample set from exact commit and retained artifacts | NOT_SET |
| P10-CHANGE-08 | Change control, compatibility, rollback and contributor reproducibility | NIST SSDF | Engineering | PENDING | NOT_ASSIGNED | NOT_DEMONSTRATED | Clean contributor path not independently exercised | Run clean-environment contributor walkthrough | NOT_SET |

## 4. Evidence sampling protocol

For each selected control, the assessor records repository URL, branch and immutable commit SHA; environment, tool versions, commands and UTC timestamps; workflow/job identifiers; artifact URI and SHA-256 digest; sample rationale; observed result and deviations; evidence classification (direct, indirect, historical or simulated); assessor identity and review date.

A passing test from another SHA, a source file without runtime evidence, a simulated provider response, an unexecuted runbook or a self-authored status statement cannot be accepted as direct operational evidence.

## 5. Assessment report structure

The independent report must include scope, exclusions, method, framework mapping, sample inventory, findings, risk ratings, evidence gaps, remediation owners, target dates and reassessment criteria. Publish a maturity score only if the assessor defines a reproducible scoring model and explains its limitations.

## 6. Current disposition

- P10 preparation register: PREPARED.
- Independent assessor: NOT_ASSIGNED.
- Evidence sampling: NOT_STARTED.
- Maturity score: NOT_ISSUED.
- Certification/compliance claim: NONE.

P10 can be considered assessed only after an independent reviewer has sampled the evidence produced by P1–P9 and signed the resulting report.

## 7. Register integrity automation

Added `scripts/p10/validate_assessment_register.py` and its regression tests. The validator checks the required control-table schema, unique control IDs, required criterion/owner fields, allowed result vocabulary, and claim-control rules. In particular, a control cannot be marked `DEMONSTRATED` while evidence, assessor or reassessment date fields remain placeholders; `NOT_APPLICABLE` requires a rationale. Non-placeholder reassessment dates must use ISO `YYYY-MM-DD`; evidence references containing a `sha256:` token must contain exactly 64 hexadecimal characters. The validator is a structural guard only. It does not authenticate an assessor, verify evidence digests, sample evidence, score maturity or issue an assurance opinion.

The P8 quality workflow invokes this validator test so that unsupported P10 status claims fail CI.

**Current P10 status remains PREPARED / NOT ASSESSED.** An independent assessor, signed evidence sampling and a completed report cannot be created honestly by the implementation team or by this automation. No maturity score, certification or compliance claim is issued.
