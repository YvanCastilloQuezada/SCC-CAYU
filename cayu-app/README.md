# cayu-app

A Cayu application with the standard capability layout. Its registered specialist
identity is `cayu-app`. The scaffold profile records its selected capabilities.

## Application structure

Describe the requested job in `agents/agent.py`; update `tests/test_agent.py`
and `evals/agent.py` to prove that behavior. The project factory is `build_app()`
in `app.py`. Run `cayu guide anatomy` for its lifecycle contract.

Run `uv run --no-sync cayu guide authoring#cayu-map` to select another concept only when
the requested behavior requires it. For durable operational changes, start with
`uv run --no-sync cayu guide durable-operations`; it covers propose, authorize, act once,
verify, inspect, and recover. `uv run --no-sync cayu guide references` contains the
package-shipped offline references.

## Setup and prove the project

```bash
uv sync
uv run --no-sync cayu guide anatomy
uv run --no-sync cayu inspect --json
uv run --no-sync cayu check --fail-on warning --json
uv run --no-sync pytest
uv run --no-sync cayu eval run
uv run --no-sync cayu session list
```

Run setup and proof commands in the listed order. Do not parallelize commands that construct the application against the same database; first use of local SQLite may initialize or migrate its schema.

These commands require no model API key. They prove project construction,
static wiring, a deterministic model response, and its eval.

## Inspect with the Developer dashboard

Cayu's packaged Developer dashboard reads the same durable stores
as the project commands. Start it in a separate terminal:

```bash
uv run --no-sync cayu serve --dev
```

Then open `http://127.0.0.1:8000/cayu/`. The explicit `--dev` flag enables
unauthenticated trusted-local access only. It does not make the Developer dashboard
the application's end-user UI or configure a production deployment.
Project serving also derives Evals project/release identity and uses
the configured durable Evals store (`CAYU_DATABASE_URL`, else `data/cayu.db`) automatically. With the normal live
provider configured, open a completed or failed simple session, choose
**Evaluate**, review its assertions, save or approve the captured result, and
start one bounded fresh trial. The generated target reuses the registered specialist
and its ordinary runtime policy; no Evals-specific Python configuration is
required.
Run `uv run --no-sync cayu guide evals-first` for the shortest suite, baseline,
and comparison workflow. Add `cayu guide evals-ai-quality` only after explicitly
choosing judge provider, model, privacy, and same-model policy.
Never mount it with unauthenticated open access on a public listener;
client-IP checks are not authentication. Public or deployed Developer
dashboard access requires an authenticated access policy.

## Serve a deployment

Without `--dev`, `cayu serve` requires Developer dashboard credentials.
`[tool.cayu.serve].auth` in `pyproject.toml` names
`cayu.server.environment_auth:OPERATOR_BASIC_AUTH`, which reads HTTP Basic
credentials from `CAYU_OPERATOR_USERNAME` and `CAYU_OPERATOR_PASSWORD` when the
server starts. If either is unset or empty, the server refuses to start:

```bash
export CAYU_OPERATOR_USERNAME=operator
export CAYU_OPERATOR_PASSWORD='replace-with-a-long-random-password'
uv run --no-sync cayu serve --host 0.0.0.0
```

The listener uses plain HTTP; expose it only through a trusted TLS-terminating
proxy. On Cayu Cloud, `cayu cloud init` writes this same `cayu serve` command,
Cloud provides both variables to each Agent, and
`cayu cloud service credentials --application APP` shows them. To use another
identity source, point `auth` at your own auth dependency, for example one built
with `BasicAuth.from_environment(...)` (`uv run --no-sync cayu guide references#server`).

## Run with a live provider

Provider intent is explicit. This scaffold defaults to `no live provider`;
override it with `CAYU_PROVIDER=openai`, `anthropic`, `openrouter`, `cayu-gateway`,
`openai-subscription`, `openai-chat`, or `ik-llama`. API-key variables authenticate that choice and never
select it automatically.

`configuration/settings.py` reads these variables from the process environment;
the project doesn't load a `.env` file itself. To keep them in `.env`, which
`.gitignore` excludes, add `--env-file .env` to `uv run`, for example
`uv run --no-sync --env-file .env python run.py --message "YOUR REQUEST"`.
Variables already set in the shell take precedence.

