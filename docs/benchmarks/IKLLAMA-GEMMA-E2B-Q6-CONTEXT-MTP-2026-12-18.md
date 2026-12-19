# Registro técnico: Gemma 4 E2B Q6 en ik_llama.cpp — pruebas 8K, 32K y 64K con MTP

**Fecha de ejecución:** 18 de diciembre de 2026 (fecha del host en los registros compartidos)  
**Host:** `Arki-001`  
**Repositorio/runtime local:** `/home/arki/ik_llama.cpp`  
**Binario:** `build-ik-cuda86/bin/llama-server`  
**Versión registrada:** ik_llama.cpp 5413, commit `528fc2ab`, CUDA arch 86, CUDA 13.5.37, GCC 15.2 Release.

## 1. Objetivo

Evaluar el comportamiento de Gemma 4 E2B cuantizado Q6_K en la NVIDIA RTX A400 (4 GB), usando `ik_llama.cpp` y speculative decoding MTP, al aumentar el contexto de 8K a 32K y 64K.

La RTX 3060 (12 GB) mantiene un servicio independiente de Gemma 4 12B en el puerto 11810. No forma parte de la prueba E2B y no se debe detener ni reconfigurar para repetir estos ensayos.

## 2. Hardware y asignación de GPU

| Recurso | Identificación | Uso en esta prueba |
|---|---|---|
| GPU física 0 según `nvidia-smi` | NVIDIA RTX A400, PCI `03:00.0`, 4,094 MiB | Gemma E2B |
| GPU física 1 según `nvidia-smi` | NVIDIA GeForce RTX 3060, PCI `04:00.0`, 12,288 MiB | Servicio Gemma 12B independiente; no tocar |
| RAM del host | Aproximadamente 92 GiB | Memoria del sistema |

**Importante sobre la numeración CUDA:** el proceso E2B se inicia con `CUDA_VISIBLE_DEVICES=1`; con ese filtrado, la A400 queda expuesta al proceso como `CUDA0`. No sumar la VRAM de ambas GPU ni usar multi-GPU en esta configuración.

Driver observado: NVIDIA 595.112.07. `nvidia-smi` reportó CUDA 13.2.

## 3. Modelos y rutas

Modelo principal:

`/home/arki/ARE-AI-MODEL-LAB-C5.1-GIT/models/GEMMA-Q6/GEMMA-E2B-Q6/google_gemma-4-E2B-it-Q6_K.gguf`

Modelo draft MTP:

`/home/arki/ARE-AI-MODEL-LAB-C5.1-GIT/models/GEMMA-Q6/GEMMA-E2B-Q6/MTP/gemma-4-E2B-it-assistant-F16.gguf`

## 4. Configuración de servidor validada a 64K

Puerto: `11811`  
PID observado: `70819`  
Log: `/home/arki/ik_llama.cpp/logs/gemma-e2b-mtp-64k-full-gpu.log`

```bash
CUDA_VISIBLE_DEVICES=1 nohup "$BIN" \
  --model "$MODEL" \
  --model-draft "$MTP" \
  --spec-type "mtp:n_max=1,p_min=0.0" \
  --host 127.0.0.1 \
  --port 11811 \
  --device CUDA0 \
  --gpu-layers 99 \
  --gpu-layers-draft 99 \
  --ctx-size 65536 \
  --parallel 1 \
  --batch-size 128 \
  --ubatch-size 32 \
  --attention-max-batch 64 \
  --flash-attn on \
  --jinja \
  --reasoning off \
  --reasoning-effort none \
  --reasoning-budget 0 \
  --reasoning-format none \
  --temp 0.0 --top-p 0.95 --top-k 64 \
  --memory \
  > "$LOG" 2>&1 &
```

No se incluyen aquí las asignaciones de `BIN`, `MODEL`, `MTP` y `LOG`, que corresponden a las rutas indicadas en la sección anterior.

### Evidencia de arranque a 64K

- Health endpoint: `{"status":"ok","slots_idle":1,"slots_processing":0}`
- Modelo principal: `offloaded 36/36 layers to GPU`
- KV cache: `CUDA0 KV buffer size = 1152.00 MiB`
- Modelo MTP: `offloaded 5/5 layers to GPU`
- Estado MTP: `MTP context ready (n_ctx=65536, constant_draft_positions=true)`
- Memoria total A400 observada: `3391 MiB / 4094 MiB`
- Memoria atribuida al proceso `llama-server`: `3312 MiB`
- Temperatura A400 observada: 47 °C
- No se observó error de asignación CUDA en el arranque compartido.

**Resultado:** carga satisfactoria de E2B y MTP con todas las capas en la A400 y contexto configurado a 65,536 tokens.

## 5. Protocolo de benchmark de generación

Se envió una petición no streaming a:

`http://127.0.0.1:11811/v1/chat/completions`

Prompt común:

> Desarrolla un análisis técnico sobre arquitectura de software: relaciones entre componentes, genealogía del código, trazabilidad de modificaciones, validación de dependencias y procedencia Git. Explica fundamentos, procedimientos, ventajas, limitaciones, riesgos y ejemplos de implementación.

Parámetros comunes:
- `temperature: 0`
- `max_tokens: 4096`
- `stream: false`

El prompt fue corto (61 tokens en las tres mediciones). El modelo terminó por `stop` tras generar 2,109 tokens. Por tanto, esta prueba mide principalmente decodificación con prompt corto; **no es una prueba de prefill de contexto largo ni demuestra comprensión efectiva de documentos de 64K**.

## 6. Resultados comparativos

