import { evaluateExpression, formatDimension, type Quantity } from "./aec-calculator-engine.ts";
import {
  calculationResultV1Schema,
  plotSeriesV1Schema,
  sceneModelV1Schema,
  type CalculationResultV1,
  type PlotSeriesV1,
  type SceneModelV1,
} from "./aec-calculator-contracts.ts";

export function createCalculationResult(expression: string, quantity: Quantity): CalculationResultV1 {
  return calculationResultV1Schema.parse({
    schema: "calculation-result.v1",
    expression: expression.trim(),
    quantity: {
      schema: "quantity.v1",
      value: quantity.value,
      dimension: [...quantity.dimension],
      siUnit: formatDimension(quantity.dimension) === "adimensional" ? "1" : formatDimension(quantity.dimension),
    },
    engine: "aec-expression-engine.v1",
  });
}

export function createPlotSeries(
  expression: string,
  width: number,
  xMin = -9,
  xMax = 9,
): PlotSeriesV1 {
  if (!Number.isInteger(width) || width < 2 || width > 10000) {
    throw new Error("El ancho de muestreo debe ser un entero entre 2 y 10000.");
  }
  if (!Number.isFinite(xMin) || !Number.isFinite(xMax) || xMin >= xMax) {
    throw new Error("El dominio del gráfico no es válido.");
  }
  const points = Array.from({ length: width }, (_, i) => {
    const x = xMin + (xMax - xMin) * i / (width - 1);
    const y = evaluateExpression(expression, { x: { value: x, dimension: [0, 0, 0] } }).value;
    return { x, y };
  });
  return plotSeriesV1Schema.parse({
    schema: "plot-series.v1",
    id: "aec-function",
    label: `y = ${expression}`,
    xUnit: "1",
    yUnit: "1",
    points,
  });
}

export function createSceneModel(shape: "cube" | "plane"): SceneModelV1 {
  const vertices = shape === "plane"
    ? [[-2,-2,0],[2,-2,0],[2,2,0],[-2,2,0]]
    : [[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]];
  const edges = shape === "plane"
    ? [[0,1],[1,2],[2,3],[3,0]]
    : [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
  return sceneModelV1Schema.parse({ schema: "scene-model.v1", id: shape, units: "m", vertices, edges });
}
