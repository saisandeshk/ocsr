// Small pictures of what a function is given: a list as cells, a tree as a tree, a graph as nodes and edges. Each is an SVG that
// takes its colors from the theme (client/src/ui/drawn.css). What is said about a picture is data (`View`), so that the same input
// can carry the right answer and a wrong one. Which problem gets which picture stands in examples.ts.

/** Parts of a picture that are pointed at, by their number: cells and nodes from 0, a cell of a grid by row * columns + column, an edge
 *  as "e" and its number. */
export type Mark = {
  on: (number | string)[];
  /** One outline around all of them, which stand next to each other. */ whole?: boolean;
  /** A line through them, in this order. */ trail?: boolean;
  /** "q": what the question asks about. "both": what a wrong answer has in common with the right one. Without one it is the answer. */
  as?: "ok" | "bad" | "both" | "q";
};
type Row = (number | string | boolean | null)[];
export type View = { label?: string; marks?: Mark[] } & (
  | { kind: "cells"; values: Row; /** One more value for each cell, under it. */ under?: Row; bare?: boolean }
  | {
      kind: "bars";
      values: number[];
      /** How high the water stands over each. */ water?: number[];
      box?: [number, number, number];
    }
  | { kind: "grid"; rows: Row[]; /** Lines after every third cell. */ thirds?: boolean; triangle?: boolean }
  | { kind: "chain"; values: Row; cycle?: number }
  | { kind: "joined"; values: Row; other: Row; at: number; names: [string, string] }
  | { kind: "tree"; values: Row }
  | {
      kind: "graph";
      n: number;
      from: number;
      edges: number[][];
      directed?: boolean;
      /** A word beside each node. */ says?: Row;
    }
  | {
      kind: "spans";
      spans: number[][];
      /** What they become, in rows below them. */ then?: { spans: number[][]; as?: Mark["as"] }[];
    }
  | { kind: "points"; points: number[][]; lines?: [number, number][] }
);

type Drawn = { w: number; h: number; body: string };
/** The widths that a letter takes: JetBrains Mono at 12 pixels. */
const LETTER = 7.25;
const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const r = (n: number) => String(Math.round(n * 10) / 10);
const said = (v: unknown) => (v === null ? "None" : v === true ? "True" : v === false ? "False" : String(v));
const text = (x: number, y: number, s: string, c = "", more = "") =>
  `<text x="${r(x)}" y="${r(y)}"${c ? ` class="${c}"` : ""}${more}>${esc(s)}</text>`;
const rect = (x: number, y: number, w: number, h: number, c: string, rx = 0) =>
  `<rect x="${r(x)}" y="${r(y)}" width="${r(w)}" height="${r(h)}"${rx ? ` rx="${rx}"` : ""} class="${c}"/>`;
const line = (d: string, c: string) => `<path d="${d}" class="${c}"/>`;
const kindOf = (m: Mark) => "m" + (m.as ? " " + m.as : "");
/** The marks that hold a part, the weightiest last. */
const of = (marks: Mark[] | undefined, id: number | string) => (marks ?? []).filter((m) => m.on.includes(id));
/** A blank is something in a string. */
const letter = (v: unknown) => (v === " " ? "␣" : said(v));

function cells(v: View & { kind: "cells" }, room: number): Drawn {
  const all = [...v.values, ...(v.under ?? [])].map(letter);
  const w = Math.max(27, Math.ceil(Math.max(0, ...all.map((s) => s.length)) * LETTER) + 13);
  const per = Math.max(1, Math.min(v.values.length, Math.floor((room - 1) / w)));
  const [top, high, low] = [15, 28, v.under ? 24 : 0];
  const step = top + high + low + 9;
  let body = "";
  for (let a = 0; a < v.values.length; a += per) {
    const n = Math.min(per, v.values.length - a);
    const y = (a / per) * step + top;
    body += rect(0.5, y + 0.5, n * w, high, "box", 6);
    for (let i = 1; i < n; i++) body += line(`M${i * w + 0.5} ${y + 1}v${high - 1}`, "line");
    for (const m of v.marks ?? []) {
      const on = m.on.filter((i) => typeof i === "number" && i >= a && i < a + n) as number[];
      // A wrong stretch lies within the outline of the right one where they overlap, so that both can be seen.
      const d = m.as === "bad" ? 3 : 0;
      if (m.whole && on.length)
        body += rect(
          (Math.min(...on) - a) * w + 0.5 + d,
          y + 0.5 + d,
          on.length * w - 2 * d,
          high - 2 * d,
          kindOf(m),
          6 - d,
        );
      else for (const i of on) body += rect((i - a) * w + 0.5, y + 0.5, w, high, kindOf(m), 6);
    }
    for (let i = 0; i < n; i++) {
      const x = i * w + w / 2 + 0.5;
      const s = letter(v.values[a + i]);
      body += text(x, y - 5, String(a + i), "no") + text(x, y + 19, s, s === "␣" ? "dim" : "");
      if (v.under) body += text(x, y + high + 17, letter(v.under[a + i]), "under");
    }
  }
  return { w: per * w + 1, h: Math.ceil(v.values.length / per) * step - 9 + 1, body };
}

