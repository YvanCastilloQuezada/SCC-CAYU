import assert from "node:assert/strict";
import test from "node:test";
import { evaluateExpression, formatDimension } from "./aec-calculator-engine.ts";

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
