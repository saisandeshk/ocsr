// Where the boxes of a drawing go, and how its arrows run.
//
// Lists read from left to right, trees from top to bottom, what an array or a struct points at stands to its right.
// Between two moments as little as possible moves: while the same boxes are there and every arrow still runs in a way
// that reads well, everything stays where it is. A list that is being reversed keeps its nodes and turns its arrows.
import type { Arrow, Box, Scene } from "./scene";

export type Spot = { x: number; y: number };
export type Layout = {
  at: Map<string, Spot>;
  w: number;
  h: number;
  /** Sizes, as they were when the places were given out. */ size: Map<string, { w: number; h: number }>;
  /** Where a new row was begun. */ breaks: Set<string>;
  /** Nodes whose arrow leaves to the left. */ flipped: Set<string>;
};
type Block = { w: number; h: number; parts: [id: string, x: number, y: number][] };

/** Room above every box for names, below rows for index variables. */
const ABOVE = 19;
const below = (b: Box) => (b.kind === "row" || b.kind === "grid" ? 18 : 0);
const GAP = 40;
const APART = 34;
const BESIDE = 48;
const LEVEL = 32;

class Placer {
  private boxes: Map<string, Box>;
  private done = new Set<string>();
  private free = new Map<string, string[]>();
  private later: string[] = [];
  constructor(s: Scene) {
    this.boxes = s.boxes;
    for (const a of s.arrows)
      if (a.kind === "free" && a.tone !== "back") this.free.set(a.from, [...(this.free.get(a.from) ?? []), a.to]);
  }

  block(id: string): Block | null {
    const b = this.boxes.get(id);
    if (!b || this.done.has(id)) return null;
    return b.kind === "tree" ? this.tree(id) : b.kind === "node" ? this.chain(id) : this.beside(id);
  }
  /** What nobody has placed yet, because only a tree or a stray arrow leads there. */
  *rest() {
    for (const id of this.later) if (!this.done.has(id)) yield id;
    for (const id of this.boxes.keys()) if (!this.done.has(id)) yield id;
  }

  /** A box, and to its right whatever its rows point at. */
  private beside(id: string): Block {
    this.done.add(id);
    const b = this.boxes.get(id)!;
    const parts: Block["parts"] = [[id, 0, ABOVE]];
    let w = b.w;
    let h = ABOVE + b.h + below(b);
    let top = 0;
    let last = -Infinity;
    for (const r of b.right) {
      const k = this.block(r.to);
      if (!k) continue;
      const cell = b.cells.find((c) => c.key === r.cell)!;
      const t = this.boxes.get(r.to)!;
      const [, , ty] = k.parts[0];
      const y = Math.max(
        ABOVE + cell.y + cell.h / 2 - ty - (t.frame.y + Math.min(t.frame.h / 2, 16)),
        last === -Infinity ? -Infinity : last + 8,
      );
      for (const [i, x0, y0] of k.parts) parts.push([i, b.w + BESIDE + x0, y + y0]);
      w = Math.max(w, b.w + BESIDE + k.w);
      h = Math.max(h, y + k.h);
      top = Math.min(top, y);
      last = y + k.h;
    }
    return top < 0 ? { w, h: h - top, parts: parts.map(([i, x, y]) => [i, x, y - top]) } : { w, h, parts };
  }

  /** Nodes one after the other. What a node holds besides stands below it. */
  private chain(id: string): Block {
    const parts: Block["parts"] = [];
    let x = 0;
    let h = 0;
    let n: string | undefined = id;
    while (n && !this.done.has(n)) {
      const b: Box = this.boxes.get(n)!;
      if (b.kind !== "node") {
        const k = this.block(n);
        if (k) {
          for (const [i, x0, y0] of k.parts) parts.push([i, x + x0, y0]);
          x += k.w + GAP;
          h = Math.max(h, k.h);
        }
        break;
      }
      this.done.add(n);
      parts.push([n, x, ABOVE]);
      let w = b.w;
      let y = ABOVE + b.h;
      h = Math.max(h, y);
      for (const to of this.free.get(n) ?? []) {
        const k = this.block(to);
        if (!k) continue;
        for (const [i, x0, y0] of k.parts) parts.push([i, x + x0, y + 16 + y0]);
        w = Math.max(w, k.w);
        y += 16 + k.h;
        h = Math.max(h, y);
      }
      x += w + GAP;
      n = b.next;
    }
    return { w: Math.max(0, x - GAP), h, parts };
  }