function bars(v: View & { kind: "bars" }, room: number): Drawn {
  const n = v.values.length;
  const longest = Math.max(1, ...v.values.map((x) => String(x).length));
  const w = Math.max(longest * 6.7 + 3, Math.min(30, Math.floor(room / n)));
  const most = Math.max(1, ...v.values);
  const unit = Math.min(22, 92 / most);
  const floor = Math.round(most * unit) + 4;
  const at = (i: number) => i * w;
  let body = "";
  v.water?.forEach((level, i) => {
    if (level > v.values[i])
      body += rect(
        at(i),
        floor - level * unit,
        w,
        (level - v.values[i]) * unit,
        "water" + (v.marks?.[0]?.as ? " " + v.marks[0].as : ""),
      );
  });
  v.values.forEach((x, i) => {
    const m = of(v.marks, i).at(-1);
    if (x > 0) body += rect(at(i) + 1.5, floor - x * unit, w - 3, x * unit, "bar" + (m ? " " + kindOf(m) : ""), 2);
    body += text(at(i) + w / 2, floor + 14, String(x), m ? "small on" : "small");
  });
  if (v.box)
    body += rect(at(v.box[0]), floor - v.box[2] * unit, (v.box[1] - v.box[0] + 1) * w, v.box[2] * unit, "m", 2);
  body += line(`M0 ${floor + 0.5}H${r(n * w)}`, "line");
  return { w: Math.ceil(n * w), h: floor + 18, body };
}

function grid(v: View & { kind: "grid" }, room: number): Drawn {
  const cols = Math.max(...v.rows.map((x) => x.length));
  const longest = Math.max(1, ...v.rows.flat().map((x) => said(x).length));
  const w = Math.max(27, Math.ceil(longest * LETTER) + 11);
  const h = 27;
  const [left, top] = v.triangle ? [0, 0] : [16, 15];
  const x = (row: number, c: number) => left + c * w + (v.triangle ? ((cols - v.rows[row].length) * w) / 2 : 0);
  const y = (row: number) => top + row * h;
  // Ones in a grid of zeros and ones are the land.
  const land = v.rows.flat().every((c) => c === 0 || c === 1);
  let body = "";
  const place = (id: number): [number, number] => [Math.floor(id / cols), id % cols];
  if (!v.triangle) {
    for (let c = 0; c < cols; c++) body += text(x(0, c) + w / 2, 10, String(c), "no");
    for (let i = 0; i < v.rows.length; i++) body += text(5, y(i) + 18, String(i), "no");
  }
  v.rows.forEach((row, i) =>
    row.forEach((c, j) => {
      body += rect(x(i, j) + 0.5, y(i) + 0.5, w, h, "cell" + (land && c === 1 ? " land" : ""), v.triangle ? 4 : 0);
    }),
  );
  if (v.thirds)
    for (const k of [3, 6])
      body +=
        line(`M${left + k * w + 0.5} ${top}v${v.rows.length * h}`, "strong") +
        line(`M${left} ${top + k * h + 0.5}h${cols * w}`, "strong");
  for (const m of v.marks ?? []) {
    const on = m.on.filter((i): i is number => typeof i === "number").map(place);
    if (m.trail) {
      body += on.map(([a, b]) => rect(x(a, b) + 0.5, y(a) + 0.5, w, h, "fill" + (m.as ? " " + m.as : ""))).join("");
      // The way is told by a small head on every border that it crosses, so that no number is struck through.
      on.slice(1).forEach(([c, d], i) => {
        const [a, b] = on[i];
        const [cx, cy] = [(x(a, b) + x(c, d) + w) / 2 + 0.5, (y(a) + y(c) + h) / 2 + 0.5];
        const far = Math.hypot(x(c, d) - x(a, b), y(c) - y(a)) || 1;
        const [ux, uy] = [(x(c, d) - x(a, b)) / far, (y(c) - y(a)) / far];
        const p = (k: number, l: number) => `${r(cx + ux * k - uy * l)} ${r(cy + uy * k + ux * l)}`;
        body += line(`M${p(-2.5, 4)}L${p(2.5, 0)}L${p(-2.5, -4)}`, "trail" + (m.as ? " " + m.as : ""));
      });
    } else if (m.whole && on.length) {
      const [a, b] = [Math.min(...on.map((p) => p[0])), Math.min(...on.map((p) => p[1]))];
      const [c, d] = [Math.max(...on.map((p) => p[0])), Math.max(...on.map((p) => p[1]))];
      body += rect(x(a, b) + 0.5, y(a) + 0.5, (d - b + 1) * w, (c - a + 1) * h, kindOf(m), 3);
    } else for (const [a, b] of on) body += rect(x(a, b) + 0.5, y(a) + 0.5, w, h, kindOf(m), 3);
  }
  v.rows.forEach((row, i) =>
    row.forEach((c, j) => {
      const s = letter(c);
      const dim = (land && c === 0) || s === "." || (v.thirds && c === 0);
      if (!(v.thirds && c === 0)) body += text(x(i, j) + w / 2 + 0.5, y(i) + 18, s, dim ? "dim" : "");
    }),
  );
  const whole = left + cols * w + 1;
  void room;
  return { w: whole, h: top + v.rows.length * h + 1, body };
}

