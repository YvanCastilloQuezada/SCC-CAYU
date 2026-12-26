# AGENT-COMPONENTS-LAB — execution pipeline

## Decision: three distinct agent responsibilities

The lab uses three roles, not one self-certifying agent:

1. **Prompt Engineering Agent** — researches component identity and authors a component-specific evaluation prompt.
2. **Component Evaluation Agent** — executes the prompt, inspects the source and produces evaluation artifacts.
3. **Evaluation Evidence Reviewer** — independently audits the evaluation and either passes it or requests corrections.

This separation prevents the same agent from writing instructions, making claims and certifying its own claims. The agents are logical roles; they do not imply three separately running processes or model instances.

## One-component workflow

`DISCOVERED → IDENTITY_VERIFIED → PROMPT_DRAFT → PROMPT_READY → EVALUATION_IN_PROGRESS → EVALUATION_SUBMITTED → REVIEW_IN_PROGRESS → PASS | PASS_WITH_FINDINGS | REVISION_REQUIRED | BLOCKED | REJECTED`

- `PROMPT_READY` requires prompt quality score >=14/16 and all critical dimensions nonzero.
- `EVALUATION_SUBMITTED` requires all eight artifacts plus `evaluation_run.json`.
- `PASS` / `PASS_WITH_FINDINGS` require reviewer evidence audit.
- `REVISION_REQUIRED` returns to evaluator with exact findings; prompt engineer is involved only if the prompt itself is defective.
- A review pass is not production approval.
- Integration is a separate SCC governance decision and requires human/SCC authorization.

## Parallelism and order

- Start with one component as a pilot; do not launch all 23 concurrently.
- Complete identity and source provenance first.
- Run static inspection before functional tests.
- Functional execution requires an explicit authorization record and isolated environment.
- After the pilot workflow is proven, process the remaining components in controlled batches.
- Never let two agents write the same component evaluation artifacts simultaneously.

## Canonical paths

```
/home/arki/AGENT-COMPONENTS-LAB/
  agents/
    prompt-engineering-agent/
    component-evaluation-agent/
    evaluation-evidence-reviewer/
  components/
    <category>/<slug>/
      source/                 # preserved source checkout; never overwrite silently
      metadata/
      prompts/
      evaluation/
      review/
  registry/
    component-registry.json
    execution-queue.json
  reports/
  schemas/
```

Repository-side agent profiles live in `agents/`; the Ubuntu local root remains canonical for checkouts, isolated environments and run artifacts. The repository files are the versioned source of truth for instructions and schemas.

## Pilot gate

The pilot should use one component whose identity and local path are actually confirmed by the local discovery report. The inventory's AC-008 Coder Eval path is a candidate only: its record explicitly says historical-only path verification. Do not assume it exists until the scan confirms it.

Pilot acceptance:
- correct source identity and commit;
- prompt status READY with provenance;
- all eight artifacts generated with traceable evidence;
- evaluation run record accurately lists commands and side effects;
- independent review PASS or PASS_WITH_FINDINGS;
- no unapproved mutation or integration.

## Automation boundary

The current repository change installs versioned agent profiles and task contracts. It does not install or register these profiles into the user's running CAYU process. Runtime registration must be a separate, tested adapter using CAYU 0.28.0 native AgentSpec, registration and task/work-contract APIs, governed by SCC. Do not edit CAYU registration files merely to make the profiles appear executable until a local test proves the registration seam and permissions model.
