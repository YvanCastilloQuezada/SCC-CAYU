# Agent lifecycle — OPC / SCC / CAYU

## Purpose and authority

There is one OPC-wide Agent Director. It serves multiple projects, but every intake,
definition, prompt manifest, assignment and lifecycle record is scoped to exactly one
project. No project may discover or reuse another project's private context, knowledge,
configuration or assignments.

- **SCC is authoritative:** authenticates humans, records decisions, defines project
  grants and policies, approves agent definitions and lifecycle changes, and audits them.
- **Agent Director proposes and coordinates:** identifies capability gaps, drafts the
  specialist intake and definition, selects project-scoped profiles and compiles prompts.
- **CAYU is the only execution runtime:** registers and runs an activated agent version
  only after receiving an SCC-authorized execution envelope. It does not approve roles.
- **Human owner / authorized Product Owner:** may request and review specialist needs;
  reserved legal, financial, security and external-effect decisions remain subject to
  SCC policy and human authority.

## Stage 0 — Initial formulation (mandatory and in current scope)

Before designing a specialist, create an AgentIntake. It must state:

1. **Problem statement:** what concrete problem, bottleneck, risk or capability gap must
   be solved. "We need an AI agent" is not an adequate problem statement.
2. **Expected outcome:** observable result and who consumes it.
3. **Knowledge required:** disciplines, methods, standards, domain knowledge and
   authoritative sources the agent must understand. Sources need jurisdiction, version,
   date and verification status before they can be treated as authoritative.
4. **Integrations required:** systems, APIs, repositories, data stores, tools or other
   agents with which it must interact. Listing an integration is not permission to use it.
5. **Data domains:** information classes and project data the role needs; SCC policy
   determines whether access is permitted.
6. **Constraints and exclusions:** boundaries, prohibited decisions, assumptions,
   privacy/security constraints and work explicitly outside the role.
7. **Success metrics:** measurable acceptance signals, not subjective statements such
   as "work well" or "be intelligent".

The Director may draft this intake, but cannot approve its own proposal. An incomplete
intake returns for clarification; it must not silently invent missing project facts.

The creation-stage implementation now persists this formulation in SQLite through
SQLiteAgentIntakeStore, calculates an integrity digest, and links each proposed definition
version to its originating intake. AgentCreationWorkflow.formulate() records the intake;
design_specialist() only permits a proposal when project, requester and request origin
match the intake. Identity authentication and final SCC approval are deliberately deferred
until the later governance/integration stage.

## Lifecycle states and transitions

| State | Meaning | Who/what can cause it |
|---|---|---|
| DRAFT | Intake being formulated | Owner, PO or Director |
| PROPOSED | Definition version submitted for review | Director / Agent Factory |
| APPROVED | Exact definition digest approved by SCC | Authenticated SCC decision |
| ACTIVE | Eligible for assignment; not automatically running | SCC authorization, then CAYU registration |
| SUSPENDED | No new assignments; in-flight work follows SCC stop/containment policy | SCC authorized decision |
| RETIRED | Permanently unavailable for new assignments | SCC authorized decision |
| REJECTED | Proposal denied; retained for audit | SCC authorized decision |

A new version is a new immutable definition record, normally proposed as a semantic
version increment. AgentDefinitionFactory.create_revision() requires an existing version,
the same project scope and a strictly increasing semantic version. The new version remains
PROPOSED and must be reviewed separately. Updating an agent never edits an approved version. The new version
must repeat review and approval; the previous version remains available for audit and
rollback decisions. Retiring a version does not delete its evidence.

Allowed operational transitions:
- APPROVED -> ACTIVE
- ACTIVE -> SUSPENDED
- SUSPENDED -> ACTIVE (new explicit SCC authorization)
- APPROVED / ACTIVE / SUSPENDED -> RETIRED

RETIRED is terminal. Reactivation requires a new version and a new approval, not a
state reversal. Rejection is terminal for that proposed version.

## Required SCC decision binding

Every approval, activation, suspension and retirement decision must be validated by the
trusted SCC adapter before any local state mutation. The authorization must bind the
decision reference, authenticated actor, action, project ID, agent ID, semantic version,
definition SHA-256 and applicable project grant. The adapter must fail closed for
missing, revoked, expired, mismatched or insufficiently privileged decisions.