  /** Every node centered over its children, subtrees as close to each other as their outlines allow. */
  private tree(id: string): Block {
    type Shape = { left: number[]; right: number[]; at: [string, number, number][] };
    const height = Math.max(...[...this.boxes.values()].filter((b) => b.kind === "tree").map((b) => b.h)) + LEVEL;
    const grow = (n: string, level: number): Shape => {
      this.done.add(n);
      const b = this.boxes.get(n)!;
      for (const t of this.free.get(n) ?? []) this.later.push(t);
      const kids: { s: Shape; side: number; x: number }[] = [];
      for (const k of b.below) {
        const t = this.boxes.get(k.to);
        if (!t || this.done.has(k.to)) continue;
        if (t.kind !== "tree") {
          this.later.push(k.to);
          continue;
        }
        kids.push({ s: grow(k.to, level + 1), side: k.side, x: 0 });
      }
      const out: Shape = { left: [-b.w / 2], right: [b.w / 2], at: [[n, 0, level]] };
      if (!kids.length) return out;
      kids.sort((p, q) => p.side - q.side);
      for (let i = 1; i < kids.length; i++) {
        let x = 0;
        for (let j = 0; j < i; j++)
          for (let l = 0; l < Math.min(kids[i].s.left.length, kids[j].s.right.length); l++)
            x = Math.max(x, kids[j].x + kids[j].s.right[l] + 16 - kids[i].s.left[l]);
        kids[i].x = x;
      }
      const middle =
        kids.length > 1 ? (kids[0].x + kids.at(-1)!.x) / 2 : kids[0].side ? -kids[0].side * (b.w / 2 + 6) : 0;
      for (const k of kids) {
        const x = k.x - middle;
        k.s.left.forEach((v, l) => {
          out.left[l + 1] = Math.min(out.left[l + 1] ?? Infinity, v + x);
          out.right[l + 1] = Math.max(out.right[l + 1] ?? -Infinity, k.s.right[l] + x);
        });
        for (const [i, x0, l] of k.s.at) out.at.push([i, x0 + x, l]);
      }
      return out;
    };
    const s = grow(id, 0);
    const from = Math.min(...s.left);
    const levels = s.left.length;
    return {
      w: Math.max(...s.right) - from,
      h: ABOVE + levels * height - LEVEL,
      parts: s.at.map(([i, x, l]) => [i, x - from - this.boxes.get(i)!.w / 2, ABOVE + l * height]),
    };
  }
}

/** Whether the old places still read well for what is there now. */
function stays(s: Scene, old: Layout): boolean {
  if (s.boxes.size !== old.at.size) return false;
  for (const [id, b] of s.boxes) {
    const was = old.size.get(id);
    if (!was || b.w > was.w || b.h > was.h) return false;
  }
  const rows = new Map<number, number[]>();
  for (const [id, b] of s.boxes)
    if (b.kind === "node") {
      const p = old.at.get(id)!;
      rows.set(p.y, [...(rows.get(p.y) ?? []), p.x]);
    }
  for (const [id, b] of s.boxes) {
    const p = old.at.get(id)!;
    if (b.next) {
      const q = old.at.get(b.next);
      const t = s.boxes.get(b.next)!;
      if (t.kind === "node" && b.next !== id) {
        if (!q || q.y !== p.y || q.x === p.x) return false;
        const lo = Math.min(p.x, q.x);
        const hi = Math.max(p.x, q.x);
        const between = rows.get(p.y)!.some((x) => x > lo && x < hi);
        if (between && !circular(s, id)) return false;
      }
    }
    for (const k of b.below) {
      const q = old.at.get(k.to);
      if (!q || q.y <= p.y || (k.side < 0 && q.x > p.x) || (k.side > 0 && q.x + s.boxes.get(k.to)!.w < p.x + b.w))
        return false;
    }
    for (const r of b.right) {
      const q = old.at.get(r.to);
      if (!q) return false;
      if (q.x < p.x + b.w && !shared(s, r.to)) return false;
    }
  }
  return true;
}
/** A list whose last node leads back to an earlier one. */
function circular(s: Scene, id: string) {
  const seen = new Set<string>();
  for (let n: string | undefined = id; n; n = s.boxes.get(n)?.next) {
    if (seen.has(n)) return true;
    seen.add(n);
  }
  return false;
}
const shared = (s: Scene, id: string) => s.arrows.filter((a) => a.to === id && a.tone !== "back").length > 1;

