# Descubrimiento local de componentes

## Alcance

El repositorio GitHub contiene una línea base documental. Para determinar dónde están realmente los componentes se requiere ejecutar un escaneo en el Ubuntu del usuario. Esta sesión no tiene acceso directo al filesystem local.

## Rutas conocidas antes del escaneo

El registro recuperado confirma estas rutas dentro de `/home/arki/AGENT-COMPONENTS-LAB`:

- `components/evaluation/coder-eval`
- `components/memory/claude-mem`
- `components/memory/tencentdb`
- `components/development/superpowers`

No se deben extrapolar las demás rutas a partir de sus nombres o estados de instalación.

## Repositorios remotos confirmados

- Coder Eval: `https://github.com/UiPath/coder_eval.git`
- Claude-mem: `https://github.com/thedotmack/claude-mem.git`
- TencentDB Agent Memory: `https://github.com/TencentCloud/TencentDB-Agent-Memory.git`
- Superpowers: `https://github.com/obra/superpowers.git`

Los remotos de otros productos deben recuperarse de los clones locales o de sus registros originales.

## Procedimiento seguro

1. Ejecutar el escáner local sobre `/home/arki/AGENT-COMPONENTS-LAB`, `~/Descargas` y los directorios de trabajo que se indiquen explícitamente.
2. Detectar repositorios Git, nombres, remotos, rama, commit y estado de cambios.
3. Buscar marcadores de proyecto (README, pyproject.toml, package.json, Cargo.toml, go.mod, etc.).
4. Asociar coincidencias por nombre y remoto, no solo por similitud textual.
5. Registrar rutas duplicadas y posibles forks sin fusionarlas.
6. Generar JSON y Markdown con timestamp, sin mover, clonar, instalar, ejecutar componentes ni borrar archivos.
7. Revisar manualmente coincidencias ambiguas antes de declarar una ubicación canónica.

## Resultado esperado

- rutas locales verificadas;
- URL remota y nombre de remoto;
- rama y commit;
- árbol limpio/modificado/no determinable;
- marcadores de proyecto;
- coincidencias duplicadas;
- confianza y razón de asociación;
- elementos no localizados.

La ejecución del escáner es necesaria para cerrar el inventario físico. No equivale a una evaluación funcional.
