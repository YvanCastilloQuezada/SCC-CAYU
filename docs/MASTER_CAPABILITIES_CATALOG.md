# 📚 MASTER CAPABILITIES CATALOG

**Última Actualización:** 2027-01-01 16:05
**Propósito:** Única Fuente de Verdad (Single Source of Truth) para CAYU. 
Este documento centraliza el inventario, propósito y método de invocación de TODAS las herramientas integradas en el ecosistema SCC-CAYU.
CAYU consulta este archivo para decidir qué herramienta usar sin necesidad de buscar en múltiples directorios.

## 📊 Resumen Global del Ecosistema
| Herramienta | Estado | Tipo | Capacidades Clave | Método de Invocación para CAYU |
|-------------|--------|------|-------------------|--------------------------------|
| **SCC-CAYU** | ✅ Core Runtime | Motor Principal | Gobierno, Orquestación, Validación QCID, Project Director | Nativo (Lógica interna de CAYU) |
| **ECC (Everything Claude Code)** | ✅ Integrated & Verified | Agent Harness / Plugin | Skills: 330, Agents: 72, Commands: 99, Hooks: 5 | Plugin nativo de OpenCode (.opencode/) o delegación por prompt |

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

*(Nota: El catálogo completo de ECC (Everything Claude Code) reside en su directorio local. CAYU puede leer archivos específicos bajo demanda si el contexto lo requiere).*

---

## 📜 Protocolo de Adición de Nuevas Herramientas
1. **Revisar:** Leer `README.md` del repo oficial en GitHub.
2. **Instalar:** Descargar en ruta estandarizada (`~/.local/share/<tool>` o venv).
3. **Verificar:** Escanear directorios locales para contar capacidades reales.
4. **Probar:** Ejecutar prueba de humo (`--version` o similar).
5. **Registrar:** Agregar una nueva entrada al diccionario `TOOLS_REGISTRY` en el script generador y volver a ejecutar.