export function layout(s: Scene, width: number, old: Layout | null): Layout {
  const size = new Map([...s.boxes].map(([id, b]) => [id, { w: b.w, h: b.h }]));
  let at: Map<string, Spot>;
  let breaks = old?.breaks ?? new Set<string>();
  if (old && stays(s, old)) {
    at = old.at;
    for (const [id, w] of old.size)
      if (size.has(id)) size.set(id, { w: Math.max(w.w, size.get(id)!.w), h: Math.max(w.h, size.get(id)!.h) });
  } else {
    const p = new Placer(s);
    at = new Map();
    const next = new Set<string>();
    let x = 0;
    let y = 0;
    let tall = 0;
    const put = (id: string) => {
      const k = p.block(id);
      if (!k) return;
      if (x > 0 && (x + k.w > width || (breaks.has(id) && x + k.w > width * 0.8))) {
        x = 0;
        y += tall + 10;
        tall = 0;
        next.add(id);
      }
      for (const [i, x0, y0] of k.parts) at.set(i, { x: Math.round(x + x0), y: Math.round(y + y0) });
      x += k.w + APART;
      tall = Math.max(tall, k.h);
    };
    s.roots.forEach(put);
    for (const id of p.rest()) put(id);
    breaks = next;
  }
  let w = 0;
  let h = 0;
  const flipped = new Set<string>();
  for (const [id, b] of s.boxes) {
    const p = at.get(id)!;
    w = Math.max(w, p.x + b.w);
    h = Math.max(h, p.y + b.h + below(b));
    if (b.kind === "node" && b.next && b.next !== id) {
      const q = at.get(b.next);
      if (q && q.y === p.y && q.x < p.x && near(s, at, id, b.next)) flipped.add(id);
    }
  }
  return { at, w, h, size, breaks, flipped };
}
/** No other node stands between the two. */
function near(s: Scene, at: Map<string, Spot>, a: string, b: string) {
  const p = at.get(a)!;
  const q = at.get(b)!;
  const lo = Math.min(p.x, q.x);
  const hi = Math.max(p.x, q.x);
  for (const [id, x] of s.boxes) {
    if (x.kind !== "node" || id === a || id === b) continue;
    const r = at.get(id)!;
    if (r.y === p.y && r.x > lo && r.x < hi) return false;
  }
  return true;
}

/* ── Arrows ──────────────────────────────────────────────────────────────── */

type P = [number, number];
/** Every arrow is one curve with the same parts, so that one can turn into another. */
const r1 = (n: number) => Math.round(n * 10) / 10;
const curve = (a: P, b: P, c: P, d: P) =>
  `M${r1(a[0])} ${r1(a[1])}C${[b, c, d].map((p) => `${r1(p[0])} ${r1(p[1])}`).join(" ")}`;
const straight = (a: P, d: P) =>
  curve(
    a,
    [a[0] + (d[0] - a[0]) / 3, a[1] + (d[1] - a[1]) / 3],
    [a[0] + ((d[0] - a[0]) * 2) / 3, a[1] + ((d[1] - a[1]) * 2) / 3],
    d,
  );

/** Where a cell stands inside its box: a node whose arrow leaves to the left is drawn the other way round. */
export const cellX = (b: Box, x: number, w: number, flipped: boolean) => (flipped ? b.w - x - w : x);