/** An arrow from one point to another, with its head. */
function arrow(x1: number, y1: number, x2: number, y2: number, c: string, bend = 0): string {
  const [dx, dy] = [x2 - x1, y2 - y1];
  const d = Math.hypot(dx, dy) || 1;
  const [mx, my] = [(x1 + x2) / 2 - (dy / d) * bend, (y1 + y2) / 2 + (dx / d) * bend];
  const [hx, hy] = bend ? [x2 - mx, y2 - my] : [dx, dy];
  const h = Math.hypot(hx, hy) || 1;
  const [ux, uy] = [hx / h, hy / h];
  const p = (a: number, b: number) => `${r(x2 - ux * a - uy * b)} ${r(y2 - uy * a + ux * b)}`;
  return (
    line(bend ? `M${r(x1)} ${r(y1)}Q${r(mx)} ${r(my)} ${r(x2)} ${r(y2)}` : `M${r(x1)} ${r(y1)}L${r(x2)} ${r(y2)}`, c) +
    line(`M${p(5.5, 3.5)}L${r(x2)} ${r(y2)}L${p(5.5, -3.5)}`, c)
  );
}

const BOX = 28;
const GAP = 18;
function chain(v: View & { kind: "chain" }, room: number): Drawn {
  if (!v.values.length) return { w: 40, h: 20, body: text(0, 14, "None", "dim start") };
  const w = Math.max(BOX, Math.ceil(Math.max(...v.values.map((x) => said(x).length)) * LETTER) + 14);
  const loop = v.cycle !== undefined && v.cycle >= 0;
  const tail = loop ? 0 : 36;
  const per = Math.max(2, Math.floor((room - tail + GAP) / (w + GAP)));
  const n = v.values.length;
  const step = BOX + 24;
  const at = (i: number) => [(i % per) * (w + GAP), Math.floor(i / per) * step] as const;
  let body = "";
  v.values.forEach((x, i) => {
    const [a, b] = at(i);
    const m = of(v.marks, i).at(-1);
    body += rect(a + 0.5, b + 0.5, w, BOX, "box", 6) + (m ? rect(a + 0.5, b + 0.5, w, BOX, kindOf(m), 6) : "");
    body += text(a + w / 2 + 0.5, b + 19, said(x));
    if (i + 1 < n && (i + 1) % per) body += arrow(a + w + 1, b + BOX / 2, a + w + GAP - 1, b + BOX / 2, "way");
    else if (i + 1 < n)
      // On to the next row: down, back, and in from the left.
      body +=
        line(`M${r(a + w / 2)} ${b + BOX + 1}v11H${r(w / 2)}`, "way") +
        arrow(w / 2, b + BOX + 12, w / 2, b + step - 1, "way");
    else if (!loop)
      body +=
        arrow(a + w + 1, b + BOX / 2, a + w + GAP - 1, b + BOX / 2, "way") +
        text(a + w + GAP + 2, b + 18, "None", "dim start");
  });
  const rows = Math.ceil(n / per);
  let [wide, high] = [Math.min(n, per) * (w + GAP) - GAP + (rows === 1 ? tail + GAP - 16 : 1), rows * step - 24 + 1];
  if (loop) {
    const [a, b] = at(n - 1);
    const [c, d] = at(v.cycle!);
    const [x1, x2] = [a + w / 2 + (v.cycle === n - 1 ? 7 : 0), c + w / 2 - (v.cycle === n - 1 ? 7 : 0)];
    const down = high + 13;
    body +=
      line(`M${r(x1)} ${b + BOX + 1}V${down - 5}q0 5 -5 5H${r(x2 + 5)}q-5 0 -5 -5`, "way loop") +
      arrow(x2, down - 5, x2, d + BOX + 2, "way loop");
    high = down + 1;
  }
  return { w: Math.max(wide, rows > 1 ? per * (w + GAP) - GAP + 1 : 0), h: high, body };
}

