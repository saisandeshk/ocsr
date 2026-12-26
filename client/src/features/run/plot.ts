// The arithmetic of a small picture: scales, round numbers beside them, and what is said of a value.
import type { Chart } from "../../../../shared/curves";
export type Scale = ((v: number) => number) & { back: (p: number) => number; from: [number, number]; log: boolean };

export function scale(from: [number, number], to: [number, number], log = false): Scale {
  const f = log ? Math.log10 : (v: number) => v;
  const [a, b] = from.map(f);
  const k = (to[1] - to[0]) / (b - a || 1);
  const s = ((v: number) => to[0] + (f(v) - a) * k) as Scale;
  s.back = (p) => (log ? 10 ** (a + (p - to[0]) / k) : a + (p - to[0]) / k);
  s.from = from;
  s.log = log;
  return s;
}
/** Round values that lie on a scale, about `n` of them. */
export function ticks(s: Scale, n: number): number[] {
  const [lo, hi] = s.from;
  if (s.log) {
    const all = [];
    for (let p = Math.floor(Math.log10(lo)); p <= Math.log10(hi); p++) for (const k of [1, 2, 5]) all.push(k * 10 ** p);
    const on = all.filter((v) => v >= lo && v <= hi);
    const tens = on.filter((v) => Number.isInteger(Math.log10(v) + 1e-9) || Math.abs(Math.log10(v) % 1) < 1e-9);
    return on.length <= n + 1
      ? on
      : tens.length > 1
        ? tens.filter((_, i) => i % Math.ceil(tens.length / (n + 1)) === 0)
        : on.filter((_, i) => i % 2 === 0);
  }
  if (!(hi > lo)) return [lo];
  const rough = (hi - lo) / n;
  const ten = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map((k) => k * ten).find((k) => k >= rough * 0.75)!;
  const out = [];
  for (let i = Math.ceil(lo / step - 1e-9); i * step <= hi + step * 1e-9; i++) out.push(+(i * step).toPrecision(12));
  return out;
}
/** Four digits that matter, and thousands as they are read. */
export function num(v: number | undefined | null, unit = ""): string {
  if (v === undefined || v === null || !Number.isFinite(v)) return "–";
  const a = Math.abs(v);
  const text =
    a >= 1e6
      ? `${+(v / 1e6).toPrecision(3)}M`
      : a >= 1e4
        ? `${+(v / 1e3).toPrecision(3)}K`
        : a && a < 1e-3
          ? v.toExponential(a < 1e-3 ? 1 : 2).replace(/\.0e/, "e")
          : String(+v.toPrecision(4));
  return text.replace("-", "−") + (unit === "%" ? "%" : unit ? ` ${unit}` : "");
}
/** The line through a noisy curve, or null where there is little noise or little to go by. */
export function smooth(points: [number, number][]): [number, number][] | null {
  const n = points.length;
  if (n < 60) return null;
  const v = points.map((p) => p[1]);
  // Compared are its jumps from one point to the next with how far it moves over a tenth of its way.
  const jumps = v.slice(1).reduce((s, y, i) => s + Math.abs(y - v[i]), 0) / (n - 1);
  const far = Math.max(1, Math.floor(n / 10));
  const way = v.slice(far).reduce((s, y, i) => s + Math.abs(y - v[i]), 0) / (n - far);
  if (jumps < way * 0.45) return null;
  const half = Math.max(2, Math.round(n / 50));
  let [sum, from, to] = [0, 0, 0];
  return points.map(([x], i) => {
    while (to < Math.min(n, i + half + 1)) sum += v[to++];
    while (from < i - half) sum -= v[from++];
    return [x, sum / (to - from)];
  });
}
/** A picture in words, for whoever cannot see it: about thirty points of each line. */
export const curved = (c: Chart) =>
  c.lines
    .map((l) => {
      const step = Math.ceil(l.points.length / 30);
      const some = l.points.filter((_, i) => i % step === 0 || i === l.points.length - 1);
      const lost = l.lost === undefined ? "" : `; no number any more from ${l.lost} on`;
      return `${l.name}: ${some.map(([x, y]) => `${num(x)}: ${num(y, l.unit)}`).join(", ")}${lost}`;
    })
    .join("\n");
