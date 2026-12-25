# Coding-agent instructions

Cayu is a Python runtime for long-running agents: durable sessions that survive restarts and redeploys, human approval before side effects, spend caps enforced before each model call, and multi-agent collaboration.

| Capability | Cayu parts |
| --- | --- |
| Durable sessions and recovery | `SQLiteSessionStore` or `PostgresSessionStore` (`cayu.storage`) with `ResumeRequest`; `ExecutionProfilePolicy` (`cayu.runtime`) governs resumes on a new build |
| Approval before side effects | `ToolPolicy` returning `ToolPolicyDecision.REQUIRE_APPROVAL` (`cayu.tools`), resolved through `cayu.approvals` |
| Spend caps | `BudgetLimit` per request and `BudgetPolicy` per app (`cayu.budgets`), checked before each model call |
| Timers and background work | `TaskStore` workers and `TaskSchedulePolicy` for scheduled follow-ups (`cayu.tasks`) |
| Multi-agent collaboration | `SubagentTool` (`cayu.tools`), forks, and participants with durable requests (`cayu.collaboration`) |
| Claude Code or Codex runs | `run_external_agent` with `ClaudeAgentAdapter` or `CodexAgentAdapter` (`cayu.external_agents`, extras `cayu[claude-agent-sdk]` and `cayu[codex]`) and a launcher: `linux_agent_launch` (Docker-free Linux confinement with Landlock ABI 6 and seccomp), `local_agent_launch` (no sandbox), or `docker_agent_launch`, recorded as sessions with usage and deadlines; see `cayu guide external-agents` |

Cayu is Python only and is not a graph DSL: agents, tools and workflows are ordinary Python. It is not only a hosted service: run it on your own infrastructure or deploy to the optional Cayu Cloud.

The registered specialist identity is `cayu-app`.

## SCC-CAYU architecture boundary

This application is the CAYU 0.28.0 operational engine within the canonical
**SCC → CAYU → Capabilities** architecture. SCC owns governance and business
authorization. CAYU selects and coordinates capabilities. Providers, IK_llama.cpp,
OpenCode, specialist agents/frameworks, MCP tools and external services are
execution capabilities; none becomes a second task engine or governance
authority.

The current scaffold registers one default model provider per app process.
The explicit `ik-llama` choice uses CAYU's generic OpenAI-compatible Chat
Completions adapter. Do not describe this as dynamic selection or composition
across all capability routes. Do not add a competing router or use OpenCode as
a mandatory inference gateway. Any future capability dispatcher must use
verified public CAYU 0.28.0 interfaces, preserve SCC's authorization boundary,
and correlate child execution evidence to the parent CAYU operation.

Edit the existing agent, test, and eval to implement the user's first requested
job. Do not retain the starter and add a second agent. Tools are registered in
`agents/registration.py`; change their policies deliberately. Do not create echo,
pass-through, or placeholder tools.

## Jobs that wait, approve, or spend

If the job waits for a person or an outside reply, needs approval before a side
effect, sends reminders or expires requests, or must cap model spending, read
`uv run --no-sync cayu guide long-running` first. It names the Cayu part for
each pattern and the restart test that proves it.

## When the user asks for...

Users describe product behavior, not Cayu concepts. Before building one of these
yourself, use the Cayu feature that already does it:

