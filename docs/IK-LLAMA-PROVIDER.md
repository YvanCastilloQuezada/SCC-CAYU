# IK_llama.cpp como capacidad de inferencia local

CAYU 0.28.0 consume IK_llama.cpp a través de su API HTTP compatible con OpenAI Chat Completions. Esta conexión utiliza el adaptador de proveedor genérico de CAYU; no instala ni inicia procesos llama-server y no administra GPU, modelos o servicios systemd.

## Despliegue dual-GPU establecido

La operación OPC de CAYU dispone de dos proveedores independientes, no de un único proveedor global:

| GPU | Dispositivo CUDA | Endpoint | Modelo asignado |
|---|---:|---|---|
| RTX 3060 12 GB | CUDA0 | `http://127.0.0.1:11810/v1` | Gemma 4 12B Q4_K_M |
| RTX A400 4 GB | CUDA1 | `http://127.0.0.1:11811/v1` | Gemma E2B Q6_K |

Los dos servidores son instancias independientes de `ik_llama.cpp` v5413. No se suman las VRAM y no se carga un mismo modelo repartido entre las GPU.

Para la operación de oportunidad, CAYU registra ambos proveedores mediante `cayu-app/agents/opportunity_gpu_registration.py`:

```bash
SCC_OPC_GPU3060_BASE_URL=http://127.0.0.1:11810/v1
SCC_OPC_GPU3060_MODEL=<exact-id-from-11810-v1-models>
SCC_OPC_GPU_A400_BASE_URL=http://127.0.0.1:11811/v1
SCC_OPC_GPU_A400_MODEL=<exact-id-from-11811-v1-models>
```

Los identificadores deben copiarse exactamente de `data[].id` en cada respuesta `GET /v1/models`. El registro asigna agentes a cada proveedor; el preflight comprueba ambos modelos antes de reclamar una tarea. La afinidad física CUDA se establece en los procesos `llama-server`, no se deduce del número de puerto ni se controla desde el adaptador Python.

## Configuración del proveedor genérico de un proceso

Para pruebas o ejecución de un único agente, el adaptador genérico puede configurarse explícitamente:

```bash
CAYU_PROVIDER=ik-llama
IK_LLAMA_BASE_URL=http://127.0.0.1:11810/v1
CAYU_MODEL=<model-id-returned-by-the-selected-v1-models-endpoint>
```

El endpoint alternativo es `http://127.0.0.1:11811/v1`; se debe utilizar el ID publicado por ese endpoint. No se debe asumir que el ID del modelo coincide con el nombre del archivo GGUF.

Si el servidor requiere autenticación, configura `IK_LLAMA_API_KEY` fuera de Git. En servidores loopback sin autenticación puede omitirse.

## Comprobaciones

1. Consultar `GET /health` y `GET /v1/models` de ambos endpoints.
2. Verificar la correspondencia endpoint/GPU con `nvidia-smi`.
3. Copiar exactamente los identificadores publicados y configurar las variables correspondientes.
4. Ejecutar los tests de configuración y después inferencias reales acotadas contra ambos modelos.
5. Registrar endpoint, ID de modelo, versión del servidor, resultado y consumo de recursos sin guardar secretos.

Una respuesta HTTP 200 en `/health` solo demuestra disponibilidad del proceso, no inferencia funcional ni afinidad GPU correcta.

## Límites

- El adaptador genérico `CAYU_PROVIDER=ik-llama` selecciona un proveedor para un proceso de aplicación; no representa por sí solo el despliegue dual.
- La operación OPC utiliza el registro dual de `opportunity_gpu_registration.py` y las asignaciones explícitas de roles.
- El registro de dos proveedores no demuestra por sí solo que ambas GPU estén ejecutando inferencia; eso requiere prueba viva y telemetría de procesos/GPU.
- La selección/composición de capacidades se mantiene subordinada a las restricciones y autorizaciones de SCC.
