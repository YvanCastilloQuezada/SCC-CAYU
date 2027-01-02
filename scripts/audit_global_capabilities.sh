#!/bin/bash
# SCRIPT DE AUDITORÍA GLOBAL: Descubre todas las herramientas y habilidades en el repositorio
# y las compara con el MASTER_CAPABILITIES_CATALOG.md

echo "========================================================================"
echo "🔍 INICIANDO AUDITORÍA GLOBAL DE CAPACIDADES DEL REPOSITORIO"
echo "🎯 Objetivo: Encontrar herramientas/módulos no documentados en el Catálogo"
echo "========================================================================"

CATALOG_FILE="docs/MASTER_CAPABILITIES_CATALOG.md"
REPORT_FILE="docs/GAP_ANALYSIS_REPORT.md"

if [ ! -f "$CATALOG_FILE" ]; then
    echo "❌ ERROR: No se encontró $CATALOG_FILE"
    exit 1
fi

echo "📊 Analizando el Catálogo Maestro actual..."
# Extraer nombres de herramientas ya catalogadas (las que están en negrita en la tabla)
CATALOGED_TOOLS=$(grep -oP '\*\*[A-Za-z0-9_\-\s]+\*\*' "$CATALOG_FILE" | tr -d '*' | sort -u)

echo "🔍 Escaneando el repositorio en busca de módulos, scripts y herramientas..."

# Inicializar el reporte
cat > "$REPORT_FILE" << HEADER
# 🔍 Reporte de Análisis de Brechas (Gap Analysis)
**Fecha:** $(date '+%Y-%m-%d %H:%M:%S')
**Propósito:** Identificar capacidades, herramientas y módulos presentes en el código que aún no están registrados en el MASTER_CAPABILITIES_CATALOG.md.

---

## 📦 Módulos y Herramientas Detectadas en el Código (No Catalogadas)
A continuación se listan los directorios, scripts o clases que parecen ser herramientas o capacidades, pero que no tienen una entrada formal en el catálogo.

HEADER

# Función para verificar si algo ya está catalogado
is_cataloged() {
    local item="$1"
    echo "$CATALOGED_TOOLS" | grep -qi "$item"
    return $?
}

# 1. Escanear directorios de scripts ejecutables
echo "   - Escaneando scripts/ ..."
if [ -d "scripts" ]; then
    for file in scripts/*.sh scripts/*.py; do
        if [ -f "$file" ]; then
            basename_file=$(basename "$file" | sed 's/\.[^.]*$//')
            # Ignorar los scripts de integración que nosotros mismos creamos
            if [[ ! "$basename_file" =~ ^(integrate_|audit_|create_|batch_) ]]; then
                if ! is_cataloged "$basename_file"; then
                    echo "- **$basename_file** (Script: \`$file\`)" >> "$REPORT_FILE"
                fi
            fi
        fi
    done
fi

# 2. Escanear directorios de código fuente en busca de clases/módulos principales
echo "   - Escaneando src/ y módulos principales ..."
for dir in src modules core agents tools plugins; do
    if [ -d "$dir" ]; then
        echo "   - Escaneando $dir/ ..."
        # Buscar archivos Python que no sean tests o init
        find "$dir" -type f -name "*.py" ! -name "__init__.py" ! -path "*/test*" ! -path "*/__pycache__/*" | head -n 30 | while read -r file; do
            # Extraer el nombre del módulo o clase principal
            module_name=$(basename "$file" .py | tr '_' ' ' | sed -E 's/\b(.)/\u\1/g')
            
            if ! is_cataloged "$module_name"; then
                # Intentar extraer la primera descripción docstring
                desc=$(grep -m 1 -A 3 '"""' "$file" | tail -n 1 | sed 's/^[ \t]*//')
                if [ -z "$desc" ]; then desc="Módulo no documentado"; fi
                
                echo "- **$module_name** (\`$file\`) - *$desc*" >> "$REPORT_FILE"
            fi
        done
    fi
done

# 3. Escanear documentos de arquitectura o políticas no mencionados
echo "   - Escaneando docs/ en busca de políticas o runbooks no catalogados ..."
if [ -d "docs" ]; then
    find docs -type f -name "*.md" ! -name "MASTER_CAPABILITIES_CATALOG.md" ! -name "GAP_ANALYSIS_REPORT.md" | while read -r file; do
        doc_name=$(basename "$file" .md | tr '_' ' ' | sed -E 's/\b(.)/\u\1/g')
        if ! is_cataloged "$doc_name"; then
            echo "- **$doc_name** (Documento: \`$file\`)" >> "$REPORT_FILE"
        fi
    done
fi

echo "" >> "$REPORT_FILE"
echo "---" >> "$REPORT_FILE"
echo "" >> "$REPORT_FILE"
echo "## 🛠️ Próximos Pasos Recomendados" >> "$REPORT_FILE"
echo "1. Revisar esta lista y seleccionar las herramientas/módulos de alto valor." >> "$REPORT_FILE"
echo "2. Ejecutar el **Protocolo Canónico de Escaneo Profundo** para cada uno de ellos." >> "$REPORT_FILE"
echo "3. Actualizar el \`MASTER_CAPABILITIES_CATALOG.md\` para cerrar la brecha." >> "$REPORT_FILE"

# Contar cuántos ítems no catalogados se encontraron
UNATALOGED_COUNT=$(grep -c "^- \*\*" "$REPORT_FILE" || echo "0")

echo "========================================================================"
echo "✅ AUDITORÍA GLOBAL COMPLETADA"
echo "📊 Se encontraron **$UNATALOGED_COUNT** capacidades/módulos potenciales no catalogados."
echo "📄 Revisa el reporte detallado en: $REPORT_FILE"
echo "========================================================================"