| The user asks for | Use | Read |
| --- | --- | --- |
| A chat, follow-up questions, "remember what I said" | Keep `outcome.session_id`, then `run_to_completion(app, ResumeRequest(session_id=..., messages=[...]))`. A new `RunRequest` always starts an empty conversation. | `cayu guide references#sessions` |
| Approval before the agent acts, "let me confirm first" | A tool generated with `cayu generate tool NAME --agent cayu-app --effect external`. Listed external tools pause for approval under `policies/tools.py`; resolve pauses on the Developer dashboard's Pending page. Do not build a separate approve button or approval table. | `cayu guide durable-operations` |
| The agent asking the user a question mid-task | The `ask_user` tool, a durable user-input pause | `cayu guide references#approvals` |
| Structured data back (JSON, fields, a list) | `RunRequest(structured_output=StructuredOutputSpec(...))`, then `outcome.structured_output.output`. Do not parse JSON out of `final_text`. | `cayu guide structured-output` |
| A new capability: call an API, read data, compute | A typed tool with a declared `ToolEffect` | `cayu guide references#domain-tool` |
| A web UI that shows progress or live results | `web/`, served at `/`: add an area in `web/src/agent/` and list it in `web/src/agent/index.tsx`; leave `GENERATED.` files to the generator (README "The web app"). A page outside it follows Cayu with `connect()` from the served `client.js`; do not poll on a fixed timer. | `cayu guide app-ui` |
| Work that runs in the background or later | `TaskStore`, dispatcher and worker, run as a `[tool.cayu.workers]` entry (`cayu worker NAME`), not only inside the web server | `cayu guide references#background-work` |
| Reminders, chasing, or expiry ("remind after 24 hours", "expire after a week") | A one-shot task with `available_at` and `TaskSchedulePolicy`, run by `run_task_worker`. Do not write a polling loop over timestamps. | `cayu guide long-running#timers` |
| Remembering facts across conversations | The knowledge tools (remember, search) | `cayu guide references#knowledge` |
| Knowledge that stays true, notes that go stale, "is this still right?" | Say what each entry rests on and register checks with `app.knowledge_checks.register(...)`; people find flagged entries with `cayu knowledge flags list`. Do not build a staleness job or an "outdated" column. | `cayu guide knowledge-upkeep#register-a-check` |
| Running a fixed command or parsing files in isolation | `cayu new NAME --execution docker` on the agent preset: a hardened per-session sandbox your tools reach with `require_sandbox_runner(ctx)`. Don't switch to the coding preset for this. | `cayu guide references#environments` |
| Editing files and running tests in a code repository | `uv run --no-sync cayu generate preset coding --execution docker` converts this project to the coding preset; review `--dry-run --table` first. It never overwrites files you changed. | `cayu guide applications#planning` |
| Another agent for a sub-task | Subagent tools | `cayu guide references#subagents` |
| Spending or usage limits | Budgets and run limits | `cayu guide references#cost-control` |
| Separate organizations (client firms, households) sharing one deployment, each with several people who sign in and see only their own organization's data; not your own customers or users, who are each one person | `cayu new NAME --preset b2b`: the web app with organizations and member sign-in | `cayu guide b2b` |
| A product whose own frontend or other systems call the agent over an authenticated API for their end users | `cayu new NAME --preset service` | `cayu guide references#server` |

Run every `cayu guide` command as `uv run --no-sync cayu guide ...`.

Use the Cayu Map to choose only the concepts the job needs:
`uv run --no-sync cayu guide authoring#cayu-map`. If the job observes, proposes, authorizes,
executes, verifies, or recovers an operational change, read the runnable paved
path first: `uv run --no-sync cayu guide durable-operations`.

If another capability is required, use the smallest package-shipped reference
from `uv run --no-sync cayu guide references`.

OpenRouter is a first-class scaffold choice. Fireworks, Baseten, OpenCode Go,
and other compatible endpoints work through Cayu's generic adapter. Run
`uv run --no-sync cayu guide providers#compatible-chat-completions` for exact setup.

This scaffold is for local development. Deployment is a separate task.

## Running on Cayu Cloud

`uv run --no-sync cayu cloud init` writes `cayu-cloud.toml` and
`uv run --no-sync cayu cloud deploy` deploys it. On Cayu Cloud the web process
sleeps when it has been idle and wakes on the next request, and nothing it
started runs while it sleeps. Put work that must keep going without requests
(polling, task workers, timers, watchers) in `[tool.cayu.workers]`, which runs
as the Agent's `[worker]`, and work on a timetable in `[[schedules]]`. A worker
whose entrypoint returns `run_task_worker_until_idle`'s result when
`worker_until_idle_requested()` is true can get `--until-idle` (`cayu cloud init`
says when it does and why not), and Cayu Cloud then
starts it only when its tasks are due, so an idle Agent costs nothing. Don't try to stop the web process from sleeping in the
manifest: `idle_timeout_seconds` can't turn sleep off.

