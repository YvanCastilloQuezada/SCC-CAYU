#!/bin/bash
echo "🚀 INSTALACIÓN Y VERIFICACIÓN: AgentShield, Beads, Memanto, Hindsight"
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
echo -e "\n📦 1. Instalando AgentShield..."
if ! check_cmd "agentshield"; then
    echo "   ⏳ Intentando instalar vía pip..."
    pip install --user agentshield 2>/dev/null || echo "   ⚠️ pip falló, intentando npm..."
    npm install -g agentshield 2>/dev/null || echo "   ⚠️ Instalación de AgentShield no completada (puede requerir binario manual de GitHub)."
fi
check_cmd "agentshield" || echo "   ❌ AgentShield no se pudo verificar automáticamente."

# 2. Beads (Memoria para agentes de código)
echo -e "\n📦 2. Instalando Beads (CLI)..."
if ! check_cmd "beads" && ! check_cmd "bd"; then
    echo "   ⏳ Instalando vía npm (paquete 'beads')..."
    npm install -g beads 2>/dev/null || echo "   ⚠️ npm install beads falló."
fi
check_cmd "beads" || check_cmd "bd" || echo "   ❌ Beads no se pudo verificar automáticamente."

# 3. Memanto (Agente de memoria persistente)
echo -e "\n📦 3. Instalando Memanto (MCP/CLI)..."
if ! check_cmd "memanto"; then
    echo "   ⏳ Instalando vía pip (memanto-mcp)..."
    pip install --user memanto-mcp 2>/dev/null || pip install --user memanto 2>/dev/null || echo "   ⚠️ pip install memanto falló."
fi
check_cmd "memanto" || echo "   ❌ Memanto no se pudo verificar automáticamente."

# 4. Hindsight (Servidor MCP de memoria a largo plazo)
echo -e "\n📦 4. Instalando Hindsight (MCP Server)..."
if ! check_cmd "hindsight"; then
    echo "   ⏳ Instalando vía npm..."
    npm install -g hindsight 2>/dev/null || echo "   ⚠️ npm install hindsight falló."
    echo "   ⏳ Intentando alternativa pip..."
    pip install --user hindsight 2>/dev/null || echo "   ⚠️ pip install hindsight falló."
fi
check_cmd "hindsight" || echo "   ❌ Hindsight no se pudo verificar automáticamente."

echo -e "\n========================================================================"
echo "📊 RESUMEN DE INSTALACIÓN:"
echo "Ejecuta ahora 'python3 verify_batch_2.py' para ver cuántas herramientas"
echo "pasaron de 'FALTANTE' a 'LISTO PARA INTEGRACIÓN E2E'."
echo "========================================================================"
