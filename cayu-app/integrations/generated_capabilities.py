"""
ESQUELETOS GENERADOS AUTOMÁTICAMENTE — NO INTEGRACIÓN REAL.

Este archivo contiene esqueletos de Tool/McpServerSpec para CAYU 0.28.0.
Cada esqueleto tiene marcadores <PENDIENTE> que debes completar.
NO importes este archivo en producción hasta completar y probar cada uno.

Generado por: generate_cayu_capability_skeletons.py
Fuente: docs/OPENCODE-23-CAPABILITIES-CONNECTION-MATRIX.md
"""

from cayu import Tool, ToolContext, ToolEffect, ToolResult, ToolSpec
from cayu.mcp import McpServerSpec
from cayu.vaults import SecretRef

# ============================================================
# SECCIÓN 1: MCP — McpServerSpec (completar command/url)
# ============================================================
def build_mcp_servers():
        """Build MCP declarations lazily; importing this module stays side-effect free."""
        return {
        "agentmesh_ai": McpServerSpec(
            name="AgentMesh AI",
            connection_id="agentmesh_ai",
            transport="stdio",  # o "http" — <PENDIENTE verificar>
            command=["<PENDIENTE: comando MCP de AgentMesh AI>"],  # o url="..."
        ),
        "claude_mem": McpServerSpec(
            name="Claude-mem",
            connection_id="claude_mem",
            transport="stdio",  # o "http" — <PENDIENTE verificar>
            command=["<PENDIENTE: comando MCP de Claude-mem>"],  # o url="..."
        ),
        "hindsight": McpServerSpec(
            name="Hindsight",
            connection_id="hindsight",
            transport="stdio",  # o "http" — <PENDIENTE verificar>
            command=["<PENDIENTE: comando MCP de Hindsight>"],  # o url="..."
        ),
        "langfuse": McpServerSpec(
            name="Langfuse",
            connection_id="langfuse",
            transport="stdio",  # o "http" — <PENDIENTE verificar>
            command=["<PENDIENTE: comando MCP de Langfuse>"],  # o url="..."
        ),
        "mem0": McpServerSpec(
        name="Mem0",
        connection_id="mem0",
        url="https://mcp.mem0.ai/mcp/",
        headers={
            "Accept": "application/json, text/event-stream",
        },
        secret_headers={
            "Authorization": SecretRef(name="MEM0_API_KEY"),
        },
    ),
        },
    ),
        },
    ),
        "memanto": McpServerSpec(
            name="Memanto",
            connection_id="memanto",
            transport="stdio",  # o "http" — <PENDIENTE verificar>
            command=["<PENDIENTE: comando MCP de Memanto>"],  # o url="..."
        ),
        "openviking": McpServerSpec(
            name="OpenViking",
            connection_id="openviking",
            transport="stdio",  # o "http" — <PENDIENTE verificar>
            command=["<PENDIENTE: comando MCP de OpenViking>"],  # o url="..."
        ),
        "ruflo": McpServerSpec(
            name="Ruflo",
            connection_id="ruflo",
            transport="stdio",  # o "http" — <PENDIENTE verificar>
            command=["<PENDIENTE: comando MCP de Ruflo>"],  # o url="..."
        ),
        "tencentdb_agent_memory": McpServerSpec(
            name="TencentDB Agent Memory",
            connection_id="tencentdb_agent_memory",
            transport="stdio",  # o "http" — <PENDIENTE verificar>
            command=["<PENDIENTE: comando MCP de TencentDB Agent Memory>"],  # o url="..."
        ),
    }

# ============================================================
# SECCIÓN 2: CLI — Clases Tool (completar run())
# ============================================================

class AgentBrowserTool(Tool):
    """Esqueleto para Agent Browser. Completar run()."""
    spec = ToolSpec(
        name="agent_browser",
        description="<PENDIENTE: descripción de Agent Browser>",
        input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        effect=ToolEffect.EXTERNAL,  # <PENDIENTE: clasificar NONE/IDEMPOTENT/EXTERNAL
    )
    async def run(self, ctx: ToolContext, args: dict) -> ToolResult:
        # <PENDIENTE: invocar el binario/CLI de Agent Browser>
        # Ejemplo: subprocess.run(["<binario>", ...])
        raise NotImplementedError("Completar adaptador para Agent Browser")


class AgentshieldTool(Tool):
    """Esqueleto para AgentShield. Completar run()."""
    spec = ToolSpec(
        name="agentshield",
        description="<PENDIENTE: descripción de AgentShield>",
        input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        effect=ToolEffect.EXTERNAL,  # <PENDIENTE: clasificar NONE/IDEMPOTENT/EXTERNAL
    )
    async def run(self, ctx: ToolContext, args: dict) -> ToolResult:
        # <PENDIENTE: invocar el binario/CLI de AgentShield>
        # Ejemplo: subprocess.run(["<binario>", ...])
        raise NotImplementedError("Completar adaptador para AgentShield")


