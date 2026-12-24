# Registro de centralización e instalación de productos

**Proyecto:** AGENT-COMPONENTS-LAB  
**Directorio canónico:** `/home/arki/AGENT-COMPONENTS-LAB/`  
**Fecha de corte:** 21 de diciembre de 2026

## 1. Objetivo y arquitectura de destino

Centralizar los productos de infraestructura, agentes, orquestación, memoria, evaluación, desarrollo y observabilidad para su incorporación controlada al paquete de **Capacidades** de SCC-CAYU.

La arquitectura del ecosistema es:

**SCC (gobierno) → CAYU 0.28.0 (motor operativo y selector) → Capacidades (ejecución especializada).**

El laboratorio conserva inventario, versiones, dependencias, entornos, instalación y evidencia. No es un motor operativo ni una autoridad de gobierno.

## 2. Integración: estados independientes

Cada producto debe clasificarse en cinco estados que no se deben confundir:

1. **Centralizado:** código y distribución ubicados en el laboratorio.
2. **Instalado:** dependencias y entorno preparados.
3. **Operativo:** CLI, API o servicio representativo funciona.
4. **Integrado como capacidad:** CAYU lo invoca mediante un contrato/adaptador explícito y gobernado.
5. **Validado:** pruebas de interoperabilidad, seguridad, recuperación y regresión completadas con evidencia.

Instalar un producto no lo integra automáticamente a CAYU. Registrar una capacidad no concede permisos. SCC sigue gobernando el uso de todas las rutas.

## 3. Inventario maestro

| N.º | Producto | Estado documentado |
|---:|---|---|
| 1 | Kallam AgentRuntime | Instalado; versión 0.21.0 |
| 2 | Forge Orchestrator / Forge | Instalado; versión 0.1.0b16; un solo producto |
| 3 | Ruflo | Instalado; versión 3.88.0; CLI probada |
| 4 | Animus Forge | Instalado; versión 1.8.0 |
| 5 | AgentMesh AI | Instalado; versión 0.5.0 |
| 6 | AgentBench Core | Instalado; versión 1.0.0 |
| 7 | AgentBench | Repositorio centralizado y dependencias del frontend instaladas |
| 8 | Coder Eval | Instalado; versión 0.11.7; incidencia de compatibilidad `click_type` |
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
| 24 | Pendiente de identificar | Sin nombre, repositorio ni evidencia; no contabilizado como instalado |

El corte disponible identifica 23 productos distintos. No se duplica Forge para inflar el inventario ni se inventa un producto número 24.

## 4. Centralización

Directorio raíz: `/home/arki/AGENT-COMPONENTS-LAB/`.

La estructura organiza componentes, repositorios, entornos, toolchains, binarios, registros, informes y manifiestos. Se conserva la ubicación canónica y se evitan copias o reinstalaciones innecesarias.

## 5. Rutas potenciales de capacidades

Los productos del inventario pueden aportar capacidades a una o más rutas:

- **IK_llama.cpp:** inferencia local.
- **OpenCode:** coding, edición, terminal, MCP y herramientas de desarrollo.
- **Agentes y frameworks:** agentes especializados, skills y delegación.
- **Otros proveedores e integraciones:** APIs, modelos, servicios y herramientas.

CAYU selecciona y coordina; no se crean motores paralelos. Una herramienta puede participar en una composición de rutas, por ejemplo CAYU → agente especializado → OpenCode, o CAYU → agente → IK_llama.cpp.

## 6. Criterios de incorporación a CAYU

Antes de declarar un producto integrado:
1. Identificar su función única y solapamientos con capacidades existentes.
2. Confirmar versión, origen, licencia, dependencias y propietario.
3. Definir entradas/salidas, identidad, permisos y efectos.
4. Instalar o ejecutar en entorno aislado.
5. Crear un adaptador explícito usando interfaces públicas soportadas.
6. Aplicar límites, timeouts, cancelación, idempotencia y recuperación.
7. Registrar la capacidad en el catálogo de CAYU solo cuando exista integración real.
8. Comprobar que SCC gobierna la autorización.
9. Ejecutar pruebas de extremo a extremo y conservar evidencia.
10. Retirar duplicados solo después de verificar equivalencia, referencias y dependencias.

## 7. Despliegues y puntos de recuperación

### Langfuse
Se documentó un despliegue de siete contenedores y cinco volúmenes. La disponibilidad de los servicios no equivale a una validación funcional de extremo a extremo.

### AgentShield
Se documentó la instalación de CLI 1.2.4 y su centralización en `bin/agentshield`.

### TencentDB Agent Memory
Repositorio canónico: `components/memory/tencentdb`. Se documentó un commit preventivo `70944f52eb50b9b756348c3683f4beef60eed3ea` en la rama `feat/server_team`. La instalación de dependencias restantes estaba en curso al corte.

## 8. Regla de gobierno

Ningún producto puede crear una autoridad de gobierno paralela a SCC, actuar como motor operativo alternativo a CAYU, ejecutar efectos externos por el solo hecho de estar instalado, leer o escribir directamente las bases privadas de SCC o CAYU, ni saltarse la autorización o los límites establecidos para una operación.

**Estado:** inventario y centralización documentados. La integración individual de cada producto debe basarse en evidencia de contrato, ejecución y pruebas, no en su mera presencia en el laboratorio.
