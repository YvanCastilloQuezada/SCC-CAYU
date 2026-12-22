#!/usr/bin/env python3
"""Read-only local inventory scanner for AGENT-COMPONENTS-LAB.

It discovers likely component directories and Git repositories. It does not
clone, install, execute project code, move, modify, or delete component files.
"""
from __future__ import annotations
import argparse, datetime as dt, json, os, subprocess
from pathlib import Path

ROOT = Path("/home/arki/AGENT-COMPONENTS-LAB")
ALIASES = {
 "kallam agentruntime":["kallam","kallam-agentruntime","agent-runtime"],
 "forge orchestrator":["forge","forge-orchestrator"],
 "ruflo":["ruflo"],
 "animus forge":["animus-forge","animus_forge"],
 "agentmesh ai":["agentmesh","agentmesh-ai"],
 "agentbench core":["agentbench-core"],
 "agentbench":["agentbench"],
 "coder eval":["coder-eval","coder_eval"],
 "toolbrain":["toolbrain"],
 "tigerless agent memory":["tigerless","tigerless-agent-memory"],
 "claude-mem":["claude-mem","claude_mem"],
 "tencentdb agent memory":["tencentdb","tencentdb-agent-memory"],
 "hindsight":["hindsight"],
 "memanto":["memanto"],
 "mem0":["mem0"],
 "openviking":["openviking","open-viking"],
 "superpowers":["superpowers"],
 "skillspector":["skillspector","skill-spector"],
 "beads":["beads"],
 "agent browser":["agent-browser","agent_browser"],
 "agentshield":["agentshield","agent-shield"],
 "langfuse":["langfuse"],
 "tracebrain":["tracebrain","trace-brain"],
}
SKIP = {".git",".venv","venv","node_modules",".cache","__pycache__",".tox","dist","build","target",".local","snap"}

def git(path, *args):
    try:
        p=subprocess.run(["git","-C",str(path),*args],capture_output=True,text=True,timeout=8)
        return p.stdout.strip() if p.returncode == 0 else None
    except (OSError,subprocess.TimeoutExpired):
        return None

def repo_root(path):
    dot=path/".git"
    if dot.is_dir() or dot.is_file():
        return path
    return None

def inspect(path):
    top=repo_root(path) or path
    if not top.is_dir():
        return None
    is_git = repo_root(top) is not None
    remotes=git(top,"remote","-v") or "" if is_git else ""
    status=git(top,"status","--porcelain") if is_git else None
    return {
      "path":str(top.resolve()),
      "is_git_repository":is_git,
      "remote_v":remotes.splitlines(),
      "branch":git(top,"branch","--show-current") if is_git else None,
      "commit":git(top,"rev-parse","HEAD") if is_git else None,
      "worktree_status":("CLEAN" if status == "" else "MODIFIED_OR_UNTRACKED") if status is not None else "NOT_A_GIT_REPOSITORY",
      "markers":[n for n in ("README.md","pyproject.toml","package.json","Cargo.toml","go.mod","requirements.txt","SKILL.md") if (top/n).exists()]
    }

def walk_limited(base, max_depth):
    base=base.expanduser()
    if not base.is_dir():
        return
    base_depth=len(base.parts)
    for current, dirs, files in os.walk(base, followlinks=False):
        p=Path(current)
        depth=len(p.parts)-base_depth
        dirs[:] = [d for d in dirs if d not in SKIP and not (p/d).is_symlink()]
        if depth > max_depth:
            dirs[:] = []
            continue
        if ".git" in dirs or (p/".git").is_file():
            yield p
            dirs[:] = []
        elif p.name.lower() in {a for vals in ALIASES.values() for a in vals}:
            yield p

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",default=str(ROOT))
    ap.add_argument("--scan-root",action="append",default=[])
    ap.add_argument("--max-depth",type=int,default=5)
    args=ap.parse_args()
    canonical=Path(args.root).expanduser()
    home=Path.home()
    roots=args.scan_root or [str(canonical),str(home/"Descargas"),str(home/"Downloads"),
        str(home/"repos"),str(home/"src"),str(home/"projects"),str(home/"ARE-CLONES"),str(home/"SCC")]
    found={}
    for base in roots:
        for p in walk_limited(Path(base),args.max_depth):
            key=str(p.resolve())
            info=inspect(p)
            if info:
                found[key]=info
    matches=[]
    for product, aliases in ALIASES.items():
        candidates=[]
        for info in found.values():
            folder=Path(info["path"]).name.lower()
            if folder in aliases or any(alias in " ".join(info["remote_v"]).lower() for alias in aliases):
                candidates.append(info)
        matches.append({"component":product,"matches":candidates,"status":"FOUND" if candidates else "NOT_FOUND"})
    stamp=dt.datetime.now().astimezone().isoformat(timespec="seconds")
    report={"schema_version":"1.0.0","generated_at":stamp,"canonical_root":str(canonical),
      "scan_roots":[str(Path(x).expanduser()) for x in roots],"max_depth":args.max_depth,
      "read_only":True,"repositories_discovered":list(found.values()),"component_matches":matches,
      "warnings":["Name matches are candidates, not proof of identity.","No component code was executed.",
      "No files were moved, copied, installed, modified or deleted."]}
    out=canonical/"reports"/"discovery"
    out.mkdir(parents=True,exist_ok=True)
    stem=dt.datetime.now().strftime("LOCAL-INVENTORY-%Y%m%d-%H%M%S")
    (out/(stem+".json")).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\\n",encoding="utf-8")
    lines=["# Resultado de descubrimiento local", "",f"- Fecha: {stamp}",f"- Raíz canónica: `{canonical}`",
      f"- Repositorios Git detectados: {len(found)}","", "## Coincidencias por componente",""]
    for item in matches:
        lines.append(f"### {item['component']} — {item['status']}")
        for m in item["matches"]:
            lines.append(f"- Ruta: `{m['path']}`; rama: `{m['branch']}`; commit: `{m['commit']}`; estado: {m['worktree_status']}")
            for remote in m["remote_v"]: lines.append(f"  - {remote}")
        if not item["matches"]: lines.append("- No localizado en las raíces examinadas.")
        lines.append("")
    lines += ["## Seguridad","", "- Escaneo de solo lectura respecto a los componentes.",
      "- No se ejecutó código de los proyectos.", "- No se movió ni eliminó ningún archivo."]
    (out/(stem+".md")).write_text("\\n".join(lines)+"\\n",encoding="utf-8")
    print(json.dumps({"json":str(out/(stem+".json")),"markdown":str(out/(stem+".md")),
      "repositories_discovered":len(found),"components":len(matches)},ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