The package's SCCDecisionPort is an explicit integration contract. It is not itself an
SCC connector or identity provider. A production implementation must call SCC's real
authenticated service/API and verify the decision there. Passing arbitrary strings as
actor or decision references is not authentication.

## Activation and CAYU registration

Activation means the version becomes eligible for assignment; it does not start a worker.
Before CAYU registration, SCC must resolve a separate execution policy for the specific
project, task and agent version. That policy defines model/provider allowlist, tool
allowlist, data scopes, network boundaries, resource budget, time limits, approval
requirements and external-effect restrictions. The agent definition and prompt cannot
grant any of these capabilities.

CAYU must reject unknown, suspended, retired, wrong-project or wrong-version assignments.
Suspension must prevent new assignments and issue a governed stop/containment instruction
for in-flight work; exact worker cancellation semantics require the CAYU 0.28.0 public
runtime adapter and must not be simulated by changing only the catalog state.

## Implemented package components and known integration gap

- dynamic_agents.py: immutable, versioned definition payloads and proposal/approval
  records. Its raw store is persistence, not authentication.
- agent_lifecycle.py: initial intake contract, append-only operational lifecycle
  journal, digest verification and an SCCDecisionPort that is called before approval
  mutation and before activation/suspension/retirement.
- AgentDirector: proposes specialist definitions and enforces project context
  boundaries in its own prompt compilation flow.

**Current phase boundary:** the present work is the agent creation and definition stage.
Identity, authentication, approval authority and SCC service integration are deferred by
design to the later governance stage; no identity provider is being implemented here.
The initial formulation and design workflow are locally persisted and linked, but the
operational activation and CAYU runtime integration are not part of this creation-stage
completion.

**Not yet an end-to-end SCC integration:** the connected SCC repository's current README
still describes SCC as authority over agents, tasks and memory, whereas the agreed
SCC/CAYU boundary assigns execution to CAYU. No verified SCC HTTP/API contract for agent
lifecycle decisions was available in the inspected repository paths. Therefore no fake
HTTP client, guessed endpoint or fabricated authentication mechanism is included.
The next integration step is to implement SCCDecisionPort against the actual SCC
identity, project authorization and decision service, then wire its persisted events to
the SCC audit/project state. After that, implement CAYU 0.28.0 public registration,
assignment rejection and worker suspension semantics.

The SQLite journal is append-only against ordinary SQL UPDATE/DELETE, but an administrator
with filesystem/database-schema control can alter it. Production deployment needs
restricted filesystem permissions, backups and independent tamper-evident audit storage.
SHA-256 is integrity evidence, not a digital signature.


## Agent need assessment — creation-stage screening

- Added `AgentNeedAnalyzer` to compare an intake against the base OPC catalog and
  dynamic definitions belonging to the same project only.
- The screening returns one of `REUSE_EXISTING`, `COMPOSE_TEAM`,
  `CREATE_SPECIALIST` or `REQUEST_CLARIFICATION`, with matched terms,
  uncovered terms, overlap warnings, missing information and a SHA-256 assessment digest.
- A team recommendation requires complementary lexical evidence; one strong role is
  preferred for reuse before proposing a new specialist.
- The analyzer is deliberately explainable and conservative. Lexical overlap is not
  semantic competency validation; candidates and recommendations require human review.
- The analyzer never creates definitions, assigns runtime workers, grants tools or
  permissions, and does not perform SCC identity or approval.
- Semantic versions now reject leading-zero/non-canonical MAJOR.MINOR.PATCH values.
- Intake-to-definition links tolerate idempotent retries.


## Stage 1 — Technical agent specification and review

The creation workflow now includes `AgentSpecificationDesigner` and
`SQLiteAgentSpecificationStore`. A specification is bound to one agent ID/version,
one project and one intake. Its SHA-256 digest covers the complete canonical payload.

The technical specification has ten required areas:

1. Professional identity, discipline, specialization, purpose and scope.
2. Knowledge domains with required depth and source metadata: jurisdiction, version,
   publication date, provenance, verification state and applicability.
