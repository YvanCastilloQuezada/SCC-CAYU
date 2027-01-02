# Informe de integración de las 23 capacidades de OpenCode

Fuente: `docs/OPENCODE-23-CAPABILITIES-CONNECTION-MATRIX.md`

| Capacidad | Mecanismo clasificado | Estado | Acción requerida |
|---|---|---|---|
| 1. Regla de trabajo | unknown | no declarado en matriz | Revisar manualmente; mecanismo no clasificado |
| 2. Inventario de mecanismos por capacidad | mcp | no declarado en matriz | Registrar en opencode.json (mcp) y probar descubrimiento/invocación |
| 3. Los siete candidatos que merecen verificación prioritaria | mcp | no declarado en matriz | Registrar en opencode.json (mcp) y probar descubrimiento/invocación |
| 4. Conciliación del conjunto de 23 | unknown | no declarado en matriz | Revisar manualmente; mecanismo no clasificado |
| 5. Fuentes primarias de mecanismos | mcp | no declarado en matriz | Registrar en opencode.json (mcp) y probar descubrimiento/invocación |
| 6. Próxima secuencia | unknown | no declarado en matriz | Revisar manualmente; mecanismo no clasificado |
| 7. Hallazgos adicionales de investigación upstream (23-12-2026) | mcp | no declarado en matriz | Registrar en opencode.json (mcp) y probar descubrimiento/invocación |
| Fuentes primarias nuevas | sdk | no declarado en matriz | Evaluar adaptador o invocación controlada; no es MCP/plugin nativo |
| 8.1 La dirección de conexión importa | mcp | no declarado en matriz | Registrar en opencode.json (mcp) y probar descubrimiento/invocación |
| 8.2 AgentBench: nueva pista, todavía sin atribución al artefacto instalado | sdk | no declarado en matriz | Evaluar adaptador o invocación controlada; no es MCP/plugin nativo |
| 8.3 Regla de certificación por capacidad | mcp | no declarado en matriz | Registrar en opencode.json (mcp) y probar descubrimiento/invocación |
| Fuentes adicionales | mcp | no declarado en matriz | Registrar en opencode.json (mcp) y probar descubrimiento/invocación |
| 9. Compatibilidad de configuración por versión de OpenCode | unknown | no declarado en matriz | Revisar manualmente; mecanismo no clasificado |
| 10. Evidencia observada del host OpenCode (aportada por el usuario, 23-12-2026) | mcp | no declarado en matriz | Registrar en opencode.json (mcp) y probar descubrimiento/invocación |
| Interpretación estricta | unknown | no declarado en matriz | Revisar manualmente; mecanismo no clasificado |
| Estado provisional de conectividad | mcp | no declarado en matriz | Registrar en opencode.json (mcp) y probar descubrimiento/invocación |
| 11. Auditoría de configuración local y compatibilidad OpenCode V2 (24-12-2026) | unknown | no declarado en matriz | Revisar manualmente; mecanismo no clasificado |
| 11.1 Evidencia aportada por el host | unknown | no declarado en matriz | Revisar manualmente; mecanismo no clasificado |
| 11.2 Estados actualizados (sin inferir carga) | unknown | no declarado en matriz | Revisar manualmente; mecanismo no clasificado |
| 11.3 Compatibilidad crítica de OpenCode V2 | mcp | no declarado en matriz | Registrar en opencode.json (mcp) y probar descubrimiento/invocación |
| 11.4 Duplicación a resolver, no a perpetuar | mcp | no declarado en matriz | Registrar en opencode.json (mcp) y probar descubrimiento/invocación |
| 11.5 Conteo conservador | unknown | no declarado en matriz | Revisar manualmente; mecanismo no clasificado |