/** Two linked lists that run into each other. */
function joined(v: View & { kind: "joined" }, room: number): Drawn {
  const w = Math.max(
    BOX,
    Math.ceil(Math.max(...[...v.values, ...v.other].map((x) => said(x).length), 1) * LETTER) + 14,
  );
  const before = v.at;
  const own = v.other.length;
  const start = Math.max(before, own);
  const count = start - before + v.values.length;
  const gap = Math.min(GAP, Math.floor((room - 34) / count) - w);
  if (gap < 9) return chain({ kind: "chain", values: v.values, marks: v.marks }, room);
  const one = w + gap;
  const [y1, y2] = [0, 44];
  let body = "";
  const node = (x: number, y: number, s: unknown, id: number) => {
    const m = of(v.marks, id).at(-1);
    body +=
      rect(x + 0.5, y + 0.5, w, BOX, "box", 6) +
      (m ? rect(x + 0.5, y + 0.5, w, BOX, kindOf(m), 6) : "") +
      text(x + w / 2 + 0.5, y + 19, said(s));
  };
  const top = 20;
  const x0 = (i: number) => (start - before + i) * one;
  v.values.forEach((x, i) => {
    node(x0(i), y1 + top, x, i);
    const last = i + 1 === v.values.length;
    body += arrow(x0(i) + w + 1, y1 + top + BOX / 2, x0(i) + w + gap - 1, y1 + top + BOX / 2, "way");
    if (last) body += text(x0(i) + w + gap + 2, y1 + top + 18, "None", "dim start");
  });
  v.other.forEach((x, i) => {
    const a = (start - own + i) * one;
    node(a, y2 + top, x, -1 - i);
    if (i + 1 < own) body += arrow(a + w + 1, y2 + top + BOX / 2, a + w + gap - 1, y2 + top + BOX / 2, "way");
    else body += arrow(a + w + 1, y2 + top + BOX / 2, x0(before) + w / 2 - 4, y1 + top + BOX + 2, "way");
  });
  body +=
    text(x0(0), 12, v.names[0], "name") +
    (own ? text((start - own) * one, y2 + top + BOX + 14, v.names[1], "name") : "");
  return { w: x0(v.values.length - 1) + w + gap + 34, h: y2 + top + BOX + 18, body };
}

