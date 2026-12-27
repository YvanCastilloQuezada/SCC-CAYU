import { z } from "zod";

const dimensionSchema = z.tuple([
  z.number().int().min(-12).max(12),
  z.number().int().min(-12).max(12),
  z.number().int().min(-12).max(12),
]);

export const quantityV1Schema = z.object({
  schema: z.literal("quantity.v1"),
  value: z.number().finite(),
  dimension: dimensionSchema,
  siUnit: z.string().min(1).max(64),
}).strict();

export const calculationResultV1Schema = z.object({
  schema: z.literal("calculation-result.v1"),
  expression: z.string().min(1).max(512),
  quantity: quantityV1Schema,
  engine: z.literal("aec-expression-engine.v1"),
}).strict();

export const plotPointV1Schema = z.object({
  x: z.number().finite(),
  y: z.number().finite(),
});

export const plotSeriesV1Schema = z.object({
  schema: z.literal("plot-series.v1"),
  id: z.string().min(1).max(128),
  label: z.string().min(1).max(256),
  xUnit: z.string().min(1).max(64),
  yUnit: z.string().min(1).max(64),
  points: z.array(plotPointV1Schema).min(2).max(10000),
}).strict();

export const sceneVertexV1Schema = z.tuple([
  z.number().finite(),
  z.number().finite(),
  z.number().finite(),
]);

export const sceneModelV1Schema = z.object({
  schema: z.literal("scene-model.v1"),
  id: z.string().min(1).max(128),
  units: z.enum(["m", "cm", "mm"]),
  vertices: z.array(sceneVertexV1Schema).min(1).max(100000),
  edges: z.array(z.tuple([
    z.number().int().nonnegative(),
    z.number().int().nonnegative(),
  ])).max(200000),
}).strict().superRefine((scene, ctx) => {
  scene.edges.forEach(([a, b], index) => {
    if (a >= scene.vertices.length || b >= scene.vertices.length) {
      ctx.addIssue({
        code: "custom",
        path: ["edges", index],
        message: "Los índices de arista deben referenciar vértices existentes.",
      });
    }
    if (a === b) {
      ctx.addIssue({
        code: "custom",
        path: ["edges", index],
        message: "Una arista no puede conectar un vértice consigo mismo.",
      });
    }
  });
});

export type QuantityV1 = z.infer<typeof quantityV1Schema>;
export type CalculationResultV1 = z.infer<typeof calculationResultV1Schema>;
export type PlotSeriesV1 = z.infer<typeof plotSeriesV1Schema>;
export type SceneModelV1 = z.infer<typeof sceneModelV1Schema>;