3. Methods with procedure and expected evidence.
4. Tool requirements with intended operations, data scope and fallback; these are
   requirements only and never grant access.
5. Integrations with direction, interface contract and failure behavior.
6. Input/output data contracts with schema references, validation rules and sensitivity.
7. Responsibilities, exclusions and explicit responsibility boundaries.
8. Verifiable acceptance criteria.
9. Quality metrics with definition, target, measurement method and evaluation window.
10. Competence test cases with fixtures, expected behavior and pass criteria.

Specification versions are immutable. A technical reviewer can record ACCEPT or
REVISION_REQUIRED, findings and actionable changes against the exact specification
digest. ACCEPT moves the specification to TECHNICALLY_READY; it is not SCC approval
and does not activate an agent. REVISION_REQUIRED requires a new, higher specification
version; the reviewed version and its review record remain intact.

The review actor is currently an audit label, not an authenticated identity. Authentication,
review authority, SCC approval and activation remain explicitly deferred to the later
governance phase. Competence test cases are definitions only; executing them against
models/runtime and measuring actual competency is a separate validation runner still
to be implemented.


### Canonical proposal gate

`AgentProposalWorkflow` is the canonical creation path for new specialist proposals:

1. `draft()` binds a complete technical specification to the intake and the exact
   canonical digest of the proposed agent definition. It does not create a definition
   record in the OPC specialist catalog.
2. `review()` records technical findings against the specification digest.
3. `submit()` accepts only a `TECHNICALLY_READY` specification, verifies that the
   definition has not changed since review, creates the immutable `PROPOSED` definition
   and links it to the intake.

This gate separates technical readiness from SCC governance approval. The older
low-level `AgentCreationWorkflow.design_specialist()` remains a compatibility API;
new integrations should use `AgentProposalWorkflow` so an unreviewed specification
cannot enter the proposed catalog through the canonical path.


## Stage 2 — Complementary team design (proposal only)

`AgentTeamDesigner` composes two or more technically specified specialists for
one intake and one project. It requires an explicit coverage map for every required
knowledge domain, integration and data domain; rejects cross-project specifications,
duplicate role IDs, responsibility overlap, dependencies outside the team and cyclic
dependency graphs; and records matching output/input contracts as inter-agent interfaces.

The proposal binds each member to its agent version, specification version and
specification digest. It also records the decomposition rationale, intake coverage,
interfaces, team acceptance criteria, risks and a canonical SHA-256 digest.

This is a design artifact only. It does not create or approve specialist definitions,
assign agents, grant permissions, enqueue CAYU tasks or start workers. Coverage is
explicitly asserted by the designer input and is not automatically inferred from
keyword similarity. Interface matching is exact on contract name and schema reference;
unmatched interfaces require explicit integration design rather than assumed compatibility.

Tests have been authored for coverage gaps, project isolation, overlapping
responsibilities, unknown dependencies, dependency cycles and interface binding.
The OPC-agent package test suite was executed by GitHub Actions run 50472927251 on commit `00f77a6bb43f004c7650bd717055a9f02d26881e`; its package job completed successfully. This is CI evidence, not a local host or live-runtime test.


## Stage 3 — Competence evaluation and evidence

`CompetenceEvaluationRunner` executes the competence cases declared in an
agent's technical specification through an injected `CompetenceEvaluator` adapter.
Each run is bound to the project, agent/specification version and digest, model ID/version,
runtime name/version and SHA-256 digest of the runtime configuration.

Every case must return a typed observation with an explicit boolean outcome, rationale,
output reference and evidence reference. The report records per-case results and measured
metrics, then persists the complete report in an append-only SQLite store. A run is PASS
only when every declared case returns passed=true; any failed case makes the report FAIL.
Missing, malformed or untyped observations abort the run rather than being treated as
success.

The runner deliberately does not call Ollama, llama.cpp, ik_llama.cpp or CAYU directly.
A real evaluator adapter must execute the test fixture against the selected runtime,
capture outputs and evidence, and return verified references. Tests use a fake evaluator
to validate orchestration and persistence; they do not prove model competence or local
runtime integration. The runner does not independently judge whether a free-text pass
criterion is satisfied: that judgment belongs to the evaluator adapter and must be
supported by its evidence and evaluation method.

