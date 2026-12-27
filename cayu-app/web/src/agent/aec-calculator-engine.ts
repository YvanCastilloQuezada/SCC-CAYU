export type Dimension = readonly [number, number, number]; // length, mass, time
export type Quantity = { value: number; dimension: Dimension };
const ZERO: Dimension = [0, 0, 0];
const units: Record<string, { factor: number; dimension: Dimension }> = {
  m: { factor: 1, dimension: [1, 0, 0] }, cm: { factor: 0.01, dimension: [1, 0, 0] },
  mm: { factor: 0.001, dimension: [1, 0, 0] }, km: { factor: 1000, dimension: [1, 0, 0] },
  ft: { factor: 0.3048, dimension: [1, 0, 0] }, in: { factor: 0.0254, dimension: [1, 0, 0] },
  m2: { factor: 1, dimension: [2, 0, 0] }, cm2: { factor: 0.0001, dimension: [2, 0, 0] },
  mm2: { factor: 1e-6, dimension: [2, 0, 0] }, ha: { factor: 10000, dimension: [2, 0, 0] },
  m3: { factor: 1, dimension: [3, 0, 0] }, l: { factor: 0.001, dimension: [3, 0, 0] },
  kg: { factor: 1, dimension: [0, 1, 0] }, g: { factor: 0.001, dimension: [0, 1, 0] },
  s: { factor: 1, dimension: [0, 0, 1] }, min: { factor: 60, dimension: [0, 0, 1] },
  h: { factor: 3600, dimension: [0, 0, 1] }, N: { factor: 1, dimension: [1, 1, -2] },
  kN: { factor: 1000, dimension: [1, 1, -2] }, Pa: { factor: 1, dimension: [-1, 1, -2] },
  kPa: { factor: 1000, dimension: [-1, 1, -2] }, MPa: { factor: 1e6, dimension: [-1, 1, -2] },
};
type Token = { kind: "number" | "name" | "op"; value: string };
function tokenize(source: string): Token[] {
  if (source.length > 512) throw new Error("Expresión demasiado larga (máximo 512 caracteres).");
  const tokens: Token[] = [];
  const re = /\s*(?:(\d+(?:\.\d*)?|\.\d+)(?:([eE][+-]?\d+))?|([A-Za-z][A-Za-z0-9]*)|(.))/gy;
  let pos = 0;
  while (pos < source.length) {
    if (source.slice(pos).trim().length === 0) break;
    re.lastIndex = pos;
    const m = re.exec(source);
    if (!m) throw new Error("Token no válido.");
    pos = re.lastIndex;
    if (m[1]) tokens.push({ kind: "number", value: m[1] + (m[2] ?? "") });
    else if (m[3]) tokens.push({ kind: "name", value: m[3] });
    else if ("+-*/^(),".includes(m[4])) tokens.push({ kind: "op", value: m[4] });
    else throw new Error(`Carácter no permitido: ${m[4]}`);
    if (tokens.length > 160) throw new Error("La expresión supera el límite de complejidad.");
  }
  return tokens;
}
export function evaluateExpression(source: string, variables: Record<string, Quantity> = {}): Quantity {
  const tokens = tokenize(source);
  let index = 0;
  const peek = () => tokens[index];
  const take = (value?: string) => {
    const token = tokens[index];
    if (!token || (value !== undefined && token.value !== value)) throw new Error(`Se esperaba '${value ?? "un token"}'.`);
    index++; return token;
  };
  const add = (a: Quantity, b: Quantity, sign: 1 | -1): Quantity => {
    if (a.dimension.some((v, i) => v !== b.dimension[i])) throw new Error("No se pueden sumar o restar magnitudes de dimensiones distintas.");
    return { value: a.value + sign * b.value, dimension: a.dimension };
  };
  const multiply = (a: Quantity, b: Quantity, sign: 1 | -1): Quantity => ({
    value: sign === 1 ? a.value * b.value : a.value / b.value,
    dimension: a.dimension.map((v, i) => v + sign * b.dimension[i]) as unknown as Dimension,
  });
  function primary(): Quantity {
    const t = peek();
    if (!t) throw new Error("Expresión incompleta.");
    if (t.value === "(") { take("("); const q = expression(); take(")"); return q; }
    if (t.kind === "number") {
      take(); const q = { value: Number(t.value), dimension: ZERO };
      if (peek()?.kind === "name" && units[peek()!.value]) {
        const u = units[take().value]; return { value: q.value * u.factor, dimension: u.dimension };
      }
      return q;
    }
    if (t.kind === "name") {
      take();
      if (t.value === "pi") return { value: Math.PI, dimension: ZERO };
      if (t.value === "e") return { value: Math.E, dimension: ZERO };
      if (peek()?.value === "(") {
        take("("); const arg = expression(); take(")");
        if (t.value !== "sqrt" && t.value !== "abs" && arg.dimension.some(Boolean)) throw new Error("Las funciones trigonométricas y logarítmicas requieren argumentos adimensionales.");
        const f: Record<string, (x: number) => number> = { sin: Math.sin, cos: Math.cos, tan: Math.tan, asin: Math.asin, acos: Math.acos, atan: Math.atan, sqrt: Math.sqrt, abs: Math.abs, ln: Math.log, log: Math.log10, exp: Math.exp };
        const fn = f[t.value]; if (!fn) throw new Error(`Función no admitida: ${t.value}`);
        if (t.value === "sqrt" && arg.dimension.some(v => v % 2 !== 0)) throw new Error("sqrt requiere exponentes dimensionales pares.");
        return { value: fn(arg.value), dimension: t.value === "sqrt" ? arg.dimension.map(v => v / 2) as unknown as Dimension : t.value === "abs" ? arg.dimension : ZERO };
      }
      if (variables[t.value]) return variables[t.value];
      throw new Error(`Variable o unidad desconocida: ${t.value}`);
    }
    throw new Error("Se esperaba un número, variable o paréntesis.");
  }
  function unary(): Quantity {
    if (peek()?.value === "+" || peek()?.value === "-") {
      const op = take().value;
      const q = unary();
      return { ...q, value: op === "-" ? -q.value : q.value };
    }
    return power();
  }
  function power(): Quantity {
    const a = primary();
    if (peek()?.value !== "^") return a;
    take("^");
    const b = unary(); // right-associative: 2^3^2 = 2^(3^2)
    if (b.dimension.some(Boolean) || !Number.isInteger(b.value)) throw new Error("El exponente debe ser un entero adimensional.");
    return { value: a.value ** b.value, dimension: a.dimension.map(v => v * b.value) as unknown as Dimension };
  }
  function term(): Quantity {
    let q = unary();
    while (peek()?.value === "*" || peek()?.value === "/") { const op = take().value; q = multiply(q, unary(), op === "*" ? 1 : -1); }
    return q;
  }
  function expression(): Quantity {
    let q = term();
    while (peek()?.value === "+" || peek()?.value === "-") { const op = take().value; q = add(q, term(), op === "+" ? 1 : -1); }
    return q;
  }
  const result = expression();
  if (index !== tokens.length) throw new Error(`Token inesperado: ${tokens[index].value}`);
  if (!Number.isFinite(result.value)) throw new Error("El resultado no es finito.");
  return result;
}
export function formatDimension(d: Dimension): string {
  if (d.every(v => v === 0)) return "adimensional";
  const names = ["m", "kg", "s"];
  return d.map((v, i) => v ? `${names[i]}${v === 1 ? "" : `^${v}`}` : "").filter(Boolean).join(" · ");
}
