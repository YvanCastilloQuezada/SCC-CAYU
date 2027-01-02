# Presupuesto de contexto del modelo Gemma local

## Alcance

Esta configuración aplica exclusivamente al proveedor CAYU registrado como
`ik_llama` y al modelo cuyo identificador coincide con el valor configurado en
`CAYU_MODEL`. No cambia la versión de CAYU: el contrato de ejecución permanece
en **CAYU 0.28.0**.

## Evidencia del runtime

Inspección del proceso `llama-server` y del endpoint local `/v1/models`:

- Modelo expuesto: `gemma-4-12B-it-Q4_K_M.gguf` (identificador completo igual a
  `CAYU_MODEL`).
- Argumento del servidor: `--ctx-size 32768`.
- `max_model_len`: 32768.
- `context_window`: 32768.
- `max_context_window`: 32768.
- `n_ctx_train`: 262144. Este es un metadato de entrenamiento y **no** el
  contexto efectivo configurado en el servidor.
- Endpoint: `http://127.0.0.1:11810/v1`.
- Proveedor registrado: `ik_llama`.

## Límite de salida

SCC-CAYU fija `max_tokens=4096` como **techo operativo por solicitud** para
este proveedor. Es una decisión de configuración de la aplicación, no una
afirmación de que 4096 sea el máximo nativo del modelo o del servidor.

El límite se resuelve desde el proveedor efectivo del agente, también cuando el registro recibe un `provider_override`; así se evita conservar opciones locales al cambiar a otro proveedor o perderlas al cambiar desde otro proveedor al adaptador `ik_llama`.

El límite se aplica a:

1. Las solicitudes normales del agente, mediante
   `AgentSpec.provider_options["ik_llama"]["max_tokens"]`.
2. Las solicitudes del resumidor de contexto, mediante las opciones de
   `ModelCompactor`.

El catálogo registra 4096 como límite de salida efectivo para que el cálculo de
presupuesto de CAYU 0.28.0 reserve espacio para la respuesta. Si se cambia el
techo operativo, deben actualizarse conjuntamente el catálogo y las opciones
del agente, y ejecutarse las pruebas de presupuesto.

## Políticas que consumen el catálogo

El catálogo local se incorpora al catálogo predeterminado de CAYU sin sustituir
los modelos de otros proveedores. Lo consumen ambas políticas:

- Compactación preventiva: `build_compaction_policy`.
- Recuperación ante overflow: `build_context_overflow_policy`.

Las políticas de otros proveedores conservan el comportamiento predeterminado
de CAYU, incluido el catálogo servido cuando corresponda.

## Límites de la evidencia

Esta evidencia acredita la configuración local inspeccionada y la inferencia
real de preflight comunicada por el operador. No acredita por sí sola:

- que los nueve especialistas hayan ejecutado tareas reales;
- que A7 haya ensamblado y publicado los once artefactos;
- que el E2E empresarial integral haya terminado;
- que 4096 sea el máximo nativo de generación de Gemma.

La aceptación de esas capacidades requiere evidencia independiente del flujo
real, no solamente pruebas unitarias ni el preflight del modelo.
