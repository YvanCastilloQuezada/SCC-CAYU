# Calculadora científica AEC — incremento funcional 1

**Proyecto:** REQ-AEC-CALCULATOR-001  
**Ruta:** A — producto nuevo  
**Ubicación de la primera interfaz:** `cayu-app/web/src/agent/aec-calculator.tsx`  
**Motor:** `cayu-app/web/src/agent/aec-calculator-engine.ts`

## Implementación incorporada

Se añadió una página React al frontend web existente de CAYU y se registró en la navegación del agente como **AEC Calculator**.

### Motor de expresiones

- Parser recursivo propio; no usa `eval()` ni `Function()`.
- Aritmética, paréntesis, potencias, trigonometría, logaritmos, exponencial, raíz cuadrada y valor absoluto.
- Constantes `pi` y `e`.
- Variables para evaluación de funciones.
- Límite de longitud y cantidad de tokens.
- Errores explícitos para variables desconocidas, magnitudes incompatibles y resultados no finitos.

### Magnitudes y unidades iniciales

El motor representa magnitudes mediante exponentes de longitud, masa y tiempo, con conversión interna a SI. El tokenizer acepta ahora espacios en blanco finales sin alterar la evaluación. El catálogo inicial incluye longitud, área, volumen, masa, tiempo, fuerza y presión. Suma y resta exigen dimensiones iguales; multiplicación y división componen dimensiones.

Esto es una base de ingeniería, no un catálogo completo de unidades AEC. Faltan, entre otros, temperatura con conversiones afines, ángulos explícitos, corriente eléctrica, energía, potencia, densidad y unidades compuestas de uso regional. Debe revisarse el tratamiento de precisión y tolerancias antes de ampliar el catálogo.

### Contratos de datos versionados

Se añadieron esquemas Zod estrictos en `aec-calculator-contracts.ts` para `quantity.v1`, `calculation-result.v1`, `plot-series.v1` y `scene-model.v1`. Los contratos verifican valores finitos, dimensiones acotadas, tamaños de series y referencias de aristas a vértices existentes. La interfaz ahora valida el resultado de cálculo con `calculation-result.v1`, construye y valida los puntos del gráfico con `plot-series.v1` antes de dibujarlos y valida los vértices/aristas con `scene-model.v1` antes de renderizar la geometría. Esto conecta los contratos al flujo de interfaz mediante `aec-calculator-adapters.ts`: `createCalculationResult`, `createPlotSeries` y `createSceneModel`. La interfaz consume esos adaptadores en lugar de construir los payloads de contrato directamente. Las pruebas del adaptador cubren el cálculo convertido a SI, muestreo de una función, rechazo de dominios/muestras inválidos y geometrías cubo/plano. Se añadió una regresión del parser para expresiones con espacios iniciales y finales. El trazado 2D reinicia el segmento cuando un punto queda fuera del rango visible para evitar unir visualmente ramas separadas, y agrupa el dibujo por segmentos para evitar volver a rasterizar el path completo en cada punto. Esto no añade persistencia ni convierte el wireframe en un motor geométrico avanzado.

### Visualización incorporada

- Gráfico cartesiano 2D para expresiones `f(x)`.
- Wireframe WebGL de un cubo y un plano, con controles de azimut y elevación.

**Límite importante:** la vista usa WebGL nativo y dibuja wireframes, pero aún no constituye un motor geométrico 3D AEC. Los controles ajustan azimut/elevación de una proyección ortográfica; no hay órbita por arrastre, picking, iluminación, mallas paramétricas ni medición espacial. El catálogo geométrico se limita a cubo/plano.

## Pruebas y estado de calidad

Se añadió `aec-calculator-engine.test.ts` con pruebas del parser, las magnitudes y los contratos versionados: precedencia aritmética, asociatividad derecha de potencias, precedencia unaria, trigonometría, logaritmos, conversión SI, unidades compuestas, conservación dimensional de `sqrt`/`abs`, rechazo de dimensiones incompatibles, símbolos desconocidos, división por cero y límites de complejidad, y validación de cantidades, resultados, series y referencias de geometría. Se ejecuta con `npm run test:engine` usando el test runner nativo de Node 24 y el borrado de tipos de TypeScript.

La interfaz está conectada a la navegación del frontend de CAYU. El render inicial y los cambios de expresión/figura disparan ahora el dibujo de gráfico y escena. El primer CI de frontend encontró dos errores TypeScript (`useEffect` no usado y `drawScene` no usado); ambos se corrigieron en commits posteriores y se añadió la suite unitaria al workflow. El CI del commit `74adb53fd748b316ac14a69b783a9f89a6ad77fb` confirmó `cayu-web` (pruebas, typecheck y build) como correcto. El workflow global aún tenía `scc_governance` y `cayu-app` en ejecución cuando se documentó esa observación. El workflow `52070244839` terminó con los cinco trabajos en éxito, incluidos `cayu-web`, `cayu-app`, `scc_governance`, `opc_agents` y `scc-container`. Ese run precede al refactor de adaptadores y sus pruebas. El workflow `52070563341` confirmó cuatro trabajos en éxito (`opc_agents`, `scc_governance`, `cayu-app`, `scc-container`) y falló `cayu-web` antes de typecheck/build: Node 24 no resolvió imports sin extensión desde `aec-calculator-adapters.ts`. Se corrigió el adaptador para usar extensiones `.ts` explícitas en los imports del motor y contratos, con commit `8fcbe8915e82405c1bc7ac8419296aa145ff4459`. La corrección requiere un nuevo CI; todavía no se declara validada. No se declara una ejecución local ni una validación visual en navegador.