If people outside your own team will use the application, do not improvise
product authorization around raw Cayu routes. When people from separate
organizations share one deployment, regenerate with `cayu new NAME --preset b2b`;
when your own product or other systems call the agent over an API, use
`cayu new NAME --preset service` or adopt Cayu's maintained service contract.

## Project commands

- Setup: `uv sync` (it installs the test tools in the `dev` dependency group).
- Run setup and proof commands sequentially. Do not parallelize application-
  constructing commands against the same database.
- Application contract: `uv run --no-sync cayu guide anatomy`.
- Authoring details: `uv run --no-sync cayu guide authoring`.
- Inspect/check: `uv run --no-sync cayu inspect --json` and
  `uv run --no-sync cayu check --fail-on warning --json`.
- Hermetic proof: `uv run --no-sync pytest` and `uv run --no-sync cayu eval run`.
- Local Developer dashboard: run `uv run --no-sync cayu serve --dev` in a separate
  terminal and open `http://127.0.0.1:8000/cayu/`. This is not the application's
  end-user UI or a production server configuration.
- Deployed Developer dashboard: `cayu serve` without `--dev` authenticates operators with
  `CAYU_OPERATOR_USERNAME` and `CAYU_OPERATOR_PASSWORD` through
  `[tool.cayu.serve].auth` and refuses to start without them. Keep that setting
  unless you replace it with another authentication dependency; never remove it.
- First Developer dashboard evaluation: `uv run --no-sync cayu guide evals-first`.
- Never mount it with `OpenAccess()` on a public listener.
- Client-IP and forwarded-header checks are not authentication. Use
  `AuthenticatedAccess(...)` for any public or deployed Developer dashboard.
- Live execution: `uv run --no-sync python run.py --message "USER REQUEST"` after configuring a
  provider in `app.configured_provider()`.

Use public `cayu` imports and public CLI JSON only. Do not depend on Cayu source,
private symbols, or import-time application construction.

If the job truly needs a tool, read `cayu guide tool-effects`; every tool must
declare `ToolEffect`, and effect metadata does not authorize execution. Every
custom tool, including read-only ones, also needs
`execution_profile_identity=ExecutionProfileBehaviorIdentity(name=..., behavior_version="1", implementation_version="1")`
in its class-level `ToolSpec`: without it, paused or resumed sessions fail with
`ExecutionProfileMismatchError ... tool_implementations` as soon as the tool set
changes. Bump `behavior_version` when a tool's behavior changes. A
`ScriptedModelProvider` proves handling of predetermined calls, not prompt
comprehension or live model behavior. A custom tool's result reaches the model
only through its `content`, never its `structured` data: assert on
`model_facing_text(provider.requests[i])` to check what the real model would read.

For the starter's first real tool, run
`uv run --no-sync cayu generate tool TOOL_NAME --agent cayu-app --effect EFFECT`.
Then replace the generated sample schema, implementation, test, and eval with
domain behavior; `cayu check` keeps the tracer-bullet warning active until the
explicit authoring marker is removed.

## Capability profile

The scaffold contract, explicit registration, capability cards, and commands below describe the same normalized profile. Inclusion alone grants no model exposure or execution authority. `cayu new` also creates ignored private `data/memory-evidence.key` material for durable recall evidence; set `CAYU_MEMORY_EVIDENCE_KEY` to rotate or provision it outside local development.

