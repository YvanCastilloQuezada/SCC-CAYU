# 📚 MASTER CAPABILITIES CATALOG

**Última Actualización:** 2027-01-01 16:07
**Propósito:** Única Fuente de Verdad (Single Source of Truth) para CAYU. 
Este documento centraliza el inventario, propósito y método de invocación de TODAS las herramientas integradas en el ecosistema SCC-CAYU.
CAYU consulta este archivo para decidir qué herramienta usar sin necesidad de buscar en múltiples directorios.

## 📊 Resumen Global del Ecosistema
| Herramienta | Estado | Tipo | Capacidades Clave | Método de Invocación para CAYU |
|-------------|--------|------|-------------------|--------------------------------|
| **SCC-CAYU** | ✅ Core Runtime | Motor Principal | Gobierno, Orquestación, Validación QCID, Project Director | Nativo (Lógica interna de CAYU) |
| **ECC (Everything Claude Code)** | ✅ Integrated & Verified | Agent Harness / Plugin | Skills: 330, Agents: 72, Commands: 99, Hooks: 5 | Plugin nativo de OpenCode (.opencode/) o delegación por prompt |
| **Beads** | ✅ Discovered & CLI Verified | Persistent Memory CLI | CLI Commands: bd init, bd add, bd list, bd update, bd close | Ejecutar vía CLI: `npx beads <comando>` o `bd <comando>` si está instalado globalmente. |

---

## 🛠️ Detalle de Capacidades: SCC-CAYU
- **Repositorio Oficial:** [YvanCastilloQuezada/SCC-CAYU](https://github.com/YvanCastilloQuezada/SCC-CAYU)
- **Estado de Integración:** ✅ Core Runtime


---

## 🛠️ Detalle de Capacidades: ECC (Everything Claude Code)
- **Repositorio Oficial:** [affaan-m/ECC](https://github.com/affaan-m/ECC)
- **Ubicación Local:** `~/.local/share/ecc-harness`
- **Estado de Integración:** ✅ Integrated & Verified

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `tdd-workflow` | Skill | Define interfaces, RED, GREEN, IMPROVE, verify coverage. | Invocar por nombre o sugerir por contexto. |
| `security-review` | Skill | Analyze code for vulnerabilities and insecure patterns. | Invocar por nombre antes de fusionar código. |
| `code-reviewer` | Agent | Reviews code for quality, security, and maintainability. | Delegar: 'Asigna esto al agente code-reviewer'. |
| `/ecc:plan` | Command | Initiates structured implementation blueprint workflow. | Escribir `/ecc:plan` en la interfaz. |

*(Nota: El catálogo completo de ECC (Everything Claude Code) reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: Beads
- **Repositorio Oficial:** [gastownhall/beads](https://github.com/gastownhall/beads)
- **Ubicación Local:** `~/.local/share/beads-memory`
- **Estado de Integración:** ✅ Discovered & CLI Verified

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `bd init` | Command | Inicializa el sistema de memoria Beads en el directorio del proyecto actual. | Ejecutar en la raíz del proyecto antes de iniciar tareas largas. |
| `bd add` | Command | Agrega una nueva tarea o nodo de memoria al grafo de dependencias. | Usar para registrar nuevos objetivos o subtareas. |
| `bd list` | Command | Enumera todas las tareas/memorias actuales y su estado. | Consultar antes de planificar el siguiente paso del agente. |
| `bd close` | Command | Marca una tarea o nodo de memoria como completado. | Ejecutar al finalizar una unidad de trabajo. |

*(Nota: El catálogo completo de Beads reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 📜 Protocolo de Adición de Nuevas Herramientas
1. **Revisar:** Leer `README.md` del repo oficial en GitHub.
2. **Instalar:** Descargar en ruta estandarizada (`~/.local/share/<tool>` o venv).
3. **Verificar:** Escanear directorios locales para contar capacidades reales.
4. **Probar:** Ejecutar prueba de humo (`--version` o similar).
5. **Registrar:** Agregar una nueva entrada al diccionario `TOOLS_REGISTRY` en el script generador y volver a ejecutar.