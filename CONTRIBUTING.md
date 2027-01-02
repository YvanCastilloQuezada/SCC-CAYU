# Contribuir a SCC-CAYU

## Autoridad y alcance

SCC gobierna; CAYU 0.28.0 ejecuta. No se aceptan motores, workers, registries, stores ni dispatchers paralelos. Antes de cambiar un contrato, identifica su propietario canónico y revisa `GOVERNANCE.md`, `docs/WORLD_CLASS_ENGINEERING_ROADMAP.md` y la reconciliación P4–P10.

## Entorno

- Usa la versión de Python y `uv.lock` declarados por el paquete que modificas.
- No regeneres ni sustituyas locks manualmente para resolver incompatibilidades; sincroniza dependencias declaradas y explica el cambio.
- No uses secretos reales en pruebas, fixtures, logs ni capturas.
- No ejecutes efectos productivos ni habilites workers/autoridades por una prueba local.

## Validación

Ejecuta al menos la suite del paquete afectado y sus pruebas de integración dependientes:

```bash
cd packages/scc_governance && uv sync --extra test && uv run --extra test python -m pytest -q
cd packages/opc_agents && uv sync --extra test && uv run python -m pytest -q
cd cayu-app && uv sync && uv run python -m cayu check --fail-on warning --json && uv run python -m pytest -q
```

No es necesario ejecutar todos los comandos si el cambio está estrictamente aislado, pero el PR debe explicar el alcance y adjuntar evidencia de la suite correspondiente. CI es la fuente de validación compartida.

## Pull requests

Describe el problema, la decisión, el contrato afectado, migración/compatibilidad, riesgos, rollback y evidencia. Distingue unit, contract, integration, multi-process y E2E. Indica explícitamente lo que no se probó. No afirmes producción, cobertura total, Zero Trust completo ni E2E completo sin evidencia del mismo SHA.

## Extensiones

Toda extensión debe declarar contrato/version, owner, entradas/salidas, permisos, ciclo de vida, compatibilidad, errores, evidencia y pruebas de conformidad. Debe integrarse por un punto de extensión existente y no introducir autoridad ni runtime paralelo. Consulta [Extension Conformance Policy](docs/EXTENSION_CONFORMANCE_POLICY.md).
