#!/usr/bin/env python3
"""
Generador de esqueletos de integración de capacidades en CAYU 0.28.0.
NO integra nada. NO modifica CAYU. NO instala nada.
Genera un archivo Python con esqueletos de Tool/McpServerSpec para que
tú o un agente de codificación completéis la lógica real.

Uso:
    cd /home/arki/SCC-CAYU
    python3 generate_cayu_capability_skeletons.py
"""

import re
import sys
from pathlib import Path

REPO = Path.cwd()
MATRIX = REPO / "docs/OPENCODE-23-CAPABILITIES-CONNECTION-MATRIX.md"
OUT = REPO / "cayu-app/integrations/generated_capabilities.py"

# Clasificación por mecanismo (basada en tu matriz y salida previa)
MECHANISM = {
    "Mem0": "mcp",
    "Memanto": "mcp",
    "Hindsight": "mcp",
    "Ruflo": "mcp",
    "AgentMesh AI": "mcp",
    "TencentDB Agent Memory": "mcp",
    "OpenViking": "mcp",
    "Superpowers": "plugin",
    "SkillSpector": "cli",
    "AgentShield": "cli",
    "Agent Browser": "cli",
    "Beads": "cli",
    "Animus Forge": "cli",
    "Forge Orchestrator": "cli",
    "ToolBrain": "sdk",
    "TraceBrain": "sdk",
    "Kallam AgentRuntime": "sdk",
    "Coder Eval": "harness",
    "AgentBench": "ambiguous",
    "AgentBench Core": "ambiguous",
    "Claude-mem": "mcp",
    "Langfuse": "mcp",
    "ECC (Everything Claude Code)": "plugin",
}

def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""

def extract_names(text: str):
    names = set()
    for m in re.finditer(r"^#{2,4}\s+(.+)$", text, re.MULTILINE):
        n = m.group(1).strip()
        if n and len(n) < 80:
            names.add(n)
    return names

def generate():
    matrix_txt = read(MATRIX)
    if not matrix_txt:
        print(f"ERROR: no existe {MATRIX}")
        sys.exit(1)

    names = extract_names(matrix_txt)
    # También incluir nombres conocidos aunque no estén como heading
    all_names = sorted(set(names) | set(MECHANISM.keys()))

    lines = [
        '"""',
        'ESQUELETOS GENERADOS AUTOMÁTICAMENTE — NO INTEGRACIÓN REAL.',
        '',
        'Este archivo contiene esqueletos de Tool/McpServerSpec para CAYU 0.28.0.',
        'Cada esqueleto tiene marcadores <PENDIENTE> que debes completar.',
        'NO importes este archivo en producción hasta completar y probar cada uno.',
        '',
        'Generado por: generate_cayu_capability_skeletons.py',
        'Fuente: docs/OPENCODE-23-CAPABILITIES-CONNECTION-MATRIX.md',
        '"""',
        '',
        'from cayu import Tool, ToolContext, ToolEffect, ToolResult, ToolSpec',
        'from cayu.mcp import McpServerSpec',
        '',
        '# ============================================================',
        '# SECCIÓN 1: MCP — McpServerSpec (completar command/url)',
        '# ============================================================',
        'MCP_SERVERS = {',
    ]

    mcp_count = 0
    cli_count = 0
    blocked_count = 0

    for name in all_names:
        mech = MECHANISM.get(name, "unknown")
        key = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")

        if mech == "mcp":
            mcp_count += 1
            lines.append(f'    "{key}": McpServerSpec(')
            lines.append(f'        name="{name}",')
            lines.append(f'        connection_id="{key}",')
            lines.append(f'        transport="stdio",  # o "http" — <PENDIENTE verificar>')
            lines.append(f'        command=["<PENDIENTE: comando MCP de {name}>"],  # o url="..."')
            lines.append(f'    ),')
        elif mech == "cli":
            cli_count += 1
        elif mech in ("sdk", "ambiguous", "harness", "plugin"):
            blocked_count += 1

    lines.append('}')
    lines.append('')
    lines.append('# ============================================================')
    lines.append('# SECCIÓN 2: CLI — Clases Tool (completar run())')
    lines.append('# ============================================================')
    lines.append('')

    for name in all_names:
        mech = MECHANISM.get(name, "unknown")
        if mech != "cli":
            continue
        key = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        class_name = "".join(w.capitalize() for w in re.split(r"[^a-zA-Z0-9]+", name) if w) + "Tool"
        lines.append(f'class {class_name}(Tool):')
        lines.append(f'    """Esqueleto para {name}. Completar run()."""')
        lines.append(f'    spec = ToolSpec(')
        lines.append(f'        name="{key}",')
        lines.append(f'        description="<PENDIENTE: descripción de {name}>",')
        lines.append(f'        input_schema={{"type": "object", "properties": {{}}, "additionalProperties": False}},')
        lines.append(f'        effect=ToolEffect.EXTERNAL,  # <PENDIENTE: clasificar NONE/IDEMPOTENT/EXTERNAL')
        lines.append(f'    )')
        lines.append(f'    async def run(self, ctx: ToolContext, args: dict) -> ToolResult:')
        lines.append(f'        # <PENDIENTE: invocar el binario/CLI de {name}>')
        lines.append(f'        # Ejemplo: subprocess.run(["<binario>", ...])')
        lines.append(f'        raise NotImplementedError("Completar adaptador para {name}")')
        lines.append('')
        lines.append('')

    lines.append('# ============================================================')
    lines.append('# SECCIÓN 3: BLOQUEADOS — requieren decisión manual')
    lines.append('# ============================================================')
    lines.append('#')
    for name in all_names:
        mech = MECHANISM.get(name, "unknown")
        if mech in ("sdk", "ambiguous", "harness", "plugin"):
            lines.append(f'# - {name}: mecanismo={mech}. Requiere adaptador manual o resolución de identidad.')
            if mech == "harness":
                lines.append('#   Dirección inversa: OpenCode -> harness, no es capacidad interna de CAYU.')
            elif mech == "ambiguous":
                lines.append('#   Identidad upstream ambigua. Resolver repo/versión antes de integrar.')
            elif mech == "sdk":
                lines.append('#   Sin MCP/plugin nativo. Evaluar adaptador Tool personalizado o descartar.')
            elif mech == "plugin":
                lines.append('#   Plugin OpenCode. Verificar si CAYU debe consumirlo vía MCP o si queda fuera.')

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")

    print(f"Esqueletos generados en: {OUT.relative_to(REPO)}")
    print(f"  MCP (McpServerSpec): {mcp_count}")
    print(f"  CLI (clases Tool):   {cli_count}")
    print(f"  Bloqueados:          {blocked_count}")
    print()
    print("IMPORTANTE: esto NO es integración. Cada esqueleto tiene <PENDIENTE>.")
    print("Revisa el archivo, completa los marcadores y prueba antes de importar.")

if __name__ == "__main__":
    generate()
