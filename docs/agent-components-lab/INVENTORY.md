# Inventario maestro — 23 componentes

**Corte de la fuente:** 2026-12-21  
**Fuente primaria:** `docs/INSTALLATION-REGISTER-24-PRODUCTS.md`  
**Criterio:** Forge Orchestrator y Forge se consolidan como un solo producto. El elemento 24 queda sin identificar y fuera del total.

| ID | Producto | Estado histórico documentado | Ubicación local confirmada en la fuente | Repositorio remoto confirmado en la fuente |
|---|---|---|---|---|
| AC-001 | Kallam AgentRuntime | Instalado; 0.21.0 | No especificada | No especificado |
| AC-002 | Forge Orchestrator / Forge | Instalado; 0.1.0b16 | No especificada | No especificado |
| AC-003 | Ruflo | Instalado; 3.88.0; CLI probada | No especificada | No especificado |
| AC-004 | Animus Forge | Instalado; 1.8.0 | No especificada | No especificado |
| AC-005 | AgentMesh AI | Instalado; 0.5.0 | No especificada | No especificado |
| AC-006 | AgentBench Core | Instalado; 1.0.0 | No especificada | No especificado |
| AC-007 | AgentBench | Repositorio centralizado; dependencias frontend instaladas | No especificada | No especificado |
| AC-008 | Coder Eval | Instalado; 0.11.7; incidencia CLI `click_type` | `/home/arki/AGENT-COMPONENTS-LAB/components/evaluation/coder-eval` | `https://github.com/UiPath/coder_eval.git` |
| AC-009 | ToolBrain | Instalado; 0.1.4 | No especificada | No especificado |
| AC-010 | Tigerless Agent Memory | Instalado; 0.1.0 | No especificada | No especificado |
| AC-011 | Claude-mem | Código centralizado; dependencias de paquetes instaladas; carga efectiva pendiente | `/home/arki/AGENT-COMPONENTS-LAB/components/memory/claude-mem` | `https://github.com/thedotmack/claude-mem.git` |
| AC-012 | TencentDB Agent Memory | Repositorio centralizado; instalación de subcomponentes/dependencias en curso | `/home/arki/AGENT-COMPONENTS-LAB/components/memory/tencentdb` | `https://github.com/TencentCloud/TencentDB-Agent-Memory.git` |
| AC-013 | Hindsight | Repositorio centralizado; API instalada | No especificada | No especificado |
| AC-014 | Memanto | Instalado; 0.3.5.dev4+g6e4e657 | No especificada | No especificado |
| AC-015 | Mem0 | Instalado; 2.2.1 | No especificada | No especificado |
| AC-016 | OpenViking | Instalado; 0.5.11.dev19 | No especificada | No especificado |
| AC-017 | Superpowers | Registrado en OpenCode; carga efectiva pendiente | `/home/arki/AGENT-COMPONENTS-LAB/components/development/superpowers` | `https://github.com/obra/superpowers.git` |
| AC-018 | SkillSpector | Instalado; 2.14.0 | No especificada | No especificado |
| AC-019 | Beads | Código centralizado; compilación completada; binario `bd` generado | No especificada | No especificado |
| AC-020 | Agent Browser | Código centralizado; dependencias instaladas; compilación Rust completada; dashboard pendiente | No especificada | No especificado |
| AC-021 | AgentShield | Instalado; 1.2.4; binario centralizado | No especificada | No especificado |
| AC-022 | Langfuse | Desplegado; siete contenedores y cinco volúmenes documentados | No especificada | No especificado |
| AC-023 | TraceBrain | Instalado; 0.2.3 | No especificada | No especificado |

## Lectura correcta del inventario

- **23** es el número de productos distintos que la fuente permite identificar.
- El renglón 24 histórico es un pendiente sin identidad, no un componente.
- Las rutas de AC-008, AC-011, AC-012 y AC-017 aparecen en el registro local recuperado. No se ha inspeccionado el filesystem en esta sesión.
- Para los demás productos, el estado de instalación no revela por sí solo la ruta de instalación.
- Las URLs no consignadas en esta tabla no deben inferirse a partir del nombre del proyecto.
- La fuente histórica menciona más repositorios remotos, pero no todos los emparejamientos nombre-URL están demostrados en el registro recuperado. Se completarán con `git remote -v` y metadatos locales.

## Siguiente paso técnico

Ejecutar el procedimiento de [descubrimiento local](LOCAL-DISCOVERY.md) en Ubuntu. El resultado actualizará las rutas, remotos, ramas y commits con evidencia obtenida directamente del equipo. No moverá ni eliminará archivos.