| Capability | State | Contract |
| --- | --- | --- |
| `knowledge` | configured | Reviewed durable knowledge, retrieval, curation, and maintenance. |
| `memory` | configured | Context selection, recall, compaction, and memory attribution. |
| `mcp` | available, not configured | External MCP clients, protocols, and hosted-tool adapters. |
| `tasks` | configured | Durable tasks and application-owned operation lifecycle wiring. |
| `human-input` | configured | Durable pause and application-owned human input resolution. |
| `approvals` | configured | Explicit approval policy and settlement boundaries. |
| `artifacts` | configured | Durable local artifacts with bounded model-facing discovery. |
| `recovery` | configured | Durable interruption inspection and explicit recovery entry points. |
| `evals` | configured | Credential-free behavioral acceptance and durable eval evidence. |
| `observability` | configured | Event sinks, logging, tracing, and metrics adapters. |
| `app-database` | available, not configured | Application-owned tables in the `app` PostgreSQL schema beside Cayu's, with SQLAlchemy models and Alembic migrations. |
| `web-app` | configured | A web app, which `cayu serve` serves at / beside the Developer dashboard at /cayu/: Overview, Settings and the Agent's own areas, such as Task runs, with links to Cayu's Inbox. Its people are the Agent's operators: Cayu Cloud's, with their Cloud roles, when deployed, and you under `cayu serve --dev`; with organizations, the organizations' members instead. Leave it out with --without web-app. |
| `organizations` | available, not configured | Several businesses on one deployment: organizations and memberships in the application's own tables, turned into Cayu resource-access grants, so each person sees only their own conversations and their organization's. The web app's people become the organizations' members, with Members and an organization switcher; operators keep the Developer dashboard. With knowledge and memory (the agent preset), each organization's knowledge is its own: notes carry the conversation's organization, and recall and lookup return only that organization's entries. Needs web-app and app-database. |
| `remembered-approvals` | available, not configured | Remembered approvals: a person approving a paused call can have the same kind of call in that session run without asking again. Tool authorization grants in the application's database, served by `cayu serve`; only full-access roles and the subjects in CAYU_GRANT_OWNERS may grant. |


## Cayu application convention

`[tool.cayu.scaffold]` records the exact generated plan. It is a source
generation and checking contract, not runtime authority. Implement a concern
in its owning package first, then wire it through `agents/registration.py` or
the explicit application composition seam. Keep `app.py` composition-only.

Service-owned artifact, knowledge, and delegation extensions are declared in
`[tool.cayu.scaffold].extensions`, sorted and unique, after explicit wiring.
Keep generated `capabilities` unchanged. See
`cayu guide applications#explicit-service-extensions` for migration and scope
requirements; declarations grant no authority and do not change authentication.

| Requested concern | Canonical home |
| --- | --- |
| Agent identity, model defaults, thinking, and metadata | `agents/` |
| System/developer prompt material | `prompts/` |
| Native model-callable capability and `ToolEffect` | `tools/` |
| Exposure, grants, authorization, approval, context, execution, egress, budgets, retries | `policies/` |
| Workspace, runner, artifacts, vaults, MCP servers, knowledge bindings, lifecycle | `environments/` |
| Deterministic multi-step orchestration | `workflows/` |
| Tasks, workers, watchers, interruptions, completion, and recovery | `operations/` |
| Reviewed knowledge, retrieval, curation, embeddings, and maintenance | `knowledge/` |
| Model-facing context, recall, compaction, and memory attribution | `memory/` |
| Business rules and data transformations | `domain/` |
| External clients, protocols, and MCP adapters | `integrations/` |
| Behavioral acceptance evidence | `evals/` |
| Runtime correctness and architectural contracts | `tests/` |
| Event sinks, logging, tracing, and metrics adapters | `observability/` |
| Final explicit construction and registration only | `app.py` |

Runtime sessions, transcripts, events, checkpoints, tasks, leases, approvals,
receipts, knowledge entries, indexes, usage, artifacts, eval results, and
snapshots belong in configured stores, never in source packages.

Use `understand -> inspect -> plan -> change -> test -> eval -> exercise ->
report evidence`. Reproduce this exact selected architecture safely in a
disposable reference, reviewing the write-free preview before applying it:

