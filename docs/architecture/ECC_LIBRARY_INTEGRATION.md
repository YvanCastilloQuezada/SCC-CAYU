# ECC library integration

## Decision and source pin

ECC is retained as an upstream Git submodule at `vendor/ECC`, pinned to
`794513ac4b188d2bca645a9e44e258c89c8ba92e` (ECC OpenCode package v2.2.3).
The complete upstream source and MIT license remain intact.

## Capability inventory and installation surfaces

The upstream tree is the authoritative library. The installer synchronizes
three distinct surfaces without flattening their different purposes:

1. `vendor/ECC/`: complete upstream source, including harness adapters,
   design documents, maintenance scripts, examples, tests, and supporting
   resources.
2. `skills/`: the complete root ECC skills catalog. This is required because
   ECC's OpenCode config declares the project skills path as `../skills`
   relative to `.opencode/opencode.json`.
3. `.agents/skills/`: the separate shared-agent skill catalog.
4. `.opencode/`: complete OpenCode-specific payload, including agent prompts,
   commands, instructions, plugins, custom tools, package/build metadata, and
   OpenCode configuration.

The catalog covers agents, skills, commands, rules/instructions, hooks,
custom tools, memory/learning utilities, planning/orchestration assets,
security/audit tooling, and supporting scripts/references. Some items such as
AgentShield are research/evidence or integration surfaces, not necessarily a
standalone executable product; each must be assessed before activation.

Other harness adapters (`.claude`, `.codex`, `.cursor`, `.gemini`, etc.)
remain available in the complete upstream source but are not copied into the
active OpenCode configuration.

## Install / refresh

From the repository root:

```bash
bash scripts/install-ecc-opencode.sh
```

The script initializes the pinned submodule and synchronizes the full skills
and OpenCode trees. It does not delete unrelated local files.

Build the OpenCode plugin:

```bash
cd .opencode
npm install
npm run build
```

Start OpenCode from the repository root so it discovers the project config and
the full `skills/` path.

## Ownership boundaries

- ECC supplies reusable engineering capabilities and workflows.
- OpenCode supplies the interactive harness and native tool permission model.
- CAYU owns durable operational execution, tasks, workers, leases, workflows,
  and recovery. ECC orchestration must not create a competing durable engine.
- SCC owns institutional governance, authorization, budgets, audit, and
  acceptance. ECC memory/learning assets may propose or retain technical
  knowledge, but cannot independently change SCC policy or authorize work.

## Security

Availability is not blanket authorization. Review OpenCode native permission
rules before granting shell, write, network, MCP, or external-service access.
ECC hooks provide automation and advisory checks; they are not a security
boundary. Credentials must remain outside Git.

## Updating ECC

Update only through a reviewed submodule pointer change. Record the new
upstream commit, inspect release notes and changed capabilities, rerun the
installer, rebuild the OpenCode plugin, and execute repository tests. Do not
track upstream `main` implicitly at runtime.
