# SCC-CAYU Operator Cockpit — five-zone workspace

This branch contains a browser-only frontend prototype for the operator workspace.

## Run

From this directory:

    python3 -m http.server 3003

Open http://127.0.0.1:3003.

## Workspace layout

- Left rail: project context, route, lifecycle phases and source status.
- Central workspace: one or two independently selectable panes.
- Inner right rail: contextual configuration, catalog and parameters.
- Outer right rail: persistent copilot conversation and request composer.
- Top navigation: project context, canonical route/phase indicators (A1–A12, B1–B7, C1–C12) and system modules.

## Included prototype views

Dashboard, Projects, SCC Governance, Agent Catalog, Memory, CAYU Operations, OpenCode + ECC, External Partners, GPU & Models, Stage Results/Artifacts, and Audit.

Route A includes twelve canonical phases (A1–A12); Route B includes seven (B1–B7); Route C includes twelve (C1–C12). The UI must distinguish canonical phase IDs from historical verifier-contract ordinals. The ten historical Route A verifier contracts are not a business lifecycle and must never be displayed as a ten-phase route. The prototype includes candidate OPC/SDLC agent catalog entries and an extensible partner list.

## ECC and external partners

ECC is treated as a capability set consumed from the existing OpenCode installation. This prototype does not install, clone, modify or execute ECC. The integration must inspect the existing OpenCode/ECC installation and expose version, skills, tool permissions, invocation events and results through a server-side adapter.

External providers and agents are separate from the internal OPC/SDLC catalog. Each partner must be registered with an adapter, declared capabilities, identity/authentication, project scope, permissions, cost limits, data handling policy, health, provenance and audit events. A model provider is not automatically an agent, and a hardware runtime is not an external agent partner.

## Important limitations

This is a design/prototype layer only. It does not connect to SCC, CAYU, OpenCode, ECC, external providers, GPU telemetry, memory stores or artifact repositories. Creating a project in this prototype changes only browser-local state; it does not create an authoritative SCC project. The copilot records a local draft intent only; it does not execute tasks.

No real agent assignments, memory retrievals, code diffs, session events, test results, GPU metrics, authorizations or operational health are fabricated. Live code streaming requires actual OpenCode session/file/diff events from a verified adapter.

## Integration rules

- SCC is the governance authority.
- CAYU 0.28.0 is the execution engine.
- OpenCode remains the coding worker; use its existing ECC installation.
- IA-LAB remains an independent model/GPU/evaluation system.
- External partners are accessed through isolated, authenticated adapters.
- No direct writes to another subsystem's database.
- No secrets in browser-delivered HTML/JavaScript.
- Read-only observability first; governed actions only after identity, authorization, cancellation, audit and integration tests pass.

## Validation status

GitHub file updates have been committed. Browser rendering, JavaScript syntax checks, accessibility checks, responsive testing and backend integration tests have not been run in the user's local environment. Do not treat this prototype as deployed or production-ready.