| Métrica | 8K | 32K | 64K |
|---|---:|---:|---:|
| Contexto configurado | 8,192 | 32,768 | 65,536 |
| HTTP | 200 | 200 | 200 |
| Tiempo HTTP (s) | 63.194 | 63.772 | 64.032 |
| Prompt tokens | 61 | 61 | 61 |
| Completion tokens | 2,109 | 2,109 | 2,109 |
| Decode (tok/s) | 33.422 | 33.177 | 33.045 |
| Prompt (tok/s) | 951.237 | 326.058 | 306.810 |
| MTP propuestos | 1,348 | 1,348 | 1,348 |
| MTP aceptados | 760 | 760 | 760 |
| Aceptación MTP | 56.38% | 56.38% | 56.38% |
| `n_past` | 2,169 | 2,169 | 2,169 |
| Finalización | stop | stop | stop |

### Lectura de resultados

- La velocidad de decodificación pasó de 33.422 tok/s (8K) a 33.045 tok/s (64K), una diferencia aproximada de -1.13%.
- Entre 32K y 64K, la diferencia de decodificación fue aproximadamente -0.40%.
- La aceptación MTP observada fue idéntica: 760/1,348 = 56.38%.
- La velocidad de prompt no debe compararse como evidencia concluyente de coste de prefill a contextos largos: el prompt utilizado tuvo solo 61 tokens y las mediciones se realizaron en ejecuciones distintas.
- La igualdad en número de tokens generados y aceptación MTP no demuestra igualdad de calidad semántica; las respuestas deben evaluarse por contenido si se desea comparar calidad.

**Conclusión limitada al ensayo:** aumentar el contexto configurado hasta 64K no produjo una caída relevante de la velocidad de decodificación en esta prueba corta. No se ha demostrado todavía rendimiento con una entrada real de 50K–60K tokens.

## 7. Intento de 96K + MTP y causa del fallo

Se intentó iniciar E2B Q6 + MTP con `--ctx-size 98304`, manteniendo todas las capas en GPU. El log compartido mostró:

```text
CUDA0: using device CUDA0 - 3646 MiB free
llm_load_tensors: offloaded 36/36 layers to GPU
llm_load_tensors: CUDA0 buffer size = 1865.32 MiB
llama_kv_cache_init: CUDA0 KV buffer size = 1728.00 MiB
llama_init_from_model: CUDA0 compute buffer size = 32.19 MiB
CUDA0: using device CUDA0 - 4 MiB free
ggml_backend_cuda_buffer_type_alloc_buffer: allocating 149.27 MiB on device 0: cudaMalloc failed: out of memory
Failed to allocate buffer type CUDA0
llama_model_load: error loading model: unable to allocate backend buffer
common_speculative_load_draft_model: failed to load draft model ...
```

Diagnóstico: el modelo principal y la KV cache consumieron prácticamente toda la VRAM disponible; al cargar el buffer MTP de 149.27 MiB solo quedaban 4 MiB libres. El intento 96K + MTP con descarga completa a la A400 falló por falta de VRAM.

**No se ha probado aquí 96K sin MTP.** No debe registrarse como imposible en términos absolutos; solo está demostrado el fallo de 96K con esta configuración de MTP y descarga completa.

## 8. Decisión técnica provisional

- Configuración de referencia actual para E2B Q6 en A400: **64K + MTP, todas las capas en GPU**.
- 8K y 32K también arrancaron y fueron medidos.
- 96K + MTP no cabe con la configuración de descarga completa probada.
- Mantener aislado el servicio Gemma 12B de la RTX 3060 (puerto 11810, PID conocido 48775 en el momento de la prueba). No detenerlo ni reiniciarlo durante los ensayos E2B.
- Esta decisión es provisional hasta completar pruebas con contexto largo real y evaluación de calidad.

## 9. Próxima fase: evaluación de contexto largo

Diseñar una prueba controlada con una entrada de aproximadamente 50K tokens (y luego ampliar hacia 60K si cabe):

1. Crear un corpus sintético determinista con 10 identificadores y valores únicos.
2. Distribuir las evidencias en distintas posiciones del contexto, incluyendo inicio, centro y final.
3. Insertar distractores y datos similares para evitar una recuperación trivial.
4. Preguntar por los identificadores y sus valores exactos, sin revelar su ubicación.
5. Evaluar exactitud por campo, omisiones, falsas asociaciones y citas/evidencias.
6. Registrar tokens de prompt, tiempo de prefill, velocidad de prompt, tiempo de generación, decode tok/s, uso de VRAM, `n_ctx`, `n_past` y datos MTP.
7. Separar tres dimensiones: recuperación exacta, razonamiento relacional y síntesis documental.
8. Repetir en condiciones equivalentes para comparar con el servicio Gemma 12B de 96K, sin alterar su proceso.

La prueba sintética de recuperación solo mide recuperación bajo ese diseño; no sustituye una evaluación de comprensión de repositorios o documentos reales.

## 10. Comandos de verificación posteriores

```bash
curl -sS --max-time 5 http://127.0.0.1:11811/health

grep -Ei "n_ctx=|offloaded .*layers|KV buffer|out of memory|failed|error" \
  /home/arki/ik_llama.cpp/logs/gemma-e2b-mtp-64k-full-gpu.log | tail -60

nvidia-smi
```

## 11. Estado de evidencia

Este documento consolida los comandos y salidas compartidos en la sesión. No representa una auditoría independiente del host ni verifica el estado actual de los procesos después de la fecha de las capturas. Los resultados de benchmark son mediciones reportadas por el servidor y el cliente compartidos por el operador.

---
**Identificador sugerido del registro:** `IKLLAMA-GEMMA-E2B-Q6-CONTEXT-MTP-2026-12-18`  
**Título sugerido de commit:** `docs: record Gemma E2B Q6 8K-64K MTP benchmarks`
