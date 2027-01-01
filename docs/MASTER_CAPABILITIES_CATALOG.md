# 📚 MASTER CAPABILITIES CATALOG

**Última Actualización:** 2027-01-01 17:03
**Propósito:** Única Fuente de Verdad (Single Source of Truth) para CAYU.

## 📊 Resumen Global del Ecosistema
| Herramienta | Estado | Tipo | Capacidades Clave | Método de Invocación para CAYU |
|-------------|--------|------|-------------------|--------------------------------|
| **Claude-mem** | ✅ Discovered & Deep-Scanned | MCP Plugin/Memory | Macro: 2, Micro: 0 | Memoria dual-path y retención de sesión |

| **AgentBench** | ✅ Discovered & Deep-Scanned | Python Framework | Macro: 2, Micro: 18 | Evaluación multi-dominio de agentes de IA |

| **AgentMesh** | ✅ Discovered & Deep-Scanned | Python Framework | Macro: 2, Micro: 7 | Orquestación y memoria compartida multi-agente |

| **Tigerless Agent Memory** | ✅ Discovered & Deep-Scanned | Python Runtime | Macro: 2, Micro: 1 | Memoria a largo plazo local basada en Markdown |

| **Kallam AgentRuntime** | ✅ Discovered & Deep-Scanned | Python SDK | Macro: 2, Micro: 0 | Ejecución y gestión de estado de agentes |

| **SCC-CAYU** | ✅ Core Runtime | Motor Principal | Gobierno, Orquestación, Validación QCID, Project Director | Nativo (Lógica interna de CAYU) |
| **Animus Forge** | ✅ Discovered & Deep-Scanned | Personal AI OS & Multi-Agent Orchestration CLI | Capabilities: Macro: 3, Micro-Workflows/Agents: 15 | Vía CLI `animus-forge run <workflow.yml>` o ejecución directa de scripts del repo. |

---