/* ── trees ── */
export type Twig = { id: number; value: unknown; left?: Twig; right?: Twig; up?: Twig };
/** The nodes of a list that goes row by row, None for a child that is missing. The list leaves out what stands below a gap. */
export function twigs(values: Row): Twig[] {
  if (!values.length || values[0] === null) return [];
  const all: Twig[] = [{ id: 0, value: values[0] }];
  let i = 1;
  for (const t of all)
    for (const side of ["left", "right"] as const)
      if (i < values.length) {
        if (values[i] !== null) all.push((t[side] = { id: i, value: values[i], up: t }));
        i++;
      }
  return all;
}
function tree(v: View & { kind: "tree" }, room: number): Drawn {
  const all = twigs(v.values);
  if (!all.length) return { w: 60, h: 20, body: text(0, 14, "no nodes", "dim start") };
  const longest = Math.max(...all.map((t) => said(t.value).length));
  const w = Math.max(27, Math.ceil(longest * LETTER) + 12);
  // Every subtree is set by itself and says how far it reaches to both sides in each row below it.
  const x = new Map<Twig, number>();
  const gap = w + 9;
  const set = (t: Twig): { l: number[]; r: number[] } => {
    const [a, b] = [t.left && set(t.left), t.right && set(t.right)];
    let apart = gap;
    if (a && b) a.r.forEach((far, i) => b.l[i] !== undefined && (apart = Math.max(apart, far - b.l[i] + gap)));
    const [da, db] = a && b ? [-apart / 2, apart / 2] : [-gap / 2, gap / 2];
    if (a) x.set(t.left!, da);
    if (b) x.set(t.right!, db);
    const deep = Math.max(a?.l.length ?? 0, b?.l.length ?? 0);
    const l = [0];
    const rr = [0];
    for (let i = 0; i < deep; i++) {
      l.push(Math.min(a?.l[i] === undefined ? Infinity : a.l[i] + da, b?.l[i] === undefined ? Infinity : b.l[i] + db));
      rr.push(
        Math.max(a?.r[i] === undefined ? -Infinity : a.r[i] + da, b?.r[i] === undefined ? -Infinity : b.r[i] + db),
      );
    }
    return { l, r: rr };
  };
  const reach = set(all[0]);
  const left = -Math.min(...reach.l) + w / 2 + 0.5;
  const at = new Map<Twig, [number, number]>([[all[0], [left, 14.5]]]);
  for (const t of all)
    for (const c of [t.left, t.right]) if (c) at.set(c, [at.get(t)![0] + x.get(c)!, at.get(t)![1] + 43]);
  const on = (id: number) => of(v.marks, id).at(-1);
  let body = "";
  for (const t of all)
    if (t.up) {
      const [[a, b], [c, d]] = [at.get(t.up)!, at.get(t)!];
      const m = v.marks?.find((m) => m.trail && m.on.includes(t.id) && m.on.includes(t.up!.id));
      body += line(`M${r(a)} ${r(b)}L${r(c)} ${r(d)}`, m ? "way on" + (m.as ? " " + m.as : "") : "way");
    }
  for (const t of all) {
    const [a, b] = at.get(t)!;
    const m = on(t.id);
    body +=
      rect(a - w / 2, b - 13.5, w, 27, "node", 13.5) + (m ? rect(a - w / 2, b - 13.5, w, 27, kindOf(m), 13.5) : "");
    body += text(a, b + 4.5, said(t.value));
  }
  void room;
  return { w: left + Math.max(...reach.r) + w / 2 + 0.5, h: reach.l.length * 43 - 14, body };
}

