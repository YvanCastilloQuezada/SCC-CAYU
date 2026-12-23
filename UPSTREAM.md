# Upstream reference: Cayu 0.28.0

- Upstream repository: https://github.com/cayu-dev/cayu
- Immutable release tag: https://github.com/cayu-dev/cayu/tree/v0.28.0
- Release notes: https://github.com/cayu-dev/cayu/releases/tag/v0.28.0
- Official scaffold implementation: `src/cayu/cli/scaffold.py`
- Preset and capability contract: `src/cayu/cli/scaffold_plan.py`
- Official application convention: `src/cayu/cli/scaffold_convention.py`

The bootstrap uses:
```bash
uvx --from "cayu==0.28.0" cayu new SCC-CAYU-APP --dir . --preset agent --provider neutral --ci none
```

The agent preset is selected because this repository defines CAYU as the general operational core, not a coding-only project. The upstream 0.28.0 catalog marks the agent preset as including native approvals, artifacts, evals, human input, knowledge, memory, observability, recovery, tasks, and the team web application. It supports Docker execution as an option, but no execution backend is enabled in the initial scaffold.

We intentionally start with provider=neutral. This gives a reproducible, credential-free app composition and test seam; it does not enable live inference. A specific provider and model must be selected deliberately.

## 0.28.0 upgrade notes

The release notes state storage remains at revision 169, compatibility floor 161, and no storage migration is required for 0.27.0 -> 0.28.0. The built-in ModelCompactor and PromptCacheCompactor advanced execution-profile material from version 3 to 4. Existing sessions using those compactors require execution-profile adoption or a new session. This project is a clean deployment and does not import old sessions.
