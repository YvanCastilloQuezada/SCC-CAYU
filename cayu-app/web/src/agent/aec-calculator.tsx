import { useEffect, useMemo, useRef, useState } from "react";
import { Calculator01Icon } from "@kit/icons";
import { AppPageDescription, AppPageHeader, AppPageSection, AppPageTitle } from "@kit/layouts/app";
import type { AppArea } from "../app/area";
import { evaluateExpression, formatDimension, type Quantity } from "./aec-calculator-engine";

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
  const plotRef = useRef<HTMLCanvasElement>(null);
  const sceneRef = useRef<HTMLCanvasElement>(null);
  const resultText = useMemo(() => result ? `${Number(result.value.toPrecision(12))} SI · ${formatDimension(result.dimension)}` : "Ejecuta una expresión", [result]);

  function calculate() {
    try { const q = evaluateExpression(expression); setResult(q); setError(""); }
    catch (e) { setError(e instanceof Error ? e.message : "Error de cálculo."); setResult(null); }
  }
  function drawPlot() {
    const canvas = plotRef.current; if (!canvas) return;
    const ctx = canvas.getContext("2d"); if (!ctx) return;
    const w = canvas.width, h = canvas.height, mid = h / 2;
    ctx.clearRect(0, 0, w, h); ctx.strokeStyle = "#a1a1aa"; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(0, mid); ctx.lineTo(w, mid); ctx.moveTo(w / 2, 0); ctx.lineTo(w / 2, h); ctx.stroke();
    try {
      ctx.strokeStyle = "#0d9488"; ctx.lineWidth = 2; ctx.beginPath();
      for (let i = 0; i <= w; i++) {
        const x = (i - w / 2) / 35;
        const y = evaluateExpression(plotExpression, { x: { value: x, dimension: [0, 0, 0] } }).value;
        const py = mid - y * 30;
        if (!Number.isFinite(py) || Math.abs(py) > h * 4) { ctx.moveTo(i, mid); continue; }
        if (i === 0) ctx.moveTo(i, py); else ctx.lineTo(i, py);
      }
      ctx.stroke();
    } catch { setError("La función del gráfico contiene una expresión no válida."); }
  }
  useEffect(() => { drawPlot(); drawScene(); }, [plotExpression, shape]);

  function drawScene() {
    const canvas = sceneRef.current; if (!canvas) return;
    const ctx = canvas.getContext("2d"); if (!ctx) return;
    const w = canvas.width, h = canvas.height; ctx.clearRect(0, 0, w, h);
    const s = 65, ox = w / 2, oy = h / 2 + 20;
    const project = ([x, y, z]: number[]) => [ox + (x - y) * s * .72, oy + (x + y) * s * .36 - z * s];
    const vertices = shape === "plane" ? [[-2,-2,0],[2,-2,0],[2,2,0],[-2,2,0]] : [[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]];
    const edges = shape === "plane" ? [[0,1],[1,2],[2,3],[3,0]] : [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
    ctx.strokeStyle = "#0d9488"; ctx.lineWidth = 2;
    for (const [a,b] of edges) { const p=project(vertices[a]), q=project(vertices[b]); ctx.beginPath(); ctx.moveTo(p[0],p[1]); ctx.lineTo(q[0],q[1]); ctx.stroke(); }
    ctx.fillStyle = "#71717a"; ctx.font = "12px sans-serif"; ctx.fillText(shape === "plane" ? "Plano XY (esquema)" : "Cubo unitario (esquema)", 12, 20);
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
        <AppPageSection title="Vista geométrica 3D" description="Proyección isométrica esquemática; no es todavía un motor WebGL.">
          <select value={shape} onChange={e=>setShape(e.target.value)} className="rounded-md border bg-background px-3 py-2"><option value="cube">Cubo</option><option value="plane">Plano XY</option></select><canvas ref={sceneRef} width={640} height={300} className="mt-3 w-full rounded-lg border bg-card" aria-label="Proyección geométrica 3D esquemática"/>
        </AppPageSection>
      </div>
      <p className="text-xs text-text-secondary">Alcance del prototipo: aritmética, trigonometría, logaritmos, potencias, dimensiones SI básicas y proyección 3D esquemática. No usar para decisiones estructurales, seguridad ni cumplimiento normativo.</p>
    </div>
  );
}
