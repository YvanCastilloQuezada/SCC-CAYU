# IK_llama.cpp como capacidad de inferencia local

CAYU 0.28.0 puede consumir IK_llama.cpp a través de su API HTTP compatible con OpenAI Chat Completions. Esta conexión utiliza el adaptador de proveedor genérico de CAYU; no instala ni inicia procesos llama-server y no administra GPU, modelos o servicios systemd.

## Configuración explícita

Ejemplo para el servicio local de 3060:

```bash
CAYU_PROVIDER=ik-llama
IK_LLAMA_BASE_URL=http://127.0.0.1:11810/v1
CAYU_MODEL=<model-id-returned-by-the-selected-v1-models-endpoint>
```

Para seleccionar el endpoint local alternativo, configura `IK_LLAMA_BASE_URL=http://127.0.0.1:11811/v1` y utiliza el identificador que ese endpoint publique. No se debe asumir que el ID del modelo coincide con el nombre del archivo GGUF.

Si el servidor requiere autenticación, configura `IK_LLAMA_API_KEY` fuera de Git. En servidores loopback sin autenticación puede omitirse.

## Comprobaciones

1. Consultar `GET /health` y `GET /v1/models` del endpoint elegido.
2. Copiar exactamente el identificador publicado en `CAYU_MODEL`.
3. Configurar las tres variables en el entorno de CAYU.
4. Ejecutar los tests de configuración y después una inferencia real acotada.
5. Registrar endpoint, modelo, versión del servidor, resultado y consumo de recursos sin guardar secretos.

Una respuesta HTTP 200 en `/health` solo demuestra disponibilidad del proceso, no inferencia funcional.

## Límites actuales

- El scaffold registra un proveedor por proceso de aplicación y aplica ese proveedor al agente registrado.
- Esta implementación habilita una ruta IK_llama.cpp seleccionada explícitamente.
- No constituye todavía un selector dinámico que combine IK_llama.cpp, OpenCode, agentes/frameworks y proveedores externos dentro de una misma operación.
- No altera la configuración actual del servidor ni sustituye los procesos que ya estén ejecutándose.
- La selección/composición de capacidades debe implementarse sobre interfaces públicas de CAYU 0.28.0 y mantenerse subordinada a las restricciones de SCC.