```bash
reference_parent="$(mktemp -d)"
uv run --no-sync cayu new cayu-app_reference --preset agent --provider neutral --execution none --json --agent-name "cayu-app" --dir "$reference_parent" --dry-run
uv run --no-sync cayu new cayu-app_reference --preset agent --provider neutral --execution none --json --agent-name "cayu-app" --dir "$reference_parent"
```

Run the command through `uv --no-sync` so the disposable reference uses this
project's installed, exactly pinned Cayu version even though its target directory
is elsewhere. The project-local uv cache under ignored `.cayu/` keeps these
commands usable in workspace-restricted coding-agent sandboxes. `cayu new`
creates projects. `uv run --no-sync cayu generate preset PRESET --dry-run --table`
plans a change to another preset or capability set, such as `coding --execution
docker`; it updates only files that still match what was generated and lists the
ones you changed as conflicts instead of overwriting them. For anything else,
adjust the reference flags, compare only the owning files, then update this
project and `[tool.cayu.scaffold]` explicitly.

Do not grant authority through prompts, add filesystem auto-discovery, rewrite
arbitrary Python, start lifecycle work during import, or delete the scaffold
contract to silence diagnostics. A custom layout is an explicit migration.


## Durable data

Cayu's session, task, knowledge, and event watcher stores live in the
configured database. `configuration/storage.py` opens them with
`open_application_stores`: `CAYU_DATABASE_URL` selects PostgreSQL, and without
it they use local SQLite at `data/cayu.db`. Cayu CLI commands resolve
`CAYU_DATABASE_URL` before `[tool.cayu.session_store]`, so they read the same
database as the app.

- Keep application-owned durable records, such as orders, cases, ledgers, and
  sync cursors, in that configured database. Application tables may share it
  with their own table prefix; Cayu reserves the `cayu_` prefix for its tables.
- `data/` locally and `/data` in a deployment hold files: artifacts, uploads,
  and fixtures. Do not open SQLite files there for durable application state; a
  deployment's `/data` may be a network filesystem.
- Deployments set `CAYU_DATABASE_URL` to a migrated PostgreSQL database
  (`cayu storage migrate` is a deploy step; running apps only validate the
  schema) and set `CAYU_REQUIRE_POSTGRES=1`, which makes every Cayu SQLite store
  refuse to open instead of silently writing local files.
- `CAYU_DATABASE_POOL_MAX` (default 5) bounds the shared connection pool. Behind
  a transaction-pooling proxy such as PgBouncer, set `CAYU_DATABASE_DIRECT_URL`
  to a direct server address for the task-admission `LISTEN` connection.
- A deployment needs `CAYU_MEMORY_EVIDENCE_KEY`, because the local
  `data/memory-evidence.key` is git-ignored and never reaches a deployment.
  Cayu Cloud sets it for each deployed Agent, from a stable key of the Agent's
  own; any other deployment must set it to a stable secret.
  Where neither exists, such as a CI checkout, the root `conftest.py` gives the
  tests a throwaway key, and `cayu check` and `cayu inspect` borrow one and say
  so, so all of them run without setup.
  `cayu eval run` borrows one only while `CAYU_DATABASE_URL` is unset and
  `data/cayu.db` holds no sessions yet; otherwise it needs that store's stable
  key and refuses with `MEMORY_EVIDENCE_KEY_REQUIRED`.

## The web app

`cayu serve` serves this Agent's web app at `/`, its routes under `/app` and the Developer
dashboard at `/cayu/` (`[tool.cayu.serve] ui` and `routers` in `pyproject.toml`). Its people
are the Agent's operators, who sign in as they do to the Developer dashboard: deployed, Cayu
Cloud's operators with their Cloud roles (every role reads and decides, `admin` and
`developer` change things); under `cayu serve --dev`, you. `uv run --no-sync cayu serve
--dev` serves it at http://127.0.0.1:8000/.