/* ── graphs ── */
type Spot = [number, number];
/** Places for the nodes of one connected piece: as far from each other as they are in the graph, and with few crossings. */
function placed(ids: number[], links: [number, number][]): Spot[] {
  const n = ids.length;
  if (n === 1) return [[0, 0]];
  const far = ids.map((_, i) => ids.map((_, j) => (i === j ? 0 : Infinity)));
  for (const [a, b] of links) far[a][b] = far[b][a] = 1;
  for (let k = 0; k < n; k++)
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) far[i][j] = Math.min(far[i][j], far[i][k] + far[k][j]);
  let best: Spot[] = [];
  let least = Infinity;
  for (let turn = 0; turn < 28; turn++) {
    // Each try begins on a circle in another order. The same graph always gets the same picture.
    const dice = ids.map((_, i) => (Math.sin((i + 1) * 12.9898 + turn * 78.233) * 43758.5453) % 1);
    const order = ids.map((_, i) => i).sort((a, b) => dice[a] - dice[b]);
    const p: Spot[] = ids.map(() => [0, 0]);
    (turn ? order : ids.map((_, i) => i)).forEach(
      (k, i) => (p[k] = [Math.cos((2 * Math.PI * i) / n) * n * 0.2, Math.sin((2 * Math.PI * i) / n) * n * 0.2]),
    );
    for (let step = 0; step < 90; step++)
      for (let i = 0; i < n; i++) {
        let [x, y, all] = [0, 0, 0];
        for (let j = 0; j < n; j++)
          if (i !== j) {
            const w = 1 / far[i][j] ** 2;
            const [dx, dy] = [p[i][0] - p[j][0], p[i][1] - p[j][1]];
            const d = Math.hypot(dx, dy) || 1e-3;
            x += w * (p[j][0] + (dx / d) * far[i][j]);
            y += w * (p[j][1] + (dy / d) * far[i][j]);
            all += w;
          }
        p[i] = [x / all, y / all];
      }
    let cost = 0;
    const side = (a: Spot, b: Spot, c: Spot) =>
      Math.sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]));
    links.forEach(([a, b], i) => {
      for (const [c, d] of links.slice(i + 1))
        if (
          new Set([a, b, c, d]).size === 4 &&
          side(p[a], p[b], p[c]) !== side(p[a], p[b], p[d]) &&
          side(p[c], p[d], p[a]) !== side(p[c], p[d], p[b])
        )
          cost += 1;
      for (let k = 0; k < n; k++)
        if (k !== a && k !== b) {
          // A line that runs over a node says something that is not so.
          const [dx, dy] = [p[b][0] - p[a][0], p[b][1] - p[a][1]];
          const t = Math.max(
            0,
            Math.min(1, ((p[k][0] - p[a][0]) * dx + (p[k][1] - p[a][1]) * dy) / (dx * dx + dy * dy || 1)),
          );
          const d = Math.hypot(p[k][0] - p[a][0] - t * dx, p[k][1] - p[a][1] - t * dy);
          if (d < 0.38) cost += 3 + (0.38 - d) * 10;
        }
    });
    if (cost < least - 1e-6) [best, least] = [p, cost];
  }
  // Turned so that it lies: a page is wider than what stands on it is high.
  let flat = Infinity;
  let out = best;
  for (let k = 0; k < 36; k++) {
    const [c, s] = [Math.cos((k * Math.PI) / 36), Math.sin((k * Math.PI) / 36)];
    const q = best.map(([x, y]): Spot => [x * c - y * s, x * s + y * c]);
    const ys = q.map((p) => p[1]);
    const high = Math.max(...ys) - Math.min(...ys);
    if (high < flat - 1e-6) [flat, out] = [high, q];
  }
  // The first node stands on the left.
  const middle = out.reduce((s, p) => s + p[0], 0) / n;
  return out[0][0] > middle + 1e-6 ? out.map(([x, y]) => [-x, y]) : out;
}
function graph(v: View & { kind: "graph" }, room: number): Drawn {
  const { n, from } = v;
  const edges = v.edges.map((e) => [e[0] - from, e[1] - from, e[2]]);
  const weighted = v.edges.some((e) => e.length > 2);
  const root = Array.from({ length: n }, (_, i) => i);
  const find = (i: number): number => (root[i] === i ? i : (root[i] = find(root[i])));
  for (const [a, b] of edges) root[Math.max(find(a), find(b))] = Math.min(find(a), find(b));
  const pieces = root
    .map((_, i) => i)
    .filter((i) => find(i) === i)
    .map((k) => root.map((_, i) => i).filter((i) => find(i) === k));
  const longest = Math.max(1, ...root.map((_, i) => String(i + from).length), ...(v.says ?? []).map(() => 1));
  const w = Math.max(27, longest * LETTER + 13);
  const under = v.says ? 15 : 0;
  const long = weighted ? 70 + 7 * Math.max(...edges.map((e) => String(e[2]).length)) : 62;
  const pad = w / 2 + 1;
  const at: Spot[] = [];
  // A node that points to itself does so above itself.
  let [x, y, high, wide] = [0, edges.some(([a, b]) => a === b) ? 13 : 0, 0, 0];
  for (const ids of pieces) {
    const links = edges
      .filter(([a, b]) => a !== b && ids.includes(a))
      .map(([a, b]): [number, number] => [ids.indexOf(a), ids.indexOf(b)]);
    const p = placed(ids, links);
    const [xs, ys] = [p.map((q) => q[0]), p.map((q) => q[1])];
    const [x0, y0] = [Math.min(...xs), Math.min(...ys)];
    const k = Math.min(long, Math.max(34, (room - 2 * pad) / (Math.max(...xs) - x0 || 1)));
    const across = (Math.max(...xs) - x0) * k + 2 * pad;
    if (x && x + across > room) [x, y, high] = [0, y + high + 12, 0];
    ids.forEach((id, i) => (at[id] = [x + pad + (p[i][0] - x0) * k, y + 14.5 + (p[i][1] - y0) * k]));
    wide = Math.max(wide, x + across);
    high = Math.max(high, (Math.max(...ys) - y0) * k + 29 + under);
    x += across + 16;
  }
  let body = "";
  let words = "";
  const seen = new Map<string, number>();
  edges.forEach(([a, b, cost], i) => {
    const m = of(v.marks, "e" + i).at(-1);
    const c = "way" + (m ? " on" + (m.as ? " " + m.as : "") : "");
    const [[x1, y1], [x2, y2]] = [at[a], at[b]];
    if (a === b) {
      body += line(`M${r(x1 - 6)} ${r(y1 - 12)}c-6 -16 18 -16 12 0`, c);
      return;
    }
    const d = Math.hypot(x2 - x1, y2 - y1) || 1;
    const key = v.directed ? `${a} ${b}` : `${Math.min(a, b)} ${Math.max(a, b)}`;
    const again = seen.get(key) ?? 0;
    seen.set(key, again + 1);
    const both = v.directed && edges.some((e) => e[0] === b && e[1] === a);
    const bend = (both ? 9 : 0) + again * 12;
    const cut = (from: number) => {
      // Where the line meets the node, which is a circle, or a bar with round ends.
      const [ux, uy] = [Math.abs(x2 - x1) / d, Math.abs(y2 - y1) / d];
      return from + Math.min(w / 2 / (ux || 1e-3), 13.5 / (uy || 1e-3), Math.hypot(w / 2, 13.5) * 0.86);
    };
    const [ux, uy] = [(x2 - x1) / d, (y2 - y1) / d];
    const [p, q] = [cut(0), cut(1.5)];
    if (v.directed) body += arrow(x1 + ux * p, y1 + uy * p, x2 - ux * q, y2 - uy * q, c, bend);
    else
      body += line(
        bend
          ? `M${r(x1)} ${r(y1)}Q${r((x1 + x2) / 2 - uy * bend)} ${r((y1 + y2) / 2 + ux * bend)} ${r(x2)} ${r(y2)}`
          : `M${r(x1)} ${r(y1)}L${r(x2)} ${r(y2)}`,
        c,
      );
    if (cost !== undefined) {
      const s = String(cost);
      // Two that run against each other keep their numbers apart, each nearer to where it comes from.
      const k = both ? 0.36 : 0.5;
      const [mx, my] = [x1 + (x2 - x1) * k - uy * bend * 0.5, y1 + (y2 - y1) * k + ux * bend * 0.5];
      words +=
        rect(mx - s.length * 3.4 - 3, my - 7.5, s.length * 6.8 + 6, 15, "gap") +
        text(mx, my + 4, s, m ? "small on" : "small");
    }
  });
  body += words;
  for (let i = 0; i < n; i++) {
    const [a, b] = at[i];
    const m = of(v.marks, i).at(-1);
    body +=
      rect(a - w / 2, b - 13.5, w, 27, "node", 13.5) +
      (m ? rect(a - w / 2, b - 13.5, w, 27, kindOf(m), 13.5) : "") +
      text(a, b + 4.5, String(i + from));
    if (v.says) body += text(a, b + 27, said(v.says[i]), "small on");
  }
  return { w: wide, h: y + high, body };
}