OpenRouter is a first-class scaffold choice. Fireworks, Baseten, OpenCode Go,
and other compatible endpoints work through Cayu's generic adapter. IK_llama.cpp
is also configured through that adapter using its OpenAI-compatible Chat
Completions API; see [the repository provider setup](../docs/IK-LLAMA-PROVIDER.md).
This setting selects one default provider for this app process; it is not yet a
dynamic multi-capability router. Run
`uv run --no-sync cayu guide providers#compatible-chat-completions` for exact setup.

OpenAI Platform API:

```bash
export CAYU_PROVIDER=openai
export OPENAI_API_KEY=sk-...
uv run --no-sync python run.py --message "YOUR REQUEST"
```

Set `OPENAI_BASE_URL` to send these requests to an OpenAI-compatible Responses
endpoint instead, as the OpenAI SDK does; `configuration/settings.py` reads it.
Plain `http://` is accepted only for localhost.

Anthropic API:

```bash
export CAYU_PROVIDER=anthropic
export ANTHROPIC_API_KEY=sk-ant-...
uv run --no-sync python run.py --message "YOUR REQUEST"
```

OpenRouter (the model slug is always explicit):

```bash
export CAYU_PROVIDER=openrouter
export OPENROUTER_API_KEY=sk-or-...
export CAYU_MODEL=vendor/model
uv run --no-sync python run.py --message "YOUR REQUEST"
```

Optional `OPENROUTER_HTTP_REFERER` and `OPENROUTER_APP_TITLE` values add
OpenRouter attribution headers. Set `OPENROUTER_ROUTER_METADATA=enabled` to
retain only bounded routing evidence; free-form pipeline and attempt data is
never persisted. Put OpenRouter routing controls such as `provider.order`,
`provider.allow_fallbacks`, `provider.require_parameters`, `provider.zdr`, and
`provider.data_collection` in `AgentSpec.provider_options["openrouter"]`.

Cayu Gateway (explicit endpoint; the model is the `primary` model slot's default,
`bedrock/claude-sonnet-4-5`, which Cayu Cloud can bind to another approved model):

```bash
export CAYU_PROVIDER=cayu-gateway
export CAYU_GATEWAY_BASE_URL=https://YOUR_GATEWAY/v1
export CAYU_GATEWAY_API_KEY=YOUR_KEY
uv run --no-sync python run.py --message "YOUR REQUEST"
```

Gateway owns balances and spending caps. Runtime's local cost estimates remain
execution safeguards. Run `cayu guide providers#cayu-gateway` for reported usage
and authenticated generation lookup.

Your own ChatGPT subscription for local testing:

```bash
uv run --no-sync cayu auth openai login
CAYU_PROVIDER=openai-subscription uv run --no-sync python run.py --message "YOUR REQUEST"
```

Subscription mode selects `gpt-6-luna` by default. Set `CAYU_MODEL` if your plan
offers a different model. A provider failure prints the provider's explanation
with credentials removed; add `--show-provider-errors` for the full error record.

This experimental path is intended for the subscription holder's own local
development and evaluation. It is not intended for production, customer-facing
or multi-user services, credential sharing, resale, or bypassing plan limits.
For production, use the OpenAI Platform API or another officially supported
provider. Run `uv run --no-sync cayu guide providers#openai-subscription` for the local
support boundary.

Deployed to a Cayu Cloud that runs its Gateway, the project needs none of these
settings: for an Agent that sets no provider of its own, Cloud sets
`CAYU_PROVIDER=cayu-gateway` and the Gateway's address and key. The starter agent's
model comes from its `primary` model
slot (declared with `app.require_model` in `agents/registration.py`): bind it with
`cayu cloud connections bind --application AGENT primary --model MODEL` and new
sessions use that model. Run limits and retries are Agent settings: change them on
the Agent's Settings page. `CAYU_MODEL` still sets the default model until the model
slots replace it; set it in `agents/agent.py` instead.

`--agent` is optional while this is the only registered specialist. The checked-in
`AGENTS.md` is the local instruction surface for coding agents.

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