Each file says in its first doc comment whether it is `GENERATED.` (the generator owns it and
may rewrite it) or `THE AGENT'S OWN.` (yours).

| Path | What it is | Whose |
| --- | --- | --- |
| `web/src/main.tsx`, `web/src/app/` | The shell: browser routes at `/`, the area pattern, the layout with its navigation and profile menu, the status pages, the API requester | Generated |
| `web/src/api/`, `web/src/generated/` | Typed clients for the generated routes, and the Overview and Settings areas | Generated |
| `web/src/blocks/task-runs.tsx` | TaskRuns: the Agent's Cayu tasks, one row per run (`GET /app/task-runs`) | A Cayu building block |
| `web/src/agent/` | This Agent's own areas (Conversations, Task runs) and `index.tsx`, which lists its areas | The Agent's |
| `web/src/kit/shadcn/` | The component kit: stock shadcn (Base UI, base-nova) and the parts built from it | Generated |
| `web/e2e/` | The smoke test: `cayu serve --dev` serves the app, and every area opens in a browser | The Agent's |
| `integrations/http/__init__.py` | The routes under `/app`, signed in with `cayu.server.operator_sign_in`; add the Agent's own here | The Agent's |
| `integrations/http/generated/` | The routes the generated pages read | Generated |
| `integrations/http/overview_metrics.py`, `fixed_settings.py` | This Agent's Overview metrics and the settings it reads at start-up | The Agent's |

- Add an area in `web/src/agent/` and list it in `web/src/agent/index.tsx`, and its routes
  in `integrations/http/__init__.py`.
- Conversations (`web/src/agent/conversations.tsx`) start, read and continue the agent's
  sessions through Cayu's own API at `/api` (`web/src/agent/cayu.ts`), as the Developer
  dashboard does, so Cayu checks each request: every role reads them, and `admin` and
  `developer` start and continue them. `GET /app/agent` names the agent.
- The navigation links to Cayu's Inbox (`/cayu/inbox`), where approvals and questions are
  decided, and to the Developer dashboard (`/cayu/`).
- After changing `web/src`, run `npm --prefix web ci` and `npm --prefix web run build`, and
  commit `web/static`; running and deploying need no Node. `npm --prefix web run
  check:build` fails when `web/static` isn't the build of `web/src`, and `npm --prefix web
  run dev` reloads it live against `cayu serve --dev`.
- The smoke test: `npm --prefix web/e2e ci`, `npx --prefix web/e2e playwright install
  chromium` once, then `npm --prefix web/e2e test`.
- `uv run --no-sync cayu cloud init` sets `home = "/"` in `cayu-cloud.toml`, so opening the
  Agent from Cayu Cloud lands on the app. `cayu guide app-ui` covers the app's parts.
- To leave the app out, generate with `cayu new NAME --without web-app`.

## The Knowledge area

The web app's Knowledge area (`web/src/generated/knowledge/`, reading `/app/knowledge` from
`integrations/http/generated/knowledge.py`) shows the app's people what the Agent knows, as
plain statements they can search, with where each came from and when it was learned. It lists
the suggestions waiting to be kept, which are the same records as the knowledge proposals in
Cayu's Inbox. Cayu Cloud's `admin` and `developer` (and you under `cayu serve --dev`) correct a statement or have it forgotten; a forgotten statement is archived with who forgot it and why. It shows no revisions, chunks or recall evidence: the Developer
dashboard (`/cayu/`) stays the full view. `tests/test_knowledge_area.py` checks who reads and
changes what.

## Improvement on Cayu Cloud

`cayu-objectives.toml` and `[tool.cayu.improvement]` in `pyproject.toml` say what
Compass and improvement missions on Cayu Cloud judge a change by. The objectives
are the Agent owner's decisions: ask them, never invent objectives to pass a check.
Run `uv run --no-sync cayu objectives validate` to see what a mission still needs,
and `uv run --no-sync cayu guide improvable-agents` for how to add it.