## Stage 4 — Executable model and tool competence tests

The evaluator is now backed by OpenAICompatibleCompetenceEvaluator and OpenAICompatibleTransport. The transport calls /v1/chat/completions using Python's standard library; no new package dependency is required. It can target local OpenAI-compatible servers such as llama.cpp, ik_llama.cpp or Ollama, provided the endpoint and model identifier are supported.

### Fixture contract

Each AgentTestCase.input_fixture_ref resolves under a configured fixture root to a JSON file with a messages array, an assertions array and an optional tools allowlist. Supported deterministic assertions are contains, not_contains, regex, json_valid, json_path_equals, max_chars and min_chars. A fixture with no deterministic assertions cannot pass. Natural-language pass criteria are retained as evidence but are not falsely claimed as machine-verified.

### Tool execution boundary

A fixture must allowlist each tool. Each tool must also exist in the agent technical specification, have a registered OpenAI function schema, and be executed by an injected ToolExecutor. A model response cannot grant itself tools. The executor receives the project ID and must enforce operation/data-scope policy. Tool-call rounds are bounded. Arbitrary shell, filesystem, network and deployment tools are not enabled.

### Execution and evidence

The adapter records model output, fixture reference, expected behavior, pass criteria, assertion failures, tool calls/results, model/runtime versions, runtime configuration digest, latency, prompt/completion/total tokens, finish reason and assertion counts. Evidence is written beneath the configured evidence root; report references are relative paths. Fixture traversal outside the root is rejected.

Only TECHNICALLY_READY specifications can be run by the CLI. Example:

    cd packages/opc_agents
    PYTHONPATH=src python -m opc_agents.competence_cli --spec-db var/agent_specs.sqlite3 --agent-id opc.specialist.fhir-validation --agent-version 1.0.0 --spec-version 1.0.0 --fixture-root tests/fixtures/competence --evidence-root var/competence-evidence --report-db var/competence-reports.sqlite3 --base-url http://127.0.0.1:11800/v1 --model gemma4-coder --model-version local-build --runtime ik_llama.cpp --runtime-version build-129 --runtime-config-digest SHA256_DIGEST --project-id PROJECT_ID --run-id eval-001 --enable-synthetic-fhir-tool

Use the exact model identifier exposed by the local server. Supply a real SHA-256 digest of the effective runtime configuration. Tool execution is available through the Python adapter API when a ToolExecutor and schemas are injected; the CLI currently runs model-only fixtures.

### Interpretation and limitations

- PASS means every deterministic fixture assertion passed; it does not certify broad professional competence.
- Model self-judging is not used. Qualitative criteria, factual correctness, safety and professional judgments require an independent domain-specific evaluator or human review.
- If a backend omits token usage, recorded token counts are zero and must be treated as unavailable, not zero-cost inference.
- Use synthetic fixtures and read-only tools initially; do not place production credentials or real user data in fixtures.
- No model has been run from this repository integration. Tests use fake transports and fake tool executors; they validate orchestration, not actual Gemma/ik_llama.cpp performance.
 
### Built-in synthetic tool profile
The package includes one deliberately narrow, read-only tool named fhir_validator.
It checks only that a supplied JSON object has resourceType=Bundle, type=collection,
and an entry array. This is a synthetic fixture tool, not an HL7 FHIR R4 validator,
not a certification engine and not suitable for clinical or production data.
The CLI enables it only when --enable-synthetic-fhir-tool is explicitly supplied.
Its function schema and executor are bound to the agent's declared tool requirement.
Other real tools require their own reviewed ToolExecutor adapters, schemas, project
scope checks and evidence capture. No local shell, general filesystem, network,
deployment or arbitrary application connector is enabled by this package.


### Aggregate quality and performance metrics
The report now computes total test count, passed/failed count, pass rate, cumulative and
average latency, and cumulative prompt/completion/total token counts. Per-case evidence
retains individual metrics and assertion failures. Metrics absent from the backend usage
payload remain unavailable in the evidence; they must not be interpreted as actual zero
consumption. Declared free-text QualityMetric targets are not automatically graded unless
a corresponding deterministic assertion or separately reviewed evaluator is implemented.
