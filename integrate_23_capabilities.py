#!/usr/bin/env python3
"""
Orquestador de integración de las 23 capacidades de OpenCode en SCC-CAYU.
NO instala nada. NO modifica CAYU. NO crea registries paralelos.
Genera:
  - Un informe de clasificación por mecanismo de conexión.
  - Un borrador de entradas para opencode.json (MCP/plugins).
  - Una lista de tareas PENDIENTES que requieren verificación humana/runtime.

Uso:
    cd /home/arki/SCC-CAYU
    python3 integrate_23_capabilities.py
"""

import json
import re
import sys
from pathlib import Path

REPO = Path.cwd()
MATRIX = REPO / "docs/OPENCODE-23-CAPABILITIES-CONNECTION-MATRIX.md"
PLAN = REPO / "docs/OPENCODE-23-CAPABILITIES-INTEGRATION-PLAN.md"
OPENCODE_CFG = Path.home() / ".config/opencode/opencode.json"
OUT_REPORT = REPO / "docs/OPENCODE-23-CAPABILITIES-INTEGRATION-REPORT.md"
OUT_DRAFT = REPO / "docs/opencode-23-draft-config.json"

# Clasificación por mecanismo según la matriz (extraída de tu salida previa)
MECHANISM_HINTS = {
    "mcp": ["mcp", "MCP", "servidor MCP", "stdio", "remoto"],
    "plugin": ["plugin", "Plugin"],
    "cli": ["CLI", "binario", "shell", "comando"],
    "sdk": ["SDK", "API", "HTTP", "FastAPI"],
    "skill": ["skill", "Skill", "SKILL.md"],
    "harness": ["harness", "evaluación", "eval"],
    "ambiguous": ["homónimo", "identidad", "pendiente de identificar", "no demostrada"],
}

# Capacidades con mecanismo ya identificado en tu salida (para no re-clasificar a ciegas)
KNOWN_MECHANISMS = {
    "Mem0": "mcp",
    "Memanto": "mcp",
    "Hindsight": "mcp",
    "Ruflo": "mcp",
    "AgentMesh AI": "mcp",
    "TencentDB Agent Memory": "mcp",
    "OpenViking": "plugin+mcp",
    "Superpowers": "plugin",
    "SkillSpector": "cli+local_tools",
    "AgentShield": "cli+mcp",
    "Agent Browser": "cli+mcp",
    "Beads": "cli",
    "Animus Forge": "cli+sdk",
    "Forge Orchestrator": "cli",
    "ToolBrain": "sdk",
    "TraceBrain": "sdk",
    "Kallam AgentRuntime": "sdk",
    "Coder Eval": "harness",
    "AgentBench": "ambiguous",
    "AgentBench Core": "ambiguous",
    "Claude-mem": "plugin_or_mcp",
    "Langfuse": "sdk+mcp",
    "ECC (Everything Claude Code)": "plugin",
}

def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""

def extract_capabilities(text: str):
    """Extrae bloques de capacidad de la matriz (## Capacidad o similar)."""
    caps = []
    current = None
    for line in text.splitlines():
        if re.match(r"^#{2,4}\s+.*", line):
            name = re.sub(r"^#{2,4}\s+", "", line).strip()
            if name and len(name) < 80:
                current = {"name": name, "fields": {}}
                caps.append(current)
        elif current and ":" in line:
            k, v = line.split(":", 1)
            k = k.strip().lstrip("-* ").strip()
            if k and len(k) < 40:
                current["fields"][k] = v.strip()
    return caps

def classify(name: str, fields: dict) -> str:
    if name in KNOWN_MECHANISMS:
        return KNOWN_MECHANISMS[name]
    blob = " ".join(fields.values()).lower()
    for mech, hints in MECHANISM_HINTS.items():
        if any(h.lower() in blob for h in hints):
            return mech
    return "unknown"

def draft_opencode_entry(name: str, mech: str) -> dict:
    """Genera una entrada BORRADOR para opencode.json. El usuario debe completar URL/comando."""
    if mech == "mcp":
        return {
            "type": "local",  # o "remote"; el usuario debe corregir
            "command": ["<PENDIENTE: comando MCP de " + name + ">"],
            "enabled": False,  # deshabilitado hasta verificar
        }
    if mech.startswith("plugin"):
        return {"plugin": ["<PENDIENTE: paquete npm o ruta local de " + name + ">"]}
    return {"_pendiente": f"mecanismo={mech}; requiere verificación manual"}

