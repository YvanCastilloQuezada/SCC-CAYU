# ADR-0001 - CAYU es el motor, SCC es el gobierno

- **Estado:** Aceptado
- **Fecha:** 2026-12-17
- **Contexto:** primer despliegue limpio de SCC-CAYU sobre CAYU 0.28.0

## Decision

- **CAYU 0.28.0** es el unico motor operativo: agentes, modelos, tareas,
  workers, memoria, conocimiento, herramientas, sesiones, presupuestos
  tecnicos (tokens/costo), evaluaciones, aprobaciones, recuperacion.
- **SCC** es la capa de gobierno: estrategia y cartera, formulacion y
  viabilidad, diseno y planificacion, produccion y ejecucion (gobierno),
  comercializacion y lanzamiento, operacion y evolucion.
- **Ninguno duplica responsabilidades del otro.** CAYU ejecuta; SCC gobierna;
  el usuario conserva la autoridad sobre decisiones criticas.
- **Desacoplamiento obligatorio:** CAYU opera si SCC esta detenido; SCC
  conserva proyectos/decisiones/presupuestos si CAYU esta detenido.
- SCC **no** accede directamente a la base interna de CAYU; se conecta por
  interfaces autenticadas y contratos estables.

## Consecuencias

- El Model Registry de modelos locales vive en SCC como modulo de gobierno
  (descubrir, registrar, calibrar, comparar). El catalogo oficial de CAYU
  (maintenance/model_catalog/) no se toca.
- Docker y la integracion SCC completa se posponen hasta conocer los
  requisitos reales.
