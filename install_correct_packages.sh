#!/bin/bash
echo "🚀 INSTALACIÓN CORREGIDA: AgentShield, Beads, Memanto, Hindsight"
echo "========================================================================"

# Función para verificar si un comando existe
check_cmd() {
    if command -v "$1" &> /dev/null; then
        echo "   ✅ $1 instalado y disponible."
        return 0
    else
        return 1
    fi
}

# 1. AgentShield (Seguridad para agentes AI)
# Paquete real en npm: agentshield-sh [[9]]
echo -e "\n📦 1. Instalando AgentShield..."
if ! check_cmd "agentshield"; then
    echo "   ⏳ Instalando vía npm (paquete: agentshield-sh)..."
    npm install -g agentshield-sh 2>/dev/null
fi
check_cmd "agentshield" || echo "   ⚠️ AgentShield no se pudo verificar (requiere revisión manual)."

# 2. Beads (Memoria para agentes de código)
# Paquete real en npm: beads (proporciona el binario 'bd') [[16]]
echo -e "\n📦 2. Instalando Beads..."
if ! check_cmd "bd" && ! check_cmd "beads"; then
    echo "   ⏳ Instalando vía npm (paquete: beads)..."
    npm install -g beads 2>/dev/null
fi
check_cmd "bd" || check_cmd "beads" || echo "   ⚠️ Beads no se pudo verificar."

# 3. Memanto (Agente de memoria persistente)
# Paquete real en pip: memanto o memanto-mcp [[25]], [[29]]
echo -e "\n📦 3. Instalando Memanto..."
if ! check_cmd "memanto"; then
    echo "   ⏳ Instalando vía pip (paquete: memanto)..."
    pip install --user memanto 2>/dev/null || pip install --user memanto-mcp 2>/dev/null
fi
check_cmd "memanto" || echo "   ⚠️ Memanto no se pudo verificar."

# 4. Hindsight (Servidor MCP de memoria a largo plazo)
# Proyecto de Vectorize. A menudo se instala como herramienta global o vía MCP registry.
echo -e "\n📦 4. Instalando Hindsight..."
if ! check_cmd "hindsight"; then
    echo "   ⏳ Intentando instalación vía npm..."
    npm install -g hindsight 2>/dev/null || echo "   ⚠️ npm install hindsight falló."
    echo "   ⏳ Intentando alternativa pip..."
    pip install --user hindsight 2>/dev/null || echo "   ⚠️ pip install hindsight falló."
fi
check_cmd "hindsight" || echo "   ⚠️ Hindsight no se pudo verificar automáticamente (puede requerir configuración MCP manual)."

echo -e "\n========================================================================"
echo "📊 RESUMEN:"
echo "Ejecuta ahora: python3 verify_batch_2.py"
echo "para ver cuántas herramientas pasaron a 'LISTO PARA INTEGRACIÓN E2E'."
echo "========================================================================"
