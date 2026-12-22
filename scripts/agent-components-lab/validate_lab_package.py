#!/usr/bin/env python3
"""Read-only consistency check for AGENT-COMPONENTS-LAB Git checkout."""
from pathlib import Path
import json, sys
ROOT=Path(__file__).resolve().parents[2]
errors=[]
def load(path):
    try: return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"{path.relative_to(ROOT)}: invalid JSON: {exc}")
        return {}
inv=load(ROOT/"docs/agent-components-lab/inventory.json")
manifest=load(ROOT/"agents/prompt-engineering-agent/prompt-manifest.json")
registry=load(ROOT/"docs/agent-components-lab/agent-registry.json")
queue=load(ROOT/"docs/agent-components-lab/execution-queue.json")
components=inv.get("components",[])
prompts=manifest.get("prompts",[])
ids=[x.get("id") for x in components]
pids=[x.get("component_id") for x in prompts]
if len(components)!=23: errors.append(f"expected 23 components, found {len(components)}")
if len(set(ids))!=len(ids): errors.append("duplicate component IDs in inventory")
if len(prompts)!=23: errors.append(f"expected 23 prompts, found {len(prompts)}")
if set(ids)!=set(pids): errors.append("prompt manifest IDs do not match inventory IDs")
for p in prompts:
    path=ROOT/"agents/prompt-engineering-agent"/p.get("path","")
    if not path.is_file(): errors.append(f"missing prompt file: {path}")
    if p.get("status") not in {"DRAFT","REVIEW_REQUIRED","READY","STALE","BLOCKED"}:
        errors.append(f"invalid prompt status for {p.get('component_id')}")
roles={x.get("id") for x in registry.get("agent_roles",[])}
required={"prompt-engineering-agent","component-evaluation-agent","evaluation-evidence-reviewer"}
if roles!=required: errors.append(f"agent roles mismatch: {sorted(roles)}")
if len(queue.get("items",[]))!=23: errors.append("execution queue must contain 23 entries")
if errors:
    print("PACKAGE_CHECK=FAIL")
    print("\\n".join("- "+e for e in errors))
    sys.exit(1)
print("PACKAGE_CHECK=PASS")
print(f"components={len(components)} prompts={len(prompts)} queued={len(queue['items'])} roles={len(roles)}")
print("NOTE=This validates repository package consistency only; it does not execute agents or evaluate source repositories.")
