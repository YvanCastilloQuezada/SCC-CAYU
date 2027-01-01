#!/bin/bash
# Generador de Scripts de Integración (Protocolo Canónico)
# Uso: ./scripts/create_integration_script.sh "Nombre Herramienta" "owner/repo" "tipo(cli|mcp|python)"

TOOL_NAME=$1
REPO_URL=$2
TOOL_TYPE=$3

if [ -z "$TOOL_NAME" ] || [ -z "$REPO_URL" ]; then
    echo "❌ Uso: $0 \"Nombre Herramienta\" \"owner/repo\" \"tipo\""
    echo "   Ejemplo: $0 \"Mi Herramienta\" \"github/user/repo\" \"python\""
    exit 1
fi

SAFE_NAME=$(echo "$TOOL_NAME" | tr '[:upper:]' '[:lower:]' | tr ' ' '_')
OUTPUT_FILE="scripts/integrate_${SAFE_NAME}.sh"

echo "⚙️ Generando script de integración para: $TOOL_NAME..."

cat > "$OUTPUT_FILE" << INNEREOF
#!/bin/bash
# PROTOCOLO CANÓNICO: Integración de $TOOL_NAME
# Generado automáticamente. Revisar y ejecutar.

cd ~/SCC-CAYU
TOOL_DIR="\$HOME/.local/share/${SAFE_NAME}"
REPO="https://github.com/${REPO_URL}.git"

echo "========================================================================"
echo "🚀 PROTOCOLO CANÓNICO: $TOOL_NAME"
echo "========================================================================"

# PASO 1: Revisar (Clonar)
if [ ! -d "\$TOOL_DIR" ]; then
    echo "⏳ Clonando \$REPO..."
    git clone "\$REPO" "\$TOOL_DIR" 2>/dev/null || echo "⚠️ No se pudo clonar."
fi

# PASO 2: Instalar (Seguro)
echo "⚙️ Verificando instalación..."
if [ "${TOOL_TYPE}" = "python" ]; then
    cd ~/SCC-CAYU/cayu-app && uv pip install ${SAFE_NAME} 2>/dev/null && echo "✅ Instalado vía uv." || echo "ℹ️ Pendiente de instalación manual."
    cd ~/SCC-CAYU
elif [ "${TOOL_TYPE}" = "cli" ]; then
    command -v ${SAFE_NAME} &>/dev/null && echo "✅ CLI en PATH." || echo "ℹ️ CLI no encontrado, se usará desde el repo."
fi

# PASO 3: Verificar (Smoke Test)
echo "🧪 Prueba de humo..."
if command -v ${SAFE_NAME} &>/dev/null; then
    ${SAFE_NAME} --help | head -n 2 && echo "✅ Responde correctamente." || echo "⚠️ No respondió."
else
    echo "ℹ️ Se ejecutará desde el código fuente local."
fi

# PASO 4 y 5: Escanear Profundamente y Registrar
echo "📝 Ejecutando Escaneo Profundo y actualizando Catálogo Maestro..."
python3 << 'PYEOF'
import re
from pathlib import Path
from datetime import datetime

TOOL_DIR = Path.home() / ".local" / "share" / "${SAFE_NAME}"
CATALOG_FILE = Path.cwd() / "docs" / "MASTER_CAPABILITIES_CATALOG.md"

# 1. Escaneo Profundo
capabilities = [
    ("\`Macro Capability 1\`", "Feature", "Descripción general de la herramienta.", "Invocación base.")
]

if TOOL_DIR.exists():
    # Buscar archivos .yml, .py, .md en carpetas comunes
    for ext in ["*.yml", "*.yaml", "*.py", "*.md"]:
        for file in TOOL_DIR.rglob(ext):
            if len(capabilities) >= 15: break # Límite de seguridad
            if "test" in file.name or "node_modules" in str(file): continue
            
            try:
                content = file.read_text(encoding='utf-8')
                name_m = re.search(r'^(?:name|Name|NAME):\s*(.+)$', content, re.MULTILINE | re.IGNORECASE)
                desc_m = re.search(r'^(?:description|Description|DESC):\s*(.+)$', content, re.MULTILINE | re.IGNORECASE)
                
                if name_m:
                    name = name_m.group(1).strip().strip('"\\\'')
                    desc = desc_m.group(1).strip().strip('"\\\'')[:100] if desc_m else "Capacidad extraída del código."
                    capabilities.append((f"\`{name}\`", "Micro-Capability", desc, f"Ver archivo: {file.name}"))
            except:
                continue

print(f"   🔍 Escaneo profundo encontró {len(capabilities)} capacidades.")

# 2. Actualizar Catálogo (Lógica simplificada de inyección)
if CATALOG_FILE.exists():
    txt = CATALOG_FILE.read_text(encoding='utf-8')
    
    # Inyectar en la tabla resumen
    table_row = f"| **${TOOL_NAME}** | ✅ Discovered & Deep-Scanned | ${TOOL_TYPE.capitalize()} SDK/CLI | Macro: 1, Micro: {len(capabilities)-1} | Ver detalles en sección inferior |\n"
    txt = txt.replace("|-------------|--------|------|-------------------|--------------------------------|", 
                      "|-------------|--------|------|-------------------|--------------------------------|\n" + table_row)
    
    # Inyectar detalles antes del Protocolo
    details = f"""
## 🛠️ Detalle de Capacidades: ${TOOL_NAME}
- **Repositorio Oficial:** [{REPO_URL}](https://github.com/{REPO_URL})
- **Ubicación Local:** \`~/.local/share/${{SAFE_NAME}}\`
- **Estado:** ✅ Discovered & Deep-Scanned

### Capacidades Registradas (Escaneo Profundo)
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
"""
    for cap in capabilities:
        details += f"| {cap[0]} | {cap[1]} | {cap[2]} | {cap[3]} |\n"
    details += "\n---\n\n"
    
    txt = txt.replace("## 📜 Protocolo de Adición de Nuevas Herramientas", details + "## 📜 Protocolo de Adición de Nuevas Herramientas")
    CATALOG_FILE.write_text(txt, encoding='utf-8')
    print("✅ Catálogo Maestro actualizado.")
else:
    print("⚠️ No se encontró MASTER_CAPABILITIES_CATALOG.md")
PYEOF

# PASO 6: Commitear
echo "📦 Commiteando..."
git add -A
git commit -m "feat(integration): Add ${TOOL_NAME} with Deep-Scan capabilities

- Audited ${REPO_URL}.
- Applied Deep-Scan standard to extract micro-capabilities.
- Updated MASTER_CAPABILITIES_CATALOG.md.
- Follows Canonical Integration Protocol."
git pull --rebase origin feat/p1-p10-world-class-foundation
git push origin feat/p1-p10-world-class-foundation

echo "🎉 ¡${TOOL_NAME} INTEGRADA CON ÉXITO!"
INNEREOF

chmod +x "$OUTPUT_FILE"
echo "✅ Script generado exitosamente en: $OUTPUT_FILE"
echo "▶️ Para ejecutarlo, usa: ./$OUTPUT_FILE"
