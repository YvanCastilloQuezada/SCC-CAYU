import { useEffect, useMemo, useRef, useState } from "react";
import { Calculator01Icon } from "@kit/icons";
import { AppPageDescription, AppPageHeader, AppPageSection, AppPageTitle } from "@kit/layouts/app";
import type { AppArea } from "../app/area";
import { evaluateExpression, formatDimension, type Quantity } from "./aec-calculator-engine";
import { calculationResultV1Schema, plotSeriesV1Schema, sceneModelV1Schema } from "./aec-calculator-contracts";

export const aecCalculatorArea: AppArea = {
  id: "aec-calculator", label: "AEC Calculator", icon: Calculator01Icon, path: "/aec-calculator",
  routes: () => [{ path: "aec-calculator", element: <CalculatorPage /> }],
};

function CalculatorPage() {
  const [expression, setExpression] = useState("12 m + 35 cm");
  const [plotExpression, setPlotExpression] = useState("sin(x) * 2");
  const [result, setResult] = useState<Quantity | null>(null);
  const [error, setError] = useState("");
  const [shape, setShape] = useState("cube");
  const [cameraAzimuth, setCameraAzimuth] = useState(35);
  const [cameraElevation, setCameraElevation] = useState(25);
  const plotRef = useRef<HTMLCanvasElement>(null);
  const sceneRef = useRef<HTMLCanvasElement>(null);
  const resultText = useMemo(() => result ? `${Number(result.value.toPrecision(12))} SI · ${formatDimension(result.dimension)}` : "Ejecuta una expresión", [result]);

  function calculate() {
    try {
      const q = evaluateExpression(expression);
      const validated = calculationResultV1Schema.parse({
        schema: "calculation-result.v1", expression: expression.trim(),
        quantity: { schema: "quantity.v1", value: q.value, dimension: [...q.dimension], siUnit: formatDimension(q.dimension) === "adimensional" ? "1" : formatDimension(q.dimension) },
        engine: "aec-expression-engine.v1",
      });
      setResult({ value: validated.quantity.value, dimension: validated.quantity.dimension }); setError("");
    }
    catch (e) { setError(e instanceof Error ? e.message : "Error de cálculo."); setResult(null); }
  }
  function drawPlot() {
    const canvas = plotRef.current; if (!canvas) return;
    const ctx = canvas.getContext("2d"); if (!ctx) return;
    const w = canvas.width, h = canvas.height, mid = h / 2;
    ctx.clearRect(0, 0, w, h); ctx.strokeStyle = "#a1a1aa"; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(0, mid); ctx.lineTo(w, mid); ctx.moveTo(w / 2, 0); ctx.lineTo(w / 2, h); ctx.stroke();
    try {
      const points = Array.from({ length: w + 1 }, (_, i) => {
        const x = (i - w / 2) / 35;
        const y = evaluateExpression(plotExpression, { x: { value: x, dimension: [0, 0, 0] } }).value;
        return { x, y };
      });
      const series = plotSeriesV1Schema.parse({
        schema: "plot-series.v1", id: "aec-function", label: `y = ${plotExpression}`,
        xUnit: "1", yUnit: "1", points,
      });
      ctx.strokeStyle = "#0d9488"; ctx.lineWidth = 2; ctx.beginPath();
      series.points.forEach(({ x, y }, i) => {
        const px = (x * 35) + w / 2, py = mid - y * 30;
        if (!Number.isFinite(py) || Math.abs(py) > h * 4) { ctx.moveTo(px, mid); return; }
        if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      });
      ctx.stroke(); setError("");
    } catch { setError("La función del gráfico no produce una serie válida."); }
  }
  useEffect(() => { drawPlot(); drawScene(); }, [plotExpression, shape, cameraAzimuth, cameraElevation]);

  function drawScene() {
    const canvas = sceneRef.current; if (!canvas) return;
    const gl = canvas.getContext("webgl", { antialias: true, alpha: false });
    if (!gl) return;
    const vertices = shape === "plane"
      ? [[-2,-2,0],[2,-2,0],[2,2,0],[-2,2,0]]
      : [[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]];
    const edges = shape === "plane"
      ? [[0,1],[1,2],[2,3],[3,0]]
      : [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
    const validatedScene = sceneModelV1Schema.safeParse({
      schema: "scene-model.v1", id: shape, units: "m", vertices, edges,
    });
    if (!validatedScene.success) { setError("La geometría no cumple el contrato scene-model.v1."); return; }
    const shader = (type: number, source: string) => {
      const item = gl.createShader(type);
      if (!item) throw new Error("No se pudo crear el shader WebGL.");
      gl.shaderSource(item, source); gl.compileShader(item);
      if (!gl.getShaderParameter(item, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(item) ?? "Error de shader WebGL.");
      return item;
    };
    const program = gl.createProgram();
    if (!program) return;
    gl.attachShader(program, shader(gl.VERTEX_SHADER, "attribute vec2 position; void main(){ gl_Position=vec4(position,0.0,1.0); }"));
    gl.attachShader(program, shader(gl.FRAGMENT_SHADER, "precision mediump float; void main(){ gl_FragColor=vec4(0.05,0.58,0.52,1.0); }"));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program) ?? "No se pudo enlazar WebGL.");
    const project = ([x,y,z]: number[]): [number,number] => {
      const az = cameraAzimuth * Math.PI / 180;
      const el = cameraElevation * Math.PI / 180;
      const rx = x * Math.cos(az) - y * Math.sin(az);
      const ry = x * Math.sin(az) + y * Math.cos(az);
      const rz = z;
      const screenX = rx;
      const screenY = ry * Math.sin(el) - rz * Math.cos(el);
      const scale = 0.34;
      return [screenX * scale, screenY * scale];
    };
    const positions: number[] = [];
    for (const [a,b] of edges) positions.push(...project(vertices[a]), ...project(vertices[b]));
    const buffer = gl.createBuffer();
    if (!buffer) return;
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(positions), gl.STATIC_DRAW);
    gl.viewport(0,0,canvas.width,canvas.height);
    gl.clearColor(0.98,0.98,0.98,1); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.useProgram(program);
    const location = gl.getAttribLocation(program,"position");
    gl.enableVertexAttribArray(location);
    gl.vertexAttribPointer(location,2,gl.FLOAT,false,0,0);
    gl.lineWidth(2);
    gl.drawArrays(gl.LINES,0,positions.length/2);
    gl.deleteBuffer(buffer);
    gl.deleteProgram(program);
  }
  return (
    <div className="flex flex-col gap-8">
      <AppPageHeader><div><AppPageTitle>Calculadora científica AEC</AppPageTitle><AppPageDescription>Prototipo local de cálculo, unidades, gráficos y geometría. No es software de dimensionamiento normativo certificado.</AppPageDescription></div></AppPageHeader>
      <AppPageSection title="Motor científico" description="Parser de expresiones sin eval(), unidades SI y control dimensional.">
        <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(16rem,.7fr)]">
          <div className="space-y-3"><label className="text-sm font-medium" htmlFor="aec-expression">Expresión</label><input id="aec-expression" className="w-full rounded-md border bg-background px-3 py-3 font-mono" value={expression} onChange={e=>setExpression(e.target.value)} onKeyDown={e=>{if(e.key==="Enter")calculate();}}/><div className="flex flex-wrap gap-2">{["sin(pi/2)","sqrt(25)","3 m + 40 cm","2 kN / 4 m2","log(100)"].map(v=><button key={v} className="rounded-md border px-3 py-1.5 text-sm" onClick={()=>setExpression(v)}>{v}</button>)}<button className="rounded-md bg-primary px-4 py-2 text-primary-foreground" onClick={calculate}>Calcular</button></div></div>
          <div className="rounded-lg border bg-card p-4"><div className="text-xs uppercase tracking-wide text-text-secondary">Resultado</div><div className="mt-2 break-words font-mono text-xl">{resultText}</div>{error?<p role="alert" className="mt-2 text-sm text-destructive">{error}</p>:null}</div>
        </div>
      </AppPageSection>
      <div className="grid gap-6 xl:grid-cols-2">
        <AppPageSection title="Gráfico 2D" description="Función cartesiana y = f(x), dominio de -9 a 9.">
          <label className="text-sm" htmlFor="aec-plot">f(x)</label><div className="mt-2 flex gap-2"><input id="aec-plot" className="min-w-0 flex-1 rounded-md border bg-background px-3 py-2 font-mono" value={plotExpression} onChange={e=>setPlotExpression(e.target.value)}/><button className="rounded-md border px-3" onClick={drawPlot}>Graficar</button></div><canvas ref={plotRef} width={640} height={300} className="mt-3 w-full rounded-lg border bg-card" aria-label="Gráfico cartesiano" />
        </AppPageSection>
        <AppPageSection title="Vista geométrica 3D" description="Renderizado wireframe mediante WebGL nativo; geometría de demostración sin cámara orbital ni modelado paramétrico avanzado.">
          <div className="flex flex-wrap items-center gap-4"><select value={shape} onChange={e=>setShape(e.target.value)} className="rounded-md border bg-background px-3 py-2"><option value="cube">Cubo</option><option value="plane">Plano XY</option></select><label className="flex items-center gap-2 text-xs">Azimut <input aria-label="Azimut de cámara" type="range" min="0" max="360" value={cameraAzimuth} onChange={e=>setCameraAzimuth(Number(e.target.value))}/></label><label className="flex items-center gap-2 text-xs">Elevación <input aria-label="Elevación de cámara" type="range" min="-80" max="80" value={cameraElevation} onChange={e=>setCameraElevation(Number(e.target.value))}/></label></div><canvas ref={sceneRef} width={640} height={300} className="mt-3 w-full rounded-lg border bg-card" aria-label="Vista geométrica wireframe renderizada con WebGL"/>
        </AppPageSection>
      </div>
      <p className="text-xs text-text-secondary">Alcance del prototipo: aritmética, trigonometría, logaritmos, potencias, dimensiones SI básicas y proyección 3D esquemática. No usar para decisiones estructurales, seguridad ni cumplimiento normativo.</p>
    </div>
  );
}