/** Stretches of a line, each on a row of its own, and below them what becomes of them. */
function spans(v: View & { kind: "spans" }, room: number): Drawn {
  const all = [...v.spans, ...(v.then ?? []).flatMap((t) => t.spans)];
  const [lo, hi] = [Math.min(...all.map((s) => s[0])), Math.max(...all.map((s) => s[1]))];
  const k = Math.min(44, (Math.min(room, 420) - 20) / (hi - lo || 1));
  const w = Math.max(60, Math.ceil(20 + (hi - lo) * k));
  const x = (n: number) => 10 + (n - lo) * k;
  let body = "";
  const row = (s: number[], y: number, c: string) => {
    body += rect(x(s[0]) - 1, y + 4, Math.max(3, x(s[1]) - x(s[0]) + 2), 7, c, 3.5);
  };
  // Bars that do not touch share a row.
  const pack = (list: number[][]) => {
    const lanes: number[][][] = [];
    return list.map((s) => {
      const free = lanes.findIndex((l) => l.every((o) => x(s[0]) - x(o[1]) > 8 || x(o[0]) - x(s[1]) > 8));
      const i = free < 0 ? lanes.length : free;
      (lanes[i] ??= []).push(s);
      return i;
    });
  };
  const lanes = pack(v.spans);
  const own = Math.max(...lanes) + 1;
  v.spans.forEach((s, i) => {
    const m = of(v.marks, i).at(-1);
    row(s, lanes[i] * 14, "span" + (m ? " " + kindOf(m) : ""));
  });
  let y = own * 14 + 2;
  for (const t of v.then ?? []) {
    const l = pack(t.spans);
    t.spans.forEach((s, i) => row(s, y + l[i] * 14, "span " + kindOf({ on: [], as: t.as })));
    y += (Math.max(-1, ...l) + 1) * 14 + 2;
  }
  body += line(`M10 ${y + 3.5}H${w - 10}`, "line");
  let last = -99;
  for (const n of [...new Set(all.flatMap((s) => [s[0], s[1]]))].sort((a, b) => a - b)) {
    body += line(`M${r(x(n))} ${y + 1}v5`, "line");
    const half = String(n).length * 3.3;
    const mid = Math.max(half, Math.min(w - half, x(n)));
    if (mid - half > last + 5) {
      body += text(mid, y + 18, String(n), "small");
      last = mid + half;
    }
  }
  return { w, h: y + 22, body };
}

