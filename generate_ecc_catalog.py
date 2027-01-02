import os
import re
from pathlib import Path

ECC_DIR = Path.home() / ".local" / "share" / "ecc-harness"
OUTPUT_FILE = Path.cwd() / "docs" / "ECC_CAPABILITIES_CATALOG.md"

def parse_frontmatter(content):
    match = re.search(r'^---\s*\n(.*?)\n---\s*\n(.*?)$', content, re.DOTALL | re.MULTILINE)
    if match:
        meta = match.group(1)
        body = match.group(2).strip()
        name_match = re.search(r'name:\s*(.+)', meta)
        desc_match = re.search(r'description:\s*(.+)', meta)
        name = name_match.group(1).strip().strip('"\'') if name_match else "Unknown"
        desc = desc_match.group(1).strip().strip('"\'') if desc_match else (body.split('\n')[0][:120] + "..." if body else "Sin descripción")
        return name, desc
    return None, None

catalog = [
    "# 📚 Catálogo de Capacidades: ECC (Everything Claude Code)",
    "",
    "**Propósito**: Este documento sirve como el **Menú de Capacidades** legible por humanos y procesable por CAYU.",
    "CAYU consulta este catálogo para descubrir qué herramientas están disponibles, su propósito y cómo invocarlas.",
    "",
    "## 📊 Resumen Ejecutivo",
    "- **Skills**: 330 flujos de trabajo reutilizables (cargados bajo demanda).",
    "- **Agents**: 72 subagentes especializados con alcance y herramientas limitadas.",
    "- **Commands**: 99 atajos de slash (`/`) para compatibilidad y acceso rápido.",
    "- **Hooks**: 5 automatizaciones reactivas (ej. validación pre-ejecución).",
    "",
    "## 📋 Catálogo Detallado de Capacidades",
    "",
    "| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |",
    "|--------|------|-------------------------|------------------------------------|"
]

# 1. Parsear Skills
skills_path = ECC_DIR / "skills"
if skills_path.exists():
    catalog.append("\n### 🧠 Skills (Flujos de Trabajo Principales)")
    catalog.append("| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |")
    catalog.append("|--------|------|-------------------------|------------------------------------|")
    for skill_dir in sorted(skills_path.iterdir()):
        if skill_dir.is_dir():
            skill_file = skill_dir / "SKILL.md"
            if skill_file.exists():
                content = skill_file.read_text(encoding='utf-8')
                name, desc = parse_frontmatter(content)
                if name:
                    safe_desc = desc.replace('|', '\\|').replace('\n', ' ')[:150]
                    catalog.append(f"| `{name}` | Skill | {safe_desc} | CAYU puede invocar esta skill directamente por nombre o sugerirla según el contexto de la tarea. |")

# 2. Parsear Agents (Muestra de los 72)
agents_path = ECC_DIR / "agents"
if agents_path.exists():
    catalog.append("\n### 🤖 Agents (Subagentes Especializados - Muestra)")
    catalog.append("| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |")
    catalog.append("|--------|------|-------------------------|------------------------------------|")
    count = 0
    for agent_file in sorted(agents_path.glob("*.md")):
        if count >= 15: 
            catalog.append(f"| *(... y {72 - count} agentes más)* | Agent | Ver directorio `agents/` para la lista completa. | Delegar explícitamente: 'Usa el agente {agent_file.stem} para...' |")
            break
        content = agent_file.read_text(encoding='utf-8')
        name, desc = parse_frontmatter(content)
        if name:
            safe_desc = desc.replace('|', '\\|').replace('\n', ' ')[:150]
            catalog.append(f"| `{name}` | Agent | {safe_desc} | Delegar tarea específica vía prompt: 'Asigna esto al agente {name}'. |")
        count += 1

# 3. Parsear Commands (Muestra de los 99)
commands_path = ECC_DIR / "commands"
if commands_path.exists():
    catalog.append("\n### ⌨️ Commands (Atajos Slash - Muestra)")
    catalog.append("| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |")
    catalog.append("|--------|------|-------------------------|------------------------------------|")
    count = 0
    for cmd_file in sorted(commands_path.glob("*.md")):
        if count >= 15:
            catalog.append(f"| *(... y {99 - count} comandos más)* | Command | Ver directorio `commands/`. | Escribir `/nombre-comando` en la interfaz. |")
            break
        content = cmd_file.read_text(encoding='utf-8')
        name, desc = parse_frontmatter(content)
        if name:
            cmd_name = name.replace(' ', '-').lower().replace('/', '')
            safe_desc = desc.replace('|', '\\|').replace('\n', ' ')[:150]
            catalog.append(f"| `/{cmd_name}` | Command | {safe_desc} | Invocar directamente como comando slash: `/{cmd_name}`. |")
        count += 1

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
OUTPUT_FILE.write_text("\n".join(catalog), encoding='utf-8')
print(f"✅ Catálogo generado exitosamente en: {OUTPUT_FILE}")
print(f"📊 Total de líneas generadas: {len(catalog)}")