## 🛠️ Detalle de Capacidades: SCC-CAYU
- **Repositorio Oficial:** [YvanCastilloQuezada/SCC-CAYU](https://github.com/YvanCastilloQuezada/SCC-CAYU)
- **Estado de Integración:** ✅ Core Runtime


---

## 🛠️ Detalle de Capacidades: Animus Forge
- **Repositorio Oficial:** [Arete-Consortium/animus](https://github.com/Arete-Consortium/animus)
- **Ubicación Local:** `~/.local/share/animus (Source)`
- **Estado de Integración:** ✅ Discovered & Deep-Scanned

### Capacidades Registradas (Incluye Escaneo Profundo)
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `Workflow Execution` | CLI Action | Ejecuta flujos de trabajo declarativos coordinando múltiples agentes. | CAYU invoca: `animus-forge run <workflow.yml>` |
| `Self-Improvement` | CLI Action | Analiza y mejora automáticamente el código/configuración del proyecto. | CAYU invoca: `animus-forge self-improve run --provider ollama` |
| `Evaluation` | CLI Action | Evalúa suites de pruebas contra rúbricas de calidad personalizadas. | CAYU invoca: `animus-forge eval run <suite>` |
| `Security Audit` | Animus Workflow | Comprehensive security audit of code, dependencies, and infrastructure | CAYU invoca: `animus-forge run security-audit.yaml` |
| `Unity Shader Pipeline` | Animus Workflow | Create, optimize, and document Unity shaders (ShaderLab, HLSL, Shader Graph) | CAYU invoca: `animus-forge run unity-shader-pipeline.yaml` |
| `Documentation Generator` | Animus Workflow | Generate comprehensive documentation for code modules | CAYU invoca: `animus-forge run documentation-gen.yaml` |
| `Signal Audit Quality Gate` | Animus Workflow | Run signal-audit quality analysis on a file and gate on minimum score | CAYU invoca: `animus-forge run signal-audit.yaml` |
| `Blender Addon Generator` | Animus Workflow | Generate and test Blender Python addons with proper structure and registration | CAYU invoca: `animus-forge run blender-addon.yaml` |
| `3D Asset Build` | Animus Workflow | Multi-agent workflow for creating 3D assets with planning, building, and review | CAYU invoca: `animus-forge run 3d-asset-build.yaml` |
| `Bug Fix` | Animus Workflow | Workflow for diagnosing and fixing bugs with test verification | CAYU invoca: `animus-forge run bug-fix.yaml` |
| `Data Analysis Pipeline` | Animus Workflow | Analyze data sources, generate insights, and create visualizations | CAYU invoca: `animus-forge run data-analysis.yaml` |
| `Decision Support Pipeline` | Animus Workflow | | | CAYU invoca: `animus-forge run decision-support.yaml` |
| `Parallel Code Analysis` | Animus Workflow | Multi-agent parallel analysis workflow demonstrating concurrent execution with dependencies | CAYU invoca: `animus-forge run parallel-analysis.yaml` |
| `Three.js Scene Builder` | Animus Workflow | Create interactive 3D web scenes with Three.js - models, lighting, controls, and effects | CAYU invoca: `animus-forge run threejs-scene.yaml` |
| `bounty-watcher` | Animus Workflow | Daily intel digest of Anthropic HackerOne program changes + Claude Code releases | CAYU invoca: `animus-forge run bounty-watcher.yaml` |
| `Game Character Setup` | Animus Workflow | Full character pipeline - prefab structure, animator controller, and character controller script | CAYU invoca: `animus-forge run game-character-setup.yaml` |
| `VFX Particle System` | Animus Workflow | Create particle effects and VFX for games - explosions, magic, environmental effects | CAYU invoca: `animus-forge run vfx-particle-system.yaml` |
| `Feature Build` | Animus Workflow | Multi-agent workflow for building new features from requirements | CAYU invoca: `animus-forge run feature-build.yaml` |


---


## 🛠️ Detalle de Capacidades: Kallam AgentRuntime
- **Repositorio Oficial:** [kallam-ai/agent-runtime](https://github.com/kallam-ai/agent-runtime)
- **Ubicación Local:** `~/.local/share/kallam`
- **Estado:** ✅ Discovered & Deep-Scanned

### Capacidades Registradas (Escaneo Profundo)
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `Agent Execution` | Core | Motor de ejecución para agentes de IA con gestión de estado. | CAYU delega la ejecución de loops de agentes a este runtime. |
| `State Management` | Feature | Gestión persistente del estado y contexto entre iteraciones del agente. | El runtime mantiene el contexto automáticamente entre pasos. |

*(Nota: El catálogo completo reside en el directorio local. CAYU puede leer archivos específicos bajo demanda).*

---


## 🛠️ Detalle de Capacidades: Tigerless Agent Memory
- **Repositorio Oficial:** [tigerless-labs/agent-memory](https://github.com/tigerless-labs/agent-memory)
- **Ubicación Local:** `~/.local/share/agent-memory`
- **Estado:** ✅ Discovered & Deep-Scanned

### Capacidades Registradas (Escaneo Profundo)
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `Markdown Source of Truth` | Core | Memorias almacenadas como archivos Markdown simples, legibles y versionables. | CAYU lee y escribe directamente en el directorio de memorias. |
| `Local Ranked Retrieval` | Feature | Motor de recuperación local clasificado sin dependencia de APIs externas. | CAYU consulta el índice SQLite local para obtener contexto relevante. |
| `model` | Tests | Gating, recording and evidence shared by the authenticated Claude Code suites. | Ver/Importar: claude_live.py |

*(Nota: El catálogo completo reside en el directorio local. CAYU puede leer archivos específicos bajo demanda).*

---


## 🛠️ Detalle de Capacidades: AgentMesh
- **Repositorio Oficial:** [google/agentmesh](https://github.com/google/agentmesh)
- **Ubicación Local:** `~/.local/share/agentmesh`
- **Estado:** ✅ Discovered & Deep-Scanned

### Capacidades Registradas (Escaneo Profundo)
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `Multi-Agent Coordination` | Core | Framework para definir equipos de agentes de IA que comparten memoria y se comunican. | CAYU delega tareas complejas que requieren colaboración entre múltiples agentes especializados. |
| `Shared Memory Layer` | Feature | Capa de gobernanza y memoria compartida entre sesiones de agentes locales. | Los agentes mantienen el contexto colectivo a través de este runtime compartido. |
| `pct` | Tests | Módulo/archivo en tests/ | Ver/Importar: member-ladder-summary.py |
| `echo` | Tests | Módulo/archivo en tests/ | Ver/Importar: stdio-mcp.py |
| `check` | Tests | Módulo/archivo en tests/ | Ver/Importar: member-journey-summary.py |
| `_b64url_uint` | Tests | Módulo/archivo en tests/ | Ver/Importar: mock_oidc.py |
| `Handler` | Tests | Módulo/archivo en tests/ | Ver/Importar: fake_openai.py |
| `add` | Tests | Tiny MCP backend exposed by Node B as a 'calculator' service. | Ver/Importar: calc_server.py |
| `EchoExecutor` | Tests | Stock a2a-sdk echo agent for the e2e mesh CUJ: deterministic, no external APIs. The card deliberate | Ver/Importar: agent.py |

*(Nota: El catálogo completo reside en el directorio local. CAYU puede leer archivos específicos bajo demanda).*

---


## 🛠️ Detalle de Capacidades: AgentBench
- **Repositorio Oficial:** [THUDM/AgentBench](https://github.com/THUDM/AgentBench)
- **Ubicación Local:** `~/.local/share/agentbench`
- **Estado:** ✅ Discovered & Deep-Scanned

### Capacidades Registradas (Escaneo Profundo)
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `Multi-Domain Evaluation` | Core | Framework para evaluar agentes de IA en dominios como OS, DB, Knowledge Graph y Web. | CAYU ejecuta suites de pruebas para validar la competencia de sus agentes en entornos controlados. |
| `Interactive Environments` | Feature | Entornos interactivos simulados (Dockerizados) para pruebas de agentes autónomos. | CAYU lanza contenedores efímeros para evaluar el comportamiento del agente sin riesgos. |
| `std_out_err_redirect_tqdm` | Src | Módulo/archivo en src/ | Ver/Importar: assigner.py |
| `deep_merge` | Src | Módulo/archivo en src/ | Ver/Importar: configs.py |
| `analyze_output` | Src | Módulo/archivo en src/ | Ver/Importar: analysis.py |
| `JsonEncoder` | Src | Módulo/archivo en src/ | Ver/Importar: others.py |
| `Graph` | Src | Módulo/archivo en src/ | Ver/Importar: max_flow.py |
| `RuleBase` | Src | Módulo/archivo en src/ | Ver/Importar: rules.py |
| `AgentBenchException` | Src | Módulo/archivo en src/ | Ver/Importar: exception.py |
| `InstanceFactory` | Src | Módulo/archivo en src/ | Ver/Importar: general.py |
| `RegisterRequest` | Src | Módulo/archivo en src/ | Ver/Importar: request.py |
| `ConcurrencyConfig` | Src | Módulo/archivo en src/ | Ver/Importar: config.py |
| `SampleStatus` | Src | Módulo/archivo en src/ | Ver/Importar: status.py |
| `TaskOutput` | Src | Módulo/archivo en src/ | Ver/Importar: output.py |
| `AgentClient` | Src | Módulo/archivo en src/ | Ver/Importar: agent.py |
| `TaskError` | Src | Módulo/archivo en src/ | Ver/Importar: task.py |
| `no_ssl_verification` | Src | Módulo/archivo en src/ | Ver/Importar: http_agent.py |
| `Prompter` | Src | Módulo/archivo en src/ | Ver/Importar: fastchat_client.py |
| `Claude` | Src | Módulo/archivo en src/ | Ver/Importar: claude_agent.py |
| `DBBenchEnvironmentDelegation` | Src | Módulo/archivo en src/ | Ver/Importar: environment.py |

*(Nota: El catálogo completo reside en el directorio local. CAYU puede leer archivos específicos bajo demanda).*

---


## 🛠️ Detalle de Capacidades: Claude-mem
- **Repositorio Oficial:** [claude-mem/claude-mem](https://github.com/claude-mem/claude-mem)
- **Ubicación Local:** `~/.local/share/claude_mem`
- **Estado:** ✅ Discovered & Deep-Scanned (100% COMPLETE)

### Capacidades Registradas (Escaneo Profundo)
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `Dual Path Configuration` | Core | Soporte para configuración dual: plugin local y endpoint MCP remoto. | CAYU alterna entre modo local y remoto según la disponibilidad y latencia. |
| `Session Memory` | Feature | Retención de contexto y memoria a través de sesiones de Claude Code / OpenCode. | CAYU consulta este módulo para mantener la continuidad en tareas de larga duración. |

*(Nota: El catálogo completo reside en el directorio local. CAYU puede leer archivos específicos bajo demanda).*

---

## 📜 Protocolo de Adición de Nuevas Herramientas
1. **Revisar:** Leer README.md del repo oficial en GitHub.
2. **Instalar:** Descargar en ruta estandarizada (~/.local/share/<tool> o venv).
3. **Verificar:** Escanear directorios locales para contar capacidades reales.
4. **Probar:** Ejecutar prueba de humo (--version, --help, o invocación MCP).
5. **Registrar:** Agregar una nueva entrada al diccionario TOOLS_REGISTRY y volver a ejecutar.
