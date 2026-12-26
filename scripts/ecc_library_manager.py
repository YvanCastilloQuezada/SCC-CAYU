#!/usr/bin/env python3
"""Safe ECC library synchronizer and capability inventory generator.

The upstream submodule is the immutable source of truth. Existing destination
files are never silently overwritten. Files not previously managed by this
installer cause a hard conflict; previously managed files changed locally
also cause a hard conflict. Review and reconcile them manually before rerun.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SURFACES = (
    ("skills", "skills"),
    (".agents/skills", ".agents/skills"),
    (".opencode", ".opencode"),
)

CATEGORIES = {
    "agents": (".opencode/prompts/agents/",),
    "skills": ("skills/", ".agents/skills/"),
    "commands": (".opencode/commands/",),
    "rules_instructions": (".opencode/instructions/", "AGENTS.md", "CLAUDE.md"),
    "hooks_plugins": (".opencode/plugins/",),
    "custom_tools": (".opencode/tools/",),
    "memory_learning": ("memory-vault", "memory/"),
    "planning_orchestration": ("plan-canvas", "orchestrat", "workflow"),
    "security_audit": ("agentshield", "security", "audit"),
}

def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def load_manifest(path: Path) -> dict:
    if not path.exists():
        return {"schema_version": 1, "managed_files": {}}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if value.get("schema_version") != 1 or not isinstance(value.get("managed_files"), dict):
            raise ValueError("unsupported manifest schema")
        return value
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise RuntimeError(f"Cannot read managed-file manifest {path}: {exc}") from exc

def inventory(ecc: Path) -> dict:
    files = [p for p in ecc.rglob("*") if p.is_file() and ".git" not in p.parts]
    counts = Counter()
    examples = {}
    for path in files:
        rel = path.relative_to(ecc).as_posix()
        matched = False
        for category, needles in CATEGORIES.items():
            if any(needle.lower() in rel.lower() for needle in needles):
                counts[category] += 1
                examples.setdefault(category, [])
                if len(examples[category]) < 12:
                    examples[category].append(rel)
                matched = True
        if not matched:
            counts["other_source_assets"] += 1
    skill_defs = [p for p in files if p.name == "SKILL.md"]
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": {
            "repository": "https://github.com/affaan-m/ECC",
            "commit": git_head(ecc),
            "package_version": package_version(ecc),
        },
        "scope": {
            "tracked_file_count_in_worktree": len(files),
            "skill_definition_count": len(skill_defs),
            "categories_are_overlapping": True,
            "note": "Counts classify paths by location/name; they are not counts of independently executable components.",
        },
        "category_file_counts": dict(sorted(counts.items())),
        "sample_paths": examples,
        "activation_policy": {
            "default": "catalog_only",
            "hooks_plugins_tools_commands_agents": "review_before_activation",
            "security_boundary": "OpenCode native permissions plus SCC authorization",
            "scc_authority": "SCC retains institutional approval, budget, audit and acceptance authority",
            "cayu_authority": "CAYU retains durable task/workflow/worker/lease/recovery execution for Motor 1",
        },
    }

def git_head(ecc: Path) -> str:
    import subprocess
    result = subprocess.run(["git", "-C", str(ecc), "rev-parse", "HEAD"], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else "unknown"

def package_version(ecc: Path) -> str:
    path = ecc / ".opencode" / "package.json"
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("version", "unknown")
    except (OSError, json.JSONDecodeError):
        return "unknown"

def plan_surface(root: Path, ecc: Path, source_rel: str, target_rel: str, old: dict, new: dict) -> tuple[list[tuple[Path, Path, str]], list[str]]:
    source = ecc / source_rel
    operations = []
    conflicts = []
    if not source.is_dir():
        return operations, conflicts
    for src in sorted(p for p in source.rglob("*") if p.is_file()):
        rel_inside = src.relative_to(source).as_posix()
        rel_target = (Path(target_rel) / rel_inside).as_posix()
        dst = root / rel_target
        src_hash = digest(src)
        if dst.exists():
            if not dst.is_file():
                conflicts.append(f"{rel_target}: destination exists but is not a regular file")
                continue
            dst_hash = digest(dst)
            if dst_hash == src_hash:
                new[rel_target] = src_hash
                continue
            previous_hash = old.get(rel_target)
            if previous_hash is None:
                conflicts.append(f"{rel_target}: destination exists but is not managed by ECC installer")
                continue
            if dst_hash != previous_hash:
                conflicts.append(f"{rel_target}: locally modified since previous ECC synchronization")
                continue
        operations.append((src, dst, src_hash))
        new[rel_target] = src_hash
    return operations, conflicts

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("inventory", "install"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.root.resolve()
    ecc = root / "vendor" / "ECC"
    if not (ecc / ".opencode" / "opencode.json").is_file():
        parser.error(f"ECC submodule is not initialized at {ecc}")
    report = inventory(ecc)
    report_dir = root / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "ecc-capability-inventory.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Inventory: {report_path}")
    print(f"ECC commit: {report['source']['commit']}")
    print(f"Skill definitions: {report['scope']['skill_definition_count']}")
    print(f"Files classified: {sum(report['category_file_counts'].values())}")
    if args.command == "inventory":
        return 0

    manifest_path = root / ".ecc-managed-files.json"
    old = load_manifest(manifest_path)["managed_files"]
    new = {}
    operations = []
    conflicts = []
    for source_rel, target_rel in SURFACES:
        planned, found = plan_surface(root, ecc, source_rel, target_rel, old, new)
        operations.extend(planned)
        conflicts.extend(found)
    if conflicts:
        print("CONFLICTS — synchronization aborted before copying any files:")
        for conflict in conflicts:
            print(f" - {conflict}")
        print("Resolve each conflict deliberately, then rerun the installer.")
        return 2
    for src, dst, src_hash in operations:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    total_copied = len(operations)
    manifest = {
        "schema_version": 1,
        "source_commit": report["source"]["commit"],
        "managed_files": dict(sorted(new.items())),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Files copied/updated: {total_copied}")
    print(f"Files managed: {len(new)}")
    print("ECC capability catalog synchronized; no hooks or permissions were enabled.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
