# Piloto Ruta A — Calculadora científica para arquitectura e ingeniería

**Identificador:** REQ-AEC-CALCULATOR-001  
**Ruta:** A — producto nuevo  
**Estado:** piloto de gobierno y baseline de diseño; no equivale a autorización de ejecución ni a aceptación de producto.  
**Persistencia:** SQLite canónica SCC.

## 1. Encargo

Crear una aplicación web científica para arquitectos e ingenieros que reúna cálculo numérico, unidades técnicas, gráficos 2D y visualización geométrica 3D. Debe conservar la trazabilidad entre expresión, valores de entrada, unidades, resultado, gráfico y escena.

## 2. Usuarios y problema

Usuarios iniciales: arquitectos, ingenieros civiles, estructurales y de instalaciones. El problema que se investigará es la fragmentación entre calculadoras generalistas, conversores de unidades, hojas de cálculo y visores geométricos. No se declara todavía validación de mercado: las entrevistas y observaciones reales son una condición del discovery.

## 3. Alcance funcional propuesto

### Núcleo científico
- Expresiones con precedencia, paréntesis, potencias, raíces, logaritmos y trigonometría.
- Variables, constantes, memoria e historial reproducible.
- Precisión configurable y visualización explícita del formato/redondeo.

### Unidades AEC
- SI y conversiones de longitud, área, volumen, masa, fuerza, presión, energía, potencia y temperatura.
- Análisis dimensional; rechazo de operaciones incompatibles.
- Unidades visibles en cada entrada, resultado y eje gráfico.

### Gráficos 2D
- Funciones cartesianas y paramétricas.
- Series y tablas de datos, puntos de intersección y evaluación de coordenadas.
- Exportación de imagen y datos.

### Visualización 3D
- Geometría paramétrica básica: puntos, vectores, líneas, planos, cajas, cilindros y superficies.
- Controles de cámara, escala, ejes, rejilla y medición.
- Relación explícita entre parámetros de entrada y geometría generada.
- Degradación funcional a 2D si WebGL no está disponible.

## 4. Límites y exclusiones

No se presentará como software de cálculo estructural certificado, BIM authoring, FEA ni sustituto de software profesional normativo. No se habilitará dimensionamiento reglamentario sin módulos, fuentes normativas, jurisdicción, validación independiente y control de versiones específicos.

## 5. Decisiones técnicas iniciales

- Aplicación web local-first.
- Núcleo numérico separado de la interfaz.
- Parser seguro; prohibido evaluar expresiones arbitrarias con eval.
- Motor dimensional independiente del renderizador.
- Adaptadores desacoplados para gráficos 2D y WebGL 3D.
- Interfaces de datos versionadas para resultados, cantidades, series y escenas.

## 6. Riesgos y pruebas

| Riesgo | Control / prueba |
|---|---|
| Error numérico | Casos de referencia, tolerancias explícitas y pruebas de propiedades |
| Conversión dimensional incorrecta | Matriz de unidades y operaciones incompatibles |
| Expresión maliciosa o costosa | Parser seguro y límites de complejidad |
| Divergencia entre fórmula y gráfico | Pruebas de contrato sobre series derivadas del mismo modelo |
| Diferencias de WebGL/hardware | Smoke tests, límites de escena y fallback 2D |
| Confusión con cálculo certificado | Etiquetado de alcance y exclusiones visibles |

## 7. Gates de Ruta A

1. Recepción y continuidad.
2. Discovery del producto.
3. Prefactibilidad.
4. Factibilidad.
5. Decisión de inversión SCC.
6. Definición de requisitos.
7. UX/UI y arquitectura.
8. Seguridad, integración y pruebas.
9. Revisión formal del diseño.
10. Especificación y baseline.
11. Autorización SCC y ejecución CAYU.
12. Verificación, aceptación y operación.

El test automatizado de piloto ejercita el intake Ruta A y los contratos SCC de las fases 0–9, registra los once artefactos de diseño, los controles críticos, la revisión independiente y congela/recupera una baseline SQLite con digest. La decisión de inversión del fixture es CONDITIONAL_GO y expresa condiciones; no se interpreta como aprobación productiva.

## 8. Criterios para autorizar la implementación

- Discovery real con profesionales AEC y evidencias trazables.
- Definición de precisión y tolerancias por operación.
- Catálogo dimensional aprobado.
- ADR de parser, motor numérico y renderizado 2D/3D.
- Modelo de amenazas, contratos de integración y estrategia de pruebas.
- Revisión formal independiente sin hallazgos bloqueantes.
- Design Package completo, baseline/Snapshot y digest verificados.
- Autorización SCC exacta, activa y ligada al Snapshot.

## 9. Criterios de aceptación del producto

- Casos de referencia científicos aprobados.
- Operaciones con unidades correctas y rechazo de incompatibilidades.
- Gráficos 2D reproducibles desde expresiones/datos.
- Escenas 3D reproducibles desde parámetros documentados.
- Historial/exportación conserva entradas, unidades, resultado y versión del motor.
- Rendimiento y accesibilidad validados en el hardware/navegadores objetivo.

## 10. Estado honesto

Este artefacto y su test no afirman que la calculadora ya esté construida. Tampoco convierten el piloto de diseño en una ejecución CAYU. El siguiente incremento debe completar discovery con evidencia real, formalizar el caso de inversión y después implementar el MVP bajo autorización SCC.

## Prueba automatizada

Archivo: `packages/opc_agents/tests/test_route_a_calculator_pilot.py`.

Ejecución desde `packages/opc_agents`:

```bash
PYTHONPATH=src:../scc_governance/src uv run --python 3.14 --no-sync python -m pytest -q tests/test_route_a_calculator_pilot.py
```

El test usa el intake real de OPC Agents y `SQLiteStore`/`DesignStandardStore` SCC sobre una base temporal compartida. Comprueba la selección de Ruta A, secuencia de fases de diseño 0–9, once artefactos revisados, controles críticos, revisión formal, congelación y readback del Snapshot. No simula un worker CAYU ni autoriza ejecución.
