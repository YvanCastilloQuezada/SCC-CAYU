import assert from "node:assert/strict";
import test from "node:test";
import { evaluateExpression, formatDimension } from "./aec-calculator-engine.ts";
import { calculationResultV1Schema, plotSeriesV1Schema, quantityV1Schema, sceneModelV1Schema } from "./aec-calculator-contracts.ts";
import { createCalculationResult, createPlotSeries, createSceneModel } from "./aec-calculator-adapters.ts";

const close = (actual: number, expected: number, tolerance = 1e-10) =>
  assert.ok(Math.abs(actual - expected) <= tolerance, `expected ${expected}, received ${actual}`);

test("arithmetic precedence and parentheses", () => {
  close(evaluateExpression("2 + 3 * 4").value, 14);
  close(evaluateExpression("(2 + 3) * 4").value, 20);
});

test("power is right-associative and unary precedence is conventional", () => {
  close(evaluateExpression("2^3^2").value, 512);
  close(evaluateExpression("-2^2").value, -4);
  close(evaluateExpression("(-2)^2").value, 4);
  close(evaluateExpression("2^-2").value, 0.25);
});

test("trigonometry, logarithms and constants", () => {
  close(evaluateExpression("sin(pi/2)").value, 1);
  close(evaluateExpression("log(100)").value, 2);
  close(evaluateExpression("ln(e)").value, 1);
});

test("SI conversion and compatible addition", () => {
  const q = evaluateExpression("3 m + 40 cm");
  close(q.value, 3.4);
  assert.deepEqual(q.dimension, [1, 0, 0]);
});

test("compound engineering units preserve dimensions", () => {
  const q = evaluateExpression("2 kN / 4 m2");
  close(q.value, 500);
  assert.deepEqual(q.dimension, [-1, 1, -2]);
  assert.equal(formatDimension(q.dimension), "m^-1 · kg · s^-2");
});

test("sqrt and abs preserve valid dimensions", () => {
  const root = evaluateExpression("sqrt(9 m2)");
  close(root.value, 3);
  assert.deepEqual(root.dimension, [1, 0, 0]);
  const absolute = evaluateExpression("abs(-3 m)");
  close(absolute.value, 3);
  assert.deepEqual(absolute.dimension, [1, 0, 0]);
});

test("rejects incompatible dimensions and invalid dimensional functions", () => {
  assert.throws(() => evaluateExpression("1 m + 1 kg"), /dimensiones distintas/);
  assert.throws(() => evaluateExpression("sin(2 m)"), /adimensionales/);
  assert.throws(() => evaluateExpression("sqrt(4 m)"), /exponentes dimensionales pares/);
});

test("rejects unknown symbols, division by zero and malformed expressions", () => {
  assert.throws(() => evaluateExpression("unknown + 1"), /desconocida/);
  assert.throws(() => evaluateExpression("1 / 0"), /no es finito/);
  assert.throws(() => evaluateExpression("2 +"), /Expresión incompleta/);
});

test("enforces expression size and token complexity limits", () => {
  assert.throws(() => evaluateExpression("1".repeat(513)), /demasiado larga/);
  assert.throws(() => evaluateExpression(Array(81).fill("1").join("+")), /límite de complejidad/);
});

test("accepts surrounding and trailing whitespace without changing the result", () => {
  close(evaluateExpression("  3 m + 40 cm   ").value, 3.4);
  close(evaluateExpression(" 2 + 3 * 4 ").value, 14);
});

test("versioned quantity and calculation result contracts validate strict payloads", () => {
  const quantity = { schema: "quantity.v1", value: 3.4, dimension: [1, 0, 0], siUnit: "m" };
  assert.equal(quantityV1Schema.safeParse(quantity).success, true);
  assert.equal(quantityV1Schema.safeParse({ ...quantity, value: Infinity }).success, false);
  assert.equal(calculationResultV1Schema.safeParse({
    schema: "calculation-result.v1",
    expression: "3 m + 40 cm",
    quantity,
    engine: "aec-expression-engine.v1",
  }).success, true);
});

test("plot-series contract rejects non-finite and undersized series", () => {
  const base = { schema: "plot-series.v1", id: "f-x", label: "y=f(x)", xUnit: "1", yUnit: "1" };
  assert.equal(plotSeriesV1Schema.safeParse({ ...base, points: [{ x: 0, y: 1 }, { x: 1, y: 2 }] }).success, true);
  assert.equal(plotSeriesV1Schema.safeParse({ ...base, points: [{ x: 0, y: Infinity }] }).success, false);
});

test("scene-model contract validates vertex references", () => {
  const base = { schema: "scene-model.v1", id: "cube", units: "m", vertices: [[0,0,0],[1,0,0],[1,1,0]], edges: [[0,1],[1,2]] };
  assert.equal(sceneModelV1Schema.safeParse(base).success, true);
  assert.equal(sceneModelV1Schema.safeParse({ ...base, edges: [[0,9]] }).success, false);
  assert.equal(sceneModelV1Schema.safeParse({ ...base, edges: [[1,1]] }).success, false);
});

test("UI adapters create validated calculation, plot and scene payloads", () => {
  const quantity = evaluateExpression("3 m + 40 cm");
  const result = createCalculationResult(" 3 m + 40 cm ", quantity);
  assert.equal(result.schema, "calculation-result.v1");
  assert.equal(result.expression, "3 m + 40 cm");
  close(result.quantity.value, 3.4);
  assert.deepEqual(result.quantity.dimension, [1, 0, 0]);

  const series = createPlotSeries("x^2", 5, -2, 2);
  assert.deepEqual(series.points, [
    { x: -2, y: 4 }, { x: -1, y: 1 }, { x: 0, y: 0 },
    { x: 1, y: 1 }, { x: 2, y: 4 },
  ]);
  assert.throws(() => createPlotSeries("x", 1), /ancho de muestreo/);
  assert.throws(() => createPlotSeries("sqrt(x)", 5, -2, 2));

  const cube = createSceneModel("cube");
  assert.equal(cube.vertices.length, 8);
  assert.equal(cube.edges.length, 12);
  const plane = createSceneModel("plane");
  assert.equal(plane.vertices.length, 4);
  assert.equal(plane.edges.length, 4);
});
