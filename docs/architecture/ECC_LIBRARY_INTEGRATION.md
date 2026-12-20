# ECC library integration

## Decision

ECC is retained as an upstream Git submodule at `vendor/ECC`, pinned to commit
`794513ac4b188d2bca645a9e44e258c89c8ba92e` (ECC v2.2.3). The upstream MIT
license and original directory structure remain intact.

The installation target is this repository's OpenCode harness. The bootstrap
script synchronizes:

- the complete ECC OpenCode payload from `vendor/ECC/.opencode/` into
  `.opencode/`: agents, commands, plugins, tools, prompts, instructions,
  configuration, build metadata and supporting files;
- the complete shared skill collection from `vendor/ECC/.agents/skills/`
  into `.agents/skills/`, rather than only the curated default skill list.

Other harness adapters (`.claude`, `.codex`, `.cursor`, `.gemini`, etc.)
remain available in the upstream submodule for reference, but are not copied
into OpenCode's active configuration.

## Install / refresh

From the repository root:

```bash
bash scripts/install-ecc-opencode.sh
```

This initializes the pinned submodule and synchronizes its complete OpenCode
payload and shared skills. Re-run it after intentionally updating the ECC
submodule pin.

Build the plugin:

```bash
cd .opencode
npm install
npm run build
```

Start OpenCode from the repository root so it discovers the project-level
configuration and skill paths.

## Safety boundary

"Installed" means the complete compatible library is present and discoverable.
It does not mean every action is automatically trusted. Review OpenCode native
permission rules before granting shell, write, network, MCP, or external-service
access. ECC's hooks provide automation and advisory checks; they are not a
security boundary and cannot replace OpenCode's native permission enforcement.

Do not enable auto-approval or broad host access merely to make every tool
available. Credentials must remain outside Git and be supplied through the
approved runtime environment.

## Updating ECC

Update only through a reviewed submodule pointer change. Record the new
upstream commit, review release notes and breaking changes, rerun the
installation script, build the OpenCode plugin, and execute repository tests.
Do not track upstream `main` implicitly at runtime.