export function wire(a: Arrow, s: Scene, l: Layout): string {
  const from = s.boxes.get(a.from)!;
  const to = s.boxes.get(a.to)!;
  const p = l.at.get(a.from)!;
  const q = l.at.get(a.to)!;
  const cell = from.cells.find((c) => c.key === a.cell);
  const flip = l.flipped.has(a.from);
  const f = { x: q.x + to.frame.x, y: q.y + to.frame.y, w: to.frame.w, h: to.frame.h };
  const start: P = cell
    ? [p.x + cellX(from, cell.x, cell.w, flip) + cell.w / 2, p.y + cell.y + cell.h / 2]
    : a.kind === "right"
      ? [p.x + from.w, p.y + Math.min(from.h / 2, 12)]
      : [p.x + from.w / 2, p.y + from.frame.y];
  if (a.kind === "below") {
    const k = from.below.find((x) => x.to === a.to)?.side ?? 0;
    const x = p.x + from.w / 2 + (k * from.w) / 4;
    return straight([x, p.y + from.h], [f.x + f.w / 2, f.y - 2]);
  }
  if (a.tone === "back") {
    if (from.kind === "tree") return straight([p.x + from.w / 2 + 7, p.y], [f.x + f.w / 2 + 7, f.y + f.h + 2]);
    const x1 = p.x + from.w * 0.4;
    const x2 = f.x + f.w * 0.6;
    const lift = Math.min(p.y, f.y) - 15;
    return curve([x1, p.y + from.frame.y], [x1, lift], [x2, lift], [x2, f.y - 2]);
  }
  if (a.into) {
    // to one cell of an array: from above, or from the side it is on
    const c = to.cells.find((x) => x.key === a.into) ?? to.cells.filter((x) => /^\d+$/.test(x.key)).at(-1)!;
    const x = q.x + c.x + (a.into === "end" ? c.w + 6 : c.w / 2);
    const under = start[1] > q.y + c.y + c.h;
    const y = under ? q.y + c.y + c.h + 2 : q.y + c.y - (c.label ? 13 : 2);
    const pull = Math.max(18, Math.abs(y - start[1]) / 2);
    return curve(
      start,
      [
        start[0] + (Math.abs(x - start[0]) > 60 ? Math.sign(x - start[0]) * 40 : 0),
        start[1] + (under ? -pull : pull) * (Math.abs(x - start[0]) > 60 ? 0 : 1),
      ],
      [x, y + (under ? pull : -pull)],
      [x, y],
    );
  }
  if (a.kind === "next" && a.from !== a.to && p.y === q.y) {
    if (near(s, l.at, a.from, a.to)) {
      const y = f.y + f.h / 2;
      return straight(start, q.x > p.x ? [f.x - 2, y] : [f.x + f.w + 2, y]);
    }
    const y = p.y + from.h;
    const x = f.x + f.w / 2;
    const drop = y + 26 + Math.min(30, Math.abs(start[0] - x) / 20);
    return curve([start[0], start[1]], [start[0], drop], [x, drop], [x, y + 2]);
  }
  if (a.from === a.to)
    return curve(start, [start[0] + 34, start[1] - 34], [f.x + f.w / 2 + 20, f.y - 34], [f.x + f.w / 2, f.y - 2]);
  const row = f.y + Math.min(f.h / 2, 14);
  if (start[0] < f.x - 6 && a.kind !== "next") {
    // Something stands in the way: go under it and arrive from below.
    const between = [...s.boxes].some(([id, b]) => {
      if (id === a.from || id === a.to) return false;
      const r = l.at.get(id)!;
      const x = r.x + b.frame.x;
      const y = r.y + b.frame.y;
      if (x + b.frame.w < start[0] || x > f.x) return false;
      const k = (Math.max(x, start[0]) - start[0]) / (f.x - start[0]);
      const at = start[1] + (row - start[1]) * Math.min(1, k + 0.1);
      return at > y - 3 && at < y + b.frame.h + 3;
    });
    if (between) {
      const x = f.x + f.w / 2;
      const low = Math.max(f.y + f.h, start[1]) + 30;
      return curve(start, [start[0] + 50, low], [x, low + 4], [x, f.y + f.h + 2]);
    }
  }
  if (start[0] < f.x - 6) {
    const d = Math.max(16, (f.x - start[0]) * 0.5);
    return curve(start, [start[0] + d, start[1]], [f.x - d, row], [f.x - 2, row]);
  }
  if (start[0] > f.x + f.w + 6) {
    const d = Math.max(26, (start[0] - f.x - f.w) * 0.45);
    return curve(start, [start[0], start[1] + (f.y > start[1] ? d : -d)], [f.x + f.w + d, row], [f.x + f.w + 2, row]);
  }
  const down = f.y > start[1];
  const y = down ? f.y - 2 : f.y + f.h + 2;
  const d = Math.max(14, Math.abs(y - start[1]) * 0.45);
  return curve(start, [start[0], start[1] + (down ? d : -d)], [f.x + f.w / 2, y - (down ? d : -d)], [f.x + f.w / 2, y]);
}