def main():
    matrix_txt = read(MATRIX)
    plan_txt = read(PLAN)

    if not matrix_txt:
        print(f"ERROR: no existe {MATRIX}")
        sys.exit(1)

    caps = extract_capabilities(matrix_txt)
    print(f"Capacidades extraídas de la matriz: {len(caps)}")

    report = ["# Informe de integración de las 23 capacidades de OpenCode", ""]
    report.append(f"Fuente: `{MATRIX.relative_to(REPO)}`")
    report.append("")
    report.append("| Capacidad | Mecanismo clasificado | Estado | Acción requerida |")
    report.append("|---|---|---|---|")

    draft_mcp = {}
    draft_plugins = []
    pendientes = []

    for cap in caps:
        name = cap["name"]
        fields = cap["fields"]
        mech = classify(name, fields)

        # Estado según campos de la matriz
        estado = fields.get("Estado", fields.get("Estado actual demostrable", ""))
        if not estado:
            estado = "no declarado en matriz"

        # Acción requerida
        if mech == "ambiguous":
            accion = "Resolver identidad upstream (repo/versión) antes de integrar"
            pendientes.append((name, "identidad ambigua"))
        elif mech == "harness":
            accion = "Dirección inversa: OpenCode → harness; no es capacidad interna"
            pendientes.append((name, "dirección inversa"))
        elif mech in ("mcp", "plugin+mcp", "plugin_or_mcp"):
            accion = "Registrar en opencode.json (mcp) y probar descubrimiento/invocación"
            entry = draft_opencode_entry(name, "mcp")
            draft_mcp[name.lower().replace(" ", "-")] = entry
            pendientes.append((name, "verificar runtime MCP"))
        elif mech == "plugin":
            accion = "Verificar carga del plugin en opencode.json o .opencode/plugins/"
            draft_plugins.append(f"<PENDIENTE: {name}>")
            pendientes.append((name, "verificar carga plugin"))
        elif mech in ("cli", "cli+mcp", "cli+sdk", "cli+local_tools"):
            accion = "Verificar binario invocable y registrar comando/herramienta si aplica"
            pendientes.append((name, "verificar CLI y registro"))
        elif mech == "sdk":
            accion = "Evaluar adaptador o invocación controlada; no es MCP/plugin nativo"
            pendientes.append((name, "evaluar SDK/API"))
        elif mech == "skill":
            accion = "Verificar SKILL.md en .opencode/skills/ o ~/.config/opencode/skills/"
            pendientes.append((name, "verificar skill discovery"))
        else:
            accion = "Revisar manualmente; mecanismo no clasificado"
            pendientes.append((name, "clasificación manual"))

        report.append(f"| {name} | {mech} | {estado[:80]} | {accion} |")

    report.append("")
    report.append("## Borrador de configuración MCP (NO aplicar sin verificar)")
    report.append("```json")
    report.append(json.dumps({"mcp": draft_mcp}, indent=2, ensure_ascii=False))
    report.append("```")
    report.append("")
    report.append("## Plugins pendientes de verificar")
    for p in draft_plugins:
        report.append(f"- {p}")
    report.append("")
    report.append("## Tareas PENDIENTES (requieren verificación humana/runtime)")
    for name, reason in pendientes:
        report.append(f"- **{name}**: {reason}")
    report.append("")
    report.append("## Reglas que este script respeta")
    report.append("- No instala paquetes ni servicios.")
    report.append("- No modifica CAYU 0.28.0 ni crea handlers paralelos.")
    report.append("- No declara integración sin prueba de runtime.")
    report.append("- Las entradas MCP se generan con `enabled: false` hasta verificación.")

    OUT_REPORT.write_text("\n".join(report), encoding="utf-8")
    OUT_DRAFT.write_text(json.dumps({"mcp_draft": draft_mcp, "plugins_draft": draft_plugins}, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Informe escrito en: {OUT_REPORT.relative_to(REPO)}")
    print(f"Borrador de config en: {OUT_DRAFT.relative_to(REPO)}")
    print(f"Capacidades clasificadas: {len(caps)}")
    print(f"Pendientes de verificación: {len(pendientes)}")
    print("\nResumen por mecanismo:")
    from collections import Counter
    print(Counter(classify(c["name"], c["fields"]) for c in caps))

if __name__ == "__main__":
    main()