## Riesgos y exclusiones

- No usar para dimensionamiento estructural, diseño de instalaciones ni decisiones de seguridad.
- No es software de cálculo normativo certificado.
- La representación SI actual debe ampliarse y validarse con casos de referencia.
- La evaluación numérica usa `number` de JavaScript (IEEE-754); todavía no implementa precisión arbitraria ni aritmética intervalar.
- No hay persistencia de memoria/historial, exportación ni trazabilidad de sesión en este incremento.
- Los gráficos y el resultado todavía no comparten un contrato versionado de cantidades y series; eso debe formalizarse antes de depender de ellos en proyectos reales.

## Próximo incremento técnico

1. Añadir pruebas unitarias ejecutables del parser y del análisis dimensional.
2. Corregir y formalizar precedencia/asociatividad, tolerancias y errores numéricos.
3. Ampliar catálogo de unidades con factores y reglas de conversión revisadas.
4. Ampliar pruebas de integración de adaptadores con discontinuidades, errores de dominio y límites de geometría.
5. Ampliar el renderer WebGL con cámara orbital, geometría paramétrica, picking y herramientas de medición.
6. Validar accesibilidad, rendimiento y casos de uso con profesionales AEC.

Este incremento es un prototipo funcional inicial del núcleo y la interfaz, no una calculadora profesional terminada ni una autorización de ejecución productiva.


## Incidencia CI — resolución ESM de imports (2026-12-27)

El run `52070563341` detectó que el test runner nativo de Node 24 no resolvía los imports relativos sin extensión emitidos por `aec-calculator-adapters.ts`, aunque TypeScript usa `moduleResolution: bundler`. Se cambiaron ambos imports a rutas `.ts` explícitas, compatibles con `allowImportingTsExtensions` y el modo `--experimental-strip-types`. El cambio quedó en `8fcbe8915e82405c1bc7ac8419296aa145ff4459`. El siguiente workflow debe confirmar tanto `test:engine` como typecheck y build. No se ha modificado el contrato de datos ni la semántica del motor.

## Verificación posterior: atomicidad de la verificación SCC (2026-12-27)

Se corrigió `DesignStandardStore.verify_execution()` para que la inserción del registro en `design_verifications` y la transición del Snapshot a `VERIFIED` se ejecuten dentro de una única transacción SQLite `BEGIN IMMEDIATE`. Si falla la transición del Snapshot, la inserción de la verificación se revierte; no debe quedar una verificación parcial.

Se añadió la regresión `test_verify_execution_record_and_snapshot_transition_are_atomic` en `packages/scc_governance/tests/test_design_standard.py`. La prueba inyecta un fallo mediante un trigger SQLite, comprueba que el Snapshot permanezca `AUTHORIZED` y que no exista una fila parcial en `design_verifications`; después elimina el trigger, reintenta y comprueba el estado `VERIFIED` con un único registro.

**Alcance de esta prueba:** demuestra atomicidad de las escrituras en el almacén de Design Standard bajo el escenario de fallo inyectado. Sus dependencias de ejecución, presupuesto y QCID se sustituyen por dobles; por tanto, no demuestra por sí sola el recorrido real SCC → CAYU → SCC ni la autenticidad de un receipt CAYU.

Commits que contienen la corrección y su regresión:
- `3cf8400607d6f9071692c1131ae82bd52de93ab2` — `fix(governance): make execution verification atomic`.
- `59311b0e867ee47663942bc94a8e91606361b90b` — `test(governance): cover atomic execution verification`.

El workflow `52073071760`, ejecutado sobre el segundo commit, terminó con **5/5 trabajos en éxito**: `opc_agents`, `cayu-app`, `scc-container`, `scc_governance` y `cayu-web`. En `cayu-app` finalizaron correctamente `cayu check`, `pytest` y las pruebas del adaptador OPC ArtifactStore para CAYU 0.28.0. En `cayu-web` finalizaron correctamente las pruebas del motor AEC, el typecheck y el build de producción.

Esta validación de CI no sustituye la prueba E2E durable multiproceso. Permanecen sin demostrar con evidencia integrada: dispatch real usando la autorización original exacta, worker CAYU 0.28.0 con identidad de workload, receipt durable y readback autenticado, reconciliación SCC, QCID independiente y aceptación SCC después de cierre y reapertura de procesos/SQLite.
