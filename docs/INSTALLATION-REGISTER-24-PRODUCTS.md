# Registro de centralización e instalación de 24 productos

**Proyecto:** AGENT-COMPONENTS-LAB  
**Directorio canónico:** `/home/arki/AGENT-COMPONENTS-LAB/`  
**Fecha de corte:** 21 de diciembre de 2026

## 1. Objetivo

Centralizar en un único laboratorio 24 productos de infraestructura, agentes, orquestación, memoria, evaluación, desarrollo y observabilidad, preparando su integración dentro del ecosistema SCC–CAYU–OpenCode.

El inventario comprende 24 productos únicos. Los subcomponentes de TencentDB Agent Memory se contabilizan dentro de ese producto y no como productos adicionales.

## 2. Inventario maestro

| N.º | Producto | Estado documentado |
|---:|---|---|
| 1 | Kallam AgentRuntime | Instalado; versión 0.21.0 |
| 2 | Forge Orchestrator | Instalado; versión 0.1.0b16 |
| 3 | Ruflo | Instalado; versión 3.88.0; CLI probada |
| 4 | Forge | Incluido en el inventario; instalación individual por confirmar |
| 5 | Animus Forge | Instalado; versión 1.8.0 |
| 6 | AgentMesh AI | Instalado; versión 0.5.0 |
| 7 | AgentBench Core | Instalado; versión 1.0.0 |
| 8 | AgentBench | Repositorio centralizado y dependencias del frontend instaladas |
| 9 | Coder Eval | Instalado; versión 0.11.7. CLI con incidencia de compatibilidad `click_type` |
| 10 | ToolBrain | Instalado; versión 0.1.4 |
| 11 | Tigerless Agent Memory | Instalado; versión 0.1.0 |
| 12 | Claude-mem | Código centralizado y dependencias de paquetes instaladas; carga efectiva pendiente |
| 13 | TencentDB Agent Memory | Repositorio centralizado; instalación de subcomponentes y dependencias en curso |
| 14 | Hindsight | Repositorio centralizado; API instalada |
| 15 | Memanto | Instalado; versión 0.3.5.dev4+g6e4e657 |
| 16 | Mem0 | Instalado; versión 2.2.1 |
| 17 | OpenViking | Instalado; versión 0.5.11.dev19 |
| 18 | Superpowers | Registrado en OpenCode; carga efectiva pendiente |
| 19 | SkillSpector | Instalado; versión 2.14.0 |
| 20 | Beads | Código centralizado y compilación completada; binario `bd` generado |
| 21 | Agent Browser | Código centralizado, dependencias instaladas y compilación Rust completada; dashboard pendiente |
| 22 | AgentShield | Instalado; versión 1.2.4; binario centralizado |
| 23 | Langfuse | Instalado y desplegado; siete contenedores y cinco volúmenes |
| 24 | TraceBrain | Instalado; versión 0.2.3 |

## 3. Centralización

Directorio raíz:

`/home/arki/AGENT-COMPONENTS-LAB/`

La estructura organiza los productos por categorías funcionales, incluyendo:

- `components/`: componentes y repositorios organizados por categoría.
- `repos/`: repositorios centralizados adicionales.
- `environments/`: entornos y toolchains aislados.
- `bin/`: ejecutables y accesos centralizados.
- `shared/logs/`: registros de ejecución e instalación.
- `reports/`: informes de avance.
- `manifests/`: manifiestos y estados de los componentes.

La ubicación de cada repositorio debe conservarse conforme al inventario canónico. No se deben crear copias adicionales ni reinstalar dependencias que ya estén presentes.

## 4. Despliegues y puntos de recuperación

### Langfuse

Se completó el despliegue de siete contenedores y cinco volúmenes. Los servicios incluyen PostgreSQL, Redis, ClickHouse, MinIO, Langfuse Web, Worker y AI Gateway.

La disponibilidad de los servicios no equivale a una validación funcional de extremo a extremo.

### AgentShield

Se completó la instalación de la CLI 1.2.4 y su centralización en `bin/agentshield`.

### TencentDB Agent Memory

Se identificó y confirmó el repositorio canónico:

`components/memory/tencentdb`

Se creó un commit preventivo antes de continuar con las dependencias:

`70944f52eb50b9b756348c3683f4beef60eed3ea`

Rama: `feat/server_team`.

El cambio del lockfile de MemoryProxy quedó preservado en ese commit. La instalación de dependencias restantes continúa mediante la macroorden 47.

## 5. Criterios de clasificación

Para evitar confundir el avance de instalación con la disponibilidad real, cada producto debe pasar por estas etapas:

1. **Centralizado:** código y distribución ubicados en el laboratorio.
2. **Instalado:** dependencias, paquetes y entorno necesarios preparados.
3. **Operativo:** CLI, API o servicio representativo ejecuta correctamente.
4. **Integrado:** conectado mediante contratos y adaptadores al ecosistema correspondiente.
5. **Validado:** pruebas de interoperabilidad y regresión completadas, con evidencia registrada.

La existencia de un repositorio o de un entorno instalado no demuestra por sí sola los estados posteriores.

## 6. Arquitectura de integración

La integración seguirá la separación de responsabilidades establecida:

- **SCC:** gobierno, autoridad, políticas, identidad y auditoría.
- **CAYU 0.28.0:** motor operativo y orquestación.
- **OpenCode:** entorno técnico, gateway, herramientas, plugins, skills y adaptadores.
- **SCC-CAYU Cockpit:** interfaz unificada de operación.

No se crearán plataformas paralelas que dupliquen las responsabilidades de SCC o CAYU. Se priorizarán las capacidades nativas existentes y se añadirán adaptadores gobernados cuando sea necesario.

## 7. Estado general y trabajo pendiente

El inventario maestro contiene los 24 productos y registra los avances de centralización e instalación realizados hasta la fecha de corte.

**No se declara todavía que los 24 productos estén plenamente operativos e integrados.** Existen incidencias conocidas y validaciones pendientes, entre ellas la CLI de Coder Eval, la carga efectiva de Claude-mem y Superpowers, el dashboard de Agent Browser y la finalización de TencentDB.

Por instrucción de ejecución, las pruebas funcionales, builds adicionales, comprobaciones de interoperabilidad y regresión se mantienen pospuestas hasta la fase correspondiente.

## 8. Resultado esperado

El objetivo final permanece establecido en:

**24 de 24 productos centralizados, instalados, operativos e integrados**, con dependencias controladas, entornos reproducibles, contratos de integración y evidencia verificable.

Este documento constituye el registro de avance del inventario; no sustituye los informes individuales, logs ni evidencias de instalación de cada producto.
