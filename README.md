# SCC-CAYU

**Arquitectura canónica: SCC → CAYU → Capacidades.**

- **SCC** es la autoridad de gobierno: identidad, políticas, autorizaciones, límites, auditoría y aceptación.
- **CAYU 0.28.0** es el único motor operativo: interpreta tareas, selecciona y combina capacidades, coordina la ejecución y verifica resultados.
- **Capacidades** son los proveedores, runtimes, agentes, frameworks, herramientas e integraciones que CAYU utiliza.

CAYU elige qué capacidad utilizar según la tarea, las capacidades disponibles, sus restricciones y la autorización de SCC. Las capacidades no constituyen motores operativos ni autoridades de gobierno paralelas.

## Rutas de capacidades

A. **IK_llama.cpp:** inferencia local de modelos/GPU.  
B. **OpenCode:** coding, edición de código, terminal, MCP y herramientas de desarrollo.  
C. **Agentes y frameworks:** agentes especializados, skills y delegación.  
D. **Otros proveedores e integraciones:** modelos/API externos, servicios y herramientas.

Las rutas se pueden combinar. Por ejemplo: CAYU → OpenCode → IK_llama.cpp, o CAYU → agente especializado → proveedor externo. OpenCode no es un intermediario obligatorio de inferencia e IK_llama.cpp no es el único backend.

## Estado de implementación

La arquitectura objetivo no equivale a integración completa. El scaffold actual registra un proveedor de modelo por proceso; la conexión IK_llama.cpp se puede configurar mediante el adaptador genérico OpenAI-compatible de CAYU. La selección dinámica y composición entre rutas debe implementarse sobre interfaces públicas verificadas de CAYU 0.28.0, sin crear un segundo motor ni un router competidor.

Consulta [Arquitectura SCC → CAYU → Capacidades](docs/ARCHITECTURE-SCC-CAYU-CAPABILITIES.md) y [Configuración del proveedor IK_llama.cpp](docs/IK-LLAMA-PROVIDER.md).

## Versiones y entorno

- CAYU está fijado a `0.28.0`.
- No actualizar sin revisar release notes, lockfile, compatibilidad de almacenamiento y pruebas.
- Python 3.14 es el runtime preferido del host.
- La aplicación se genera desde el scaffold oficial de CAYU 0.28.0; no se copian internals del framework.

## Validación

Desde la raíz del repositorio:

```bash
bash scripts/bootstrap.sh
bash scripts/validate.sh
```

Una validación del scaffold no demuestra inferencia real. La aceptación debe distinguir estructura, tests, conexión de proveedor, inferencia real, persistencia, autorización y aislamiento.

## Documentación principal

- [Arquitectura SCC → CAYU → Capacidades](docs/ARCHITECTURE-SCC-CAYU-CAPABILITIES.md)
- [Selector y catálogo de capacidades CAYU](docs/CAYU-CAPABILITY-SELECTOR.md)\n- [Configuración del proveedor IK_llama.cpp](docs/IK-LLAMA-PROVIDER.md)
- [ADR-0003: Integración gobernada de componentes](docs/adr/ADR-0003-governed-external-components.md)
- [Contrato de integración SCC–CAYU](docs/SCC-CAYU-INTEGRATION-CONTRACT.md)
- [Registro de instalación de componentes](docs/INSTALLATION-REGISTER-24-PRODUCTS.md)
- [CAYU 0.28.0 upstream](docs/UPSTREAM.md)

## Seguridad

- SCC conserva la autoridad de gobierno.
- Ninguna capacidad obtiene permisos por estar instalada o registrada.
- Secretos fuera de Git y acceso mínimo.
- No exponer servicios locales a la LAN sin autenticación y transporte protegido.
- No ejecutar efectos externos sin autorización.
- No modificar ni sustituir servicios activos del host sin reconciliar primero su configuración.