## Borrador de configuración MCP (NO aplicar sin verificar)
```json
{
  "mcp": {
    "2.-inventario-de-mecanismos-por-capacidad": {
      "type": "local",
      "command": [
        "<PENDIENTE: comando MCP de 2. Inventario de mecanismos por capacidad>"
      ],
      "enabled": false
    },
    "3.-los-siete-candidatos-que-merecen-verificación-prioritaria": {
      "type": "local",
      "command": [
        "<PENDIENTE: comando MCP de 3. Los siete candidatos que merecen verificación prioritaria>"
      ],
      "enabled": false
    },
    "5.-fuentes-primarias-de-mecanismos": {
      "type": "local",
      "command": [
        "<PENDIENTE: comando MCP de 5. Fuentes primarias de mecanismos>"
      ],
      "enabled": false
    },
    "7.-hallazgos-adicionales-de-investigación-upstream-(23-12-2026)": {
      "type": "local",
      "command": [
        "<PENDIENTE: comando MCP de 7. Hallazgos adicionales de investigación upstream (23-12-2026)>"
      ],
      "enabled": false
    },
    "8.1-la-dirección-de-conexión-importa": {
      "type": "local",
      "command": [
        "<PENDIENTE: comando MCP de 8.1 La dirección de conexión importa>"
      ],
      "enabled": false
    },
    "8.3-regla-de-certificación-por-capacidad": {
      "type": "local",
      "command": [
        "<PENDIENTE: comando MCP de 8.3 Regla de certificación por capacidad>"
      ],
      "enabled": false
    },
    "fuentes-adicionales": {
      "type": "local",
      "command": [
        "<PENDIENTE: comando MCP de Fuentes adicionales>"
      ],
      "enabled": false
    },
    "10.-evidencia-observada-del-host-opencode-(aportada-por-el-usuario,-23-12-2026)": {
      "type": "local",
      "command": [
        "<PENDIENTE: comando MCP de 10. Evidencia observada del host OpenCode (aportada por el usuario, 23-12-2026)>"
      ],
      "enabled": false
    },
    "estado-provisional-de-conectividad": {
      "type": "local",
      "command": [
        "<PENDIENTE: comando MCP de Estado provisional de conectividad>"
      ],
      "enabled": false
    },
    "11.3-compatibilidad-crítica-de-opencode-v2": {
      "type": "local",
      "command": [
        "<PENDIENTE: comando MCP de 11.3 Compatibilidad crítica de OpenCode V2>"
      ],
      "enabled": false
    },
    "11.4-duplicación-a-resolver,-no-a-perpetuar": {
      "type": "local",
      "command": [
        "<PENDIENTE: comando MCP de 11.4 Duplicación a resolver, no a perpetuar>"
      ],
      "enabled": false
    }
  }
}
```

## Plugins pendientes de verificar

## Tareas PENDIENTES (requieren verificación humana/runtime)
- **1. Regla de trabajo**: clasificación manual
- **2. Inventario de mecanismos por capacidad**: verificar runtime MCP
- **3. Los siete candidatos que merecen verificación prioritaria**: verificar runtime MCP
- **4. Conciliación del conjunto de 23**: clasificación manual
- **5. Fuentes primarias de mecanismos**: verificar runtime MCP
- **6. Próxima secuencia**: clasificación manual
- **7. Hallazgos adicionales de investigación upstream (23-12-2026)**: verificar runtime MCP
- **Fuentes primarias nuevas**: evaluar SDK/API
- **8.1 La dirección de conexión importa**: verificar runtime MCP
- **8.2 AgentBench: nueva pista, todavía sin atribución al artefacto instalado**: evaluar SDK/API
- **8.3 Regla de certificación por capacidad**: verificar runtime MCP
- **Fuentes adicionales**: verificar runtime MCP
- **9. Compatibilidad de configuración por versión de OpenCode**: clasificación manual
- **10. Evidencia observada del host OpenCode (aportada por el usuario, 23-12-2026)**: verificar runtime MCP
- **Interpretación estricta**: clasificación manual
- **Estado provisional de conectividad**: verificar runtime MCP
- **11. Auditoría de configuración local y compatibilidad OpenCode V2 (24-12-2026)**: clasificación manual
- **11.1 Evidencia aportada por el host**: clasificación manual
- **11.2 Estados actualizados (sin inferir carga)**: clasificación manual
- **11.3 Compatibilidad crítica de OpenCode V2**: verificar runtime MCP
- **11.4 Duplicación a resolver, no a perpetuar**: verificar runtime MCP
- **11.5 Conteo conservador**: clasificación manual

## Reglas que este script respeta
- No instala paquetes ni servicios.
- No modifica CAYU 0.28.0 ni crea handlers paralelos.
- No declara integración sin prueba de runtime.
- Las entradas MCP se generan con `enabled: false` hasta verificación.