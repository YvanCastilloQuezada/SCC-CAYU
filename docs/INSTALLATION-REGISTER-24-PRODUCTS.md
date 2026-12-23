# Registro de centralización e instalación de productos

**Proyecto:** AGENT-COMPONENTS-LAB  
**Directorio canónico:** `/home/arki/AGENT-COMPONENTS-LAB/`  
**Fecha de corte del inventario:** 21 de diciembre de 2026  
**Naturaleza:** fotografía histórica de centralización/instalación; no representa un estado operativo en vivo.  
**Documento rector:** [00-SCC-CAYU-REFINAL.md](../00-SCC-CAYU-REFINAL.md).

## 1. Objetivo

Centralizar los productos de infraestructura, agentes, orquestación, memoria, evaluación, desarrollo y observabilidad para preparar su integración controlada en el ecosistema SCC–CAYU–OpenCode.

**Control de integridad del inventario:** los nombres y evidencias actualmente disponibles permiten identificar 23 productos distintos. El inventario anterior mostraba 24 filas porque Forge Orchestrator y Forge aparecían por separado, aunque corresponden a un solo producto, y no se ha aportado evidencia de un producto adicional distinto. Por tanto, el producto número 24 queda pendiente de identificación; no se inventa ni se duplica para completar el conteo.

## 2. Inventario maestro

| N.º | Producto | Estado documentado |
|---:|---|---|
| 1 | Kallam AgentRuntime | Instalado; versión 0.21.0 |
| 2 | Forge Orchestrator / Forge | Instalado; versión 0.1.0b16. Se contabiliza como un solo producto. |
| 3 | Ruflo | Instalado; versión 3.88.0; CLI probada |
| 4 | Animus Forge | Instalado; versión 1.8.0 |
| 5 | AgentMesh AI | Instalado; versión 0.5.0 |
| 6 | AgentBench Core | Instalado; versión 1.0.0 |
| 7 | AgentBench | Repositorio centralizado y dependencias del frontend instaladas |
| 8 | Coder Eval | Instalado; versión 0.11.7. CLI con incidencia de compatibilidad `click_type` |
| 9 | ToolBrain | Instalado; versión 0.1.4 |
| 10 | Tigerless Agent Memory | Instalado; versión 0.1.0 |
| 11 | Claude-mem | Código centralizado y dependencias de paquetes instaladas; carga efectiva pendiente |
| 12 | TencentDB Agent Memory | Repositorio centralizado; instalación de subcomponentes y dependencias en curso |
| 13 | Hindsight | Repositorio centralizado; API instalada |
| 14 | Memanto | Instalado; versión 0.3.5.dev4+g6e4e657 |
| 15 | Mem0 | Instalado; versión 2.2.1 |
| 16 | OpenViking | Instalado; versión 0.5.11.dev19 |
| 17 | Superpowers | Registrado en OpenCode; carga efectiva pendiente |
| 18 | SkillSpector | Instalado; versión 2.14.0 |
| 19 | Beads | Código centralizado y compilación completada; binario `bd` generado |
| 20 | Agent Browser | Código centralizado, dependencias instaladas y compilación Rust completada; dashboard pendiente |
| 21 | AgentShield | Instalado; versión 1.2.4; binario centralizado |
| 22 | Langfuse | Instalado y desplegado; siete contenedores y cinco volúmenes |
| 23 | TraceBrain | Instalado; versión 0.2.3 |
| 24 | Pendiente de identificar | No se ha proporcionado nombre, repositorio ni evidencia. No contabilizado como instalado. |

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

Repositorio canónico:

`components/memory/tencentdb`

Commit preventivo:

`70944f52eb50b9b756348c3683f4beef60eed3ea`

Rama: `feat/server_team`.

El cambio del lockfile de MemoryProxy quedó preservado en ese commit. La instalación de dependencias restantes continúa mediante la macroorden 47.

## 5. Criterios de clasificación

Cada producto debe pasar por estas etapas:

1. **Centralizado:** código y distribución ubicados en el laboratorio.
2. **Instalado:** dependencias, paquetes y entorno necesarios preparados.
3. **Operativo:** CLI, API o servicio representativo ejecuta correctamente.
4. **Integrado:** conectado mediante contratos y adaptadores al ecosistema correspondiente.
5. **Validado:** pruebas de interoperabilidad y regresión completadas, con evidencia registrada.

La existencia de un repositorio o de un entorno instalado no demuestra por sí sola los estados posteriores.

## 6. Arquitectura de integración

La integración seguirá la separación de responsabilidades:

- **SCC:** gobierno, autoridad, políticas, identidad y auditoría.
- **CAYU 0.28.0:** motor operativo y orquestación.
- **OpenCode:** entorno técnico, gateway, herramientas, plugins, skills y adaptadores.
- **SCC-CAYU Cockpit:** interfaz unificada de operación.

Los 23 productos identificados no se incorporarán indiscriminadamente al runtime de CAYU. Cada uno deberá justificar su función, autoridad, límites de acceso y contrato de integración. Se priorizarán las capacidades nativas de CAYU y se evitará duplicar funciones.

## 7. Estado general y trabajo pendiente

A la fecha de corte hay 23 productos distintos identificados y un elemento número 24 pendiente de identificación. Los estados individuales reflejan centralización, instalación o despliegue según la evidencia disponible; no significan que todos estén operativos e integrados.

Incidencias y pendientes conocidos:

- Coder Eval: incidencia de compatibilidad de CLI (`click_type`).
- Claude-mem y Superpowers: carga efectiva pendiente.
- Agent Browser: dashboard pendiente.
- TencentDB: dependencias restantes en proceso.
- Productos restantes: operación e integración sujetas a validación posterior.

Por instrucción de ejecución, las pruebas funcionales, builds adicionales, comprobaciones de interoperabilidad y regresión se mantienen pospuestas hasta la fase correspondiente.

## 8. Resultado esperado

La meta del laboratorio sigue siendo alcanzar 24 productos centralizados, instalados, operativos e integrados, con dependencias controladas, entornos reproducibles, contratos de integración y evidencia verificable.

El conteo de 24 solo se cerrará cuando se identifique el producto faltante y se documente su evidencia. Este registro no sustituye los informes individuales, logs ni evidencias de instalación.


## 9. Vigencia y límites de lectura — 2026-12-23

Este registro conserva la evidencia disponible al 21-12-2026. Sus estados individuales no deben presentarse como inventario actualizado al día ni como prueba de operación, integración o autorización productiva. Para cambios posteriores se debe consultar el manifiesto y los logs vigentes de `/home/arki/AGENT-COMPONENTS-LAB/` y actualizar este registro con evidencia identificable.

La arquitectura y las reglas de incorporación quedan subordinadas al documento rector `../00-SCC-CAYU-REFINAL.md` y al ADR-0003. La identificación de 23 productos distintos y un elemento 24 sin identificar se conserva como resultado del corte original; no completar el conteo mediante duplicación ni inferencia.

La presencia de un producto en este inventario no autoriza su ejecución, integración en CAYU ni acceso a datos. Se mantienen las distinciones entre centralizado, instalado, operativo, integrado y validado.