/** Points on a plane. Their numbers stand at its edges. */
function points(v: View & { kind: "points" }, room: number): Drawn {
  const [xs, ys] = [v.points.map((p) => p[0]), v.points.map((p) => p[1])];
  const [x0, x1, y0, y1] = [Math.min(0, ...xs), Math.max(0, ...xs), Math.min(0, ...ys), Math.max(0, ...ys)];
  const left = Math.max(...ys.map((y) => String(y).length)) * 6.7 + 14;
  const top = 8;
  const k = Math.min(30, (Math.min(room, 320) - left - 14) / (x1 - x0 || 1), 140 / (y1 - y0 || 1));
  const at = (p: number[]): Spot => [left + (p[0] - x0) * k, top + (y1 - p[1]) * k];
  const [w, h] = [left + (x1 - x0) * k + 14, top + (y1 - y0) * k + 9];
  const [ox, oy] = at([0, 0]);
  let body = line(`M${r(left - 7)} ${r(oy)}H${r(w - 5)}`, "line") + line(`M${r(ox)} 0V${r(h)}`, "line");
  let last = -99;
  for (const x of [...new Set(xs)].sort((a, b) => a - b)) {
    const half = String(x).length * 3.3;
    if (at([x, 0])[0] - half <= last + 4) continue;
    body += text(at([x, 0])[0], h + 11, String(x), "small");
    last = at([x, 0])[0] + half;
  }
  last = 999;
  for (const y of [...new Set(ys)].sort((a, b) => a - b)) {
    if (at([0, y])[1] > last - 12) continue;
    last = at([0, y])[1];
    body += text(left - 12, last + 4, String(y), "small end");
  }
  v.lines?.forEach(
    ([a, b]) => (body += line(`M${at(v.points[a]).map(r).join(" ")}L${at(v.points[b]).map(r).join(" ")}`, "way on")),
  );
  v.points.forEach((p, i) => {
    const [a, b] = at(p);
    const m = of(v.marks, i).at(-1);
    body += `<circle cx="${r(a)}" cy="${r(b)}" r="4" class="dot${m ? " " + kindOf(m) : ""}"/>`;
  });
  return { w, h: h + 14, body };
}

const HOW = { cells, bars, grid, chain, joined, tree, graph, spans, points } as const;
/** All of them as one SVG that wants at most this much room: rows under each other, and what is as high as wide side by side. */
function sheet(views: View[], room: number): Drawn {
  const beside = (v?: View) => v?.kind === "tree" || v?.kind === "grid";
  let [w, x, y, low, body] = [0, 0, 0, 0, ""];
  views.forEach((v, i) => {
    const d = (HOW[v.kind] as (v: View, room: number) => Drawn)(v, room);
    const wide = Math.max(d.w, v.label ? v.label.length * 6.6 : 0);
    if (i && beside(v) && beside(views[i - 1]) && x + 32 + wide <= room) x += 32;
    else [x, y] = [0, i ? low + 14 : 0];
    if (v.label) body += text(x, y + 10, v.label, "name");
    const top = y + (v.label ? 17 : 0);
    body += x || top ? `<g transform="translate(${r(x)} ${r(top)})">${d.body}</g>` : d.body;
    x += wide;
    w = Math.max(w, x);
    low = Math.max(low, top + d.h);
  });
  return { w: Math.ceil(w), h: Math.ceil(low), body };
}
const svg = (d: Drawn, c: string) =>
  `<svg class="${c}" width="${d.w}" height="${d.h}" viewBox="0 0 ${d.w} ${d.h}" aria-hidden="true">${d.body}</svg>`;
/** What fits beside code in a narrow pane, and in a wide one. */
const [NARROW, WIDE] = [286, 600];
/** The picture, once for each kind of pane where that makes a difference. */
export function draw(views: View[]): string {
  if (!views.length) return "";
  const [a, b] = [sheet(views, NARROW), sheet(views, WIDE)];
  return `<div class="drawn">${a.body === b.body ? svg(a, "") : svg(a, "narrow") + svg(b, "wide")}</div>`;
}