class AnimusForgeTool(Tool):
    """Esqueleto para Animus Forge. Completar run()."""
    spec = ToolSpec(
        name="animus_forge",
        description="<PENDIENTE: descripción de Animus Forge>",
        input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        effect=ToolEffect.EXTERNAL,  # <PENDIENTE: clasificar NONE/IDEMPOTENT/EXTERNAL
    )
    async def run(self, ctx: ToolContext, args: dict) -> ToolResult:
        # <PENDIENTE: invocar el binario/CLI de Animus Forge>
        # Ejemplo: subprocess.run(["<binario>", ...])
        raise NotImplementedError("Completar adaptador para Animus Forge")


class BeadsTool(Tool):
    """Esqueleto para Beads. Completar run()."""
    spec = ToolSpec(
        name="beads",
        description="<PENDIENTE: descripción de Beads>",
        input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        effect=ToolEffect.EXTERNAL,  # <PENDIENTE: clasificar NONE/IDEMPOTENT/EXTERNAL
    )
    async def run(self, ctx: ToolContext, args: dict) -> ToolResult:
        # <PENDIENTE: invocar el binario/CLI de Beads>
        # Ejemplo: subprocess.run(["<binario>", ...])
        raise NotImplementedError("Completar adaptador para Beads")


class ForgeOrchestratorTool(Tool):
    """Esqueleto para Forge Orchestrator. Completar run()."""
    spec = ToolSpec(
        name="forge_orchestrator",
        description="<PENDIENTE: descripción de Forge Orchestrator>",
        input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        effect=ToolEffect.EXTERNAL,  # <PENDIENTE: clasificar NONE/IDEMPOTENT/EXTERNAL
    )
    async def run(self, ctx: ToolContext, args: dict) -> ToolResult:
        # <PENDIENTE: invocar el binario/CLI de Forge Orchestrator>
        # Ejemplo: subprocess.run(["<binario>", ...])
        raise NotImplementedError("Completar adaptador para Forge Orchestrator")


class SkillspectorTool(Tool):
    """Esqueleto para SkillSpector. Completar run()."""
    spec = ToolSpec(
        name="skillspector",
        description="<PENDIENTE: descripción de SkillSpector>",
        input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        effect=ToolEffect.EXTERNAL,  # <PENDIENTE: clasificar NONE/IDEMPOTENT/EXTERNAL
    )
    async def run(self, ctx: ToolContext, args: dict) -> ToolResult:
        # <PENDIENTE: invocar el binario/CLI de SkillSpector>
        # Ejemplo: subprocess.run(["<binario>", ...])
        raise NotImplementedError("Completar adaptador para SkillSpector")


# ============================================================
# SECCIÓN 3: BLOQUEADOS — requieren decisión manual
# ============================================================
#
# - AgentBench: mecanismo=ambiguous. Requiere adaptador manual o resolución de identidad.
#   Identidad upstream ambigua. Resolver repo/versión antes de integrar.
# - AgentBench Core: mecanismo=ambiguous. Requiere adaptador manual o resolución de identidad.
#   Identidad upstream ambigua. Resolver repo/versión antes de integrar.
# - Coder Eval: mecanismo=harness. Requiere adaptador manual o resolución de identidad.
#   Dirección inversa: OpenCode -> harness, no es capacidad interna de CAYU.
# - ECC (Everything Claude Code): mecanismo=plugin. Requiere adaptador manual o resolución de identidad.
#   Plugin OpenCode. Verificar si CAYU debe consumirlo vía MCP o si queda fuera.
# - Kallam AgentRuntime: mecanismo=sdk. Requiere adaptador manual o resolución de identidad.
#   Sin MCP/plugin nativo. Evaluar adaptador Tool personalizado o descartar.
# - Superpowers: mecanismo=plugin. Requiere adaptador manual o resolución de identidad.
#   Plugin OpenCode. Verificar si CAYU debe consumirlo vía MCP o si queda fuera.
# - ToolBrain: mecanismo=sdk. Requiere adaptador manual o resolución de identidad.
#   Sin MCP/plugin nativo. Evaluar adaptador Tool personalizado o descartar.
# - TraceBrain: mecanismo=sdk. Requiere adaptador manual o resolución de identidad.
#   Sin MCP/plugin nativo. Evaluar adaptador Tool personalizado o descartar.