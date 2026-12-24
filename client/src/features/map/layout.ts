// Where everything on the map goes. Three drawings of the same stations: the whole system, one line in stages, and the way to a goal.
// Each is made for the size of the window, so that at its natural zoom it fills the window and every name can be read.
import type { Atlas } from "../../../../shared/types";
import { depths, ranks } from "./graph.ts";

export type Name = {
  lines: string[];
  w: number;
  /** From the station to the box around the name. */ dx: number;
  dy: number;
  center: boolean;
};
export type Spot = {
  id: string;
  x: number;
  y: number;
  r: number;
  path: string;
  /** Belongs to another line and is only passing by. */ guest?: boolean;
  /** Several lines meet here. */ hub?: boolean;
  no?: number;
  end?: boolean;
  name: Name;
};
export type Track = {
  key: string;
  from: string;
  to: string;
  path: string;
  kind: "line" | "feed" | "need" | "help" | "way";
  pts: Float32Array;
};
/** A line's name: at its end, or above the station where the way changes to it. */
export type Tag = { path: string; x: number; y: number; above?: boolean };
export type Scene = {
  kind: "system" | "line" | "way";
  key: string;
  w: number;
  h: number;
  spots: Map<string, Spot>;
  tracks: Track[];
  tags: Tag[];
  stages: { x: number; text: string }[];
  /** Height of the band at the top that holds the stages. */ head: number;
};
export type Size = { w: number; h: number; /** Pixels at the top that something lies over. */ head?: number };
export type Measure = (text: string) => number;

export const LINE = 16;
export const POINTS = 64;
type Pt = [number, number];

/** A path of straight runs and soft bends, always as the same number of points, closer together in the bends: any two can be blended into each other. */
export function trace(corners: Pt[], bend: number): Float32Array {
  const fine: Pt[] = [corners[0]];
  for (let i = 1; i < corners.length - 1; i++) {
    const [p, c, n] = [corners[i - 1], corners[i], corners[i + 1]];
    const a = Math.hypot(c[0] - p[0], c[1] - p[1]);
    const b = Math.hypot(n[0] - c[0], n[1] - c[1]);
    const r = Math.min(bend, a / 2, b / 2);
    if (r < 0.5) {
      fine.push(c);
      continue;
    }
    const s: Pt = [c[0] + ((p[0] - c[0]) * r) / a, c[1] + ((p[1] - c[1]) * r) / a];
    const e: Pt = [c[0] + ((n[0] - c[0]) * r) / b, c[1] + ((n[1] - c[1]) * r) / b];
    for (let k = 0; k <= 8; k++) {
      const t = k / 8;
      const u = 1 - t;
      fine.push([u * u * s[0] + 2 * u * t * c[0] + t * t * e[0], u * u * s[1] + 2 * u * t * c[1] + t * t * e[1]]);
    }
  }
  fine.push(corners.at(-1)!);
  return even(fine);
}
function even(fine: Pt[]): Float32Array {
  const at = [0];
  const turn = (i: number) => {
    if (i < 1 || i >= fine.length - 1) return 0;
    const [a, b, c] = [fine[i - 1], fine[i], fine[i + 1]];
    const d = Math.atan2(c[1] - b[1], c[0] - b[0]) - Math.atan2(b[1] - a[1], b[0] - a[0]);
    return Math.abs(Math.atan2(Math.sin(d), Math.cos(d)));
  };
  for (let i = 1; i < fine.length; i++)
    at.push(
      at[i - 1] + Math.hypot(fine[i][0] - fine[i - 1][0], fine[i][1] - fine[i - 1][1]) + 90 * (turn(i - 1) + turn(i)),
    );
  const out = new Float32Array(POINTS * 2);
  const all = at.at(-1)!;
  let j = 0;
  for (let i = 0; i < POINTS; i++) {
    const d = (all * i) / (POINTS - 1);
    while (j < fine.length - 2 && at[j + 1] < d) j++;
    const t = at[j + 1] > at[j] ? Math.min(1, (d - at[j]) / (at[j + 1] - at[j])) : 0;
    out[i * 2] = fine[j][0] + (fine[j + 1][0] - fine[j][0]) * t;
    out[i * 2 + 1] = fine[j][1] + (fine[j + 1][1] - fine[j][1]) * t;
  }
  return out;
}

/** Breaks a name into lines of similar length, as few as fit, and after a colon when it can. */
export function wrap(text: string, max: number, measure: Measure, most = 2): { lines: string[]; w: number } {
  const words = text.split(" ");
  const width = (l: string[]) => Math.max(...l.map(measure));
  if (measure(text) <= max || words.length < 2) return { lines: [text], w: measure(text) };
  let best = [text];
  const cost = (l: string[]) => width(l) - (width(l) <= max && l.slice(0, -1).some((x) => x.endsWith(":")) ? 60 : 0);
  const split = (from: number, left: number, sofar: string[]) => {
    if (left === 1) {
      const l = [...sofar, words.slice(from).join(" ")];
      if (cost(l) < cost(best) - 0.5) best = l;
      return;
    }
    for (let i = from + 1; i <= words.length - left + 1; i++)
      split(i, left - 1, [...sofar, words.slice(from, i).join(" ")]);
  };
  for (let n = 2; n <= Math.min(most, words.length); n++) {
    split(0, n, []);
    if (width(best) <= max) break;
  }
  return { lines: best, w: width(best) };
}

/* ── The system: every line in its own lane, leaving the station that feeds it ───────────────────────── */

export function system(a: Atlas, size: Size, measure: Measure): Scene {
  const depth = depths(a);
  const rank = ranks(a);
  const home = (t: string) => a.topics[t].paths[0];
  const lines = a.paths.map((p) => p.id);
  const on = new Map(lines.map((l) => [l, [] as string[]]));
  for (const t of Object.keys(a.topics)) on.get(home(t))?.push(t);
  for (const l of on.values()) l.sort((x, y) => depth.get(x)! - depth.get(y)! || rank.get(x)! - rank.get(y)!);
  // Every station stands to the right of what it needs, one step at a time along its line.
  const slot = new Map<string, number>();
  const prev = new Map<string, string>();
  for (const l of on.values()) l.forEach((t, i) => i && prev.set(t, l[i - 1]));
  const place = (t: string): number => {
    if (slot.has(t)) return slot.get(t)!;
    slot.set(t, 0);
    const p = prev.get(t);
    const v = Math.max(
      p ? place(p) + 1 : 0,
      ...a.topics[t].needs.filter((n) => a.topics[n]).map((n) => place(n) + (home(n) === home(t) ? 1 : 1.6)),
    );
    slot.set(t, v);
    return v;
  };
  Object.keys(a.topics).forEach(place);
  // Then stations spread out along their line, as far as what they need and open allows: more room for names.
  const next = new Map([...prev].map(([t, p]) => [p, t]));
  const last = Math.max(...slot.values());
  for (let pass = 0; pass < 40; pass++)
    for (const l of on.values())
      for (const t of pass % 2 ? l.toReversed() : l) {
        const p = prev.get(t);
        const n = next.get(t);
        const low = Math.max(
          p ? slot.get(p)! + 1 : 0,
          ...a.topics[t].needs.filter((x) => a.topics[x]).map((x) => slot.get(x)! + 1),
        );
        const high = Math.min(
          n ? slot.get(n)! - 1 : last,
          ...a.topics[t].opens.filter((x) => a.topics[x]).map((x) => slot.get(x)! - 1),
        );
        slot.set(t, Math.max(low, Math.min(high, p && n ? (slot.get(p)! + slot.get(n)!) / 2 : slot.get(t)!)));
      }
  const feeds = Object.values(a.topics).flatMap((t) =>
    t.needs.filter((n) => a.topics[n] && home(n) !== home(t.id)).map((n) => ({ from: n, to: t.id })),
  );
  const lane = lanes(
    lines.filter((l) => on.get(l)!.length),
    feeds.map((f) => ({ a: home(f.from), b: home(f.to), x: slot.get(f.from)! })),
    new Map(
      lines.map((l) => {
        const s = on.get(l)!.map((t) => slot.get(t)!);
        return [l, [Math.min(...s), Math.max(...s)] as Pt];
      }),
    ),
  );
  const n = lane.length;
  const left = 26;
  const right = 132;
  const top = 34 + (size.head ?? 0);
  const bottom = 30;
  const steps = Math.max(...slot.values());
  const dx = Math.max(12, (size.w - left - right) / steps);
  const dy = Math.max(30, Math.min(64, (size.h - top - bottom) / Math.max(1, n - 1)));
  const y0 = Math.max(top, (size.h + top - bottom - dy * (n - 1)) / 2);
  const X = (t: string) => left + slot.get(t)! * dx;
  const Y = (t: string) => y0 + lane.indexOf(home(t)) * dy;
  const r = Math.min(4.6, Math.max(3.1, dx * 0.2));
  const tracks: Track[] = [];
  const tags: Tag[] = [];
  for (const [l, ts] of on) {
    ts.forEach((t, i) => {
      if (i)
        tracks.push({
          key: `${ts[i - 1]}>${t}`,
          from: ts[i - 1],
          to: t,
          path: l,
          kind: "line",
          pts: trace(
            [
              [X(ts[i - 1]), Y(t)],
              [X(t), Y(t)],
            ],
            0,
          ),
        });
    });
    if (ts.length) tags.push({ path: l, x: X(ts.at(-1)!), y: Y(ts[0]) });
  }
  // The line's own beginning is drawn as strongly as the line; whatever else feeds it stays quiet.
  const lead = new Map<string, string>();
  for (const [l, ts] of on) {
    const first = feeds.filter((f) => f.to === ts[0]).sort((p, q) => slot.get(q.from)! - slot.get(p.from)!)[0];
    if (first) lead.set(l, first.from + ">" + first.to);
  }
  for (const { from, to } of feeds) {
    const [x1, y1, x2, y2] = [X(from), Y(from), X(to), Y(to)];
    const turn = Math.min(x2 - 2, x1 + Math.abs(y2 - y1) * 0.55);
    const key = `${from}>${to}`;
    tracks.push({
      key,
      from,
      to,
      path: home(to),
      kind: lead.get(home(to)) === key ? "line" : "feed",
      pts: trace(
        [
          [x1, y1],
          [turn, y2],
          [x2, y2],
        ],
        12,
      ),
    });
  }
  const spots = new Map(
    Object.values(a.topics).map((t) => {
      const { lines, w } = wrap(t.title, 1e4, measure);
      return [
        t.id,
        {
          id: t.id,
          x: X(t.id),
          y: Y(t.id),
          r: t.paths.length > 1 ? r * 1.28 : r,
          path: home(t.id),
          hub: t.paths.length > 1,
          name: { lines, w, dx: 0, dy: -r - 7, center: true },
        } satisfies Spot,
      ];
    }),
  );
  return {
    kind: "system",
    key: "system",
    w: left + steps * dx + right,
    h: y0 + dy * (n - 1) + Math.max(bottom, y0 - top + bottom),
    spots,
    tracks,
    tags,
    stages: [],
    head: 0,
  };
}

/** The order of the lanes that keeps connections short and out of each other's way: move one lane at a time while it helps. */
function lanes(ids: string[], feeds: { a: string; b: string; x: number }[], span: Map<string, Pt>): string[] {
  const cost = (o: string[]) => {
    const at = new Map(o.map((l, i) => [l, i]));
    let c = 0;
    for (const f of feeds) {
      const p = at.get(f.a)!;
      const q = at.get(f.b)!;
      c += Math.abs(p - q);
      for (let i = Math.min(p, q) + 1; i < Math.max(p, q); i++) {
        const [s, e] = span.get(o[i])!;
        if (f.x >= s - 1 && f.x <= e) c += 1.4;
      }
    }
    return c;
  };
  let best = ids;
  let low = cost(ids);
  for (let better = true; better;) {
    better = false;
    for (let i = 0; i < ids.length; i++)
      for (let j = 0; j < ids.length; j++) {
        if (i === j) continue;
        const o = [...best];
        const [l] = o.splice(i, 1);
        o.splice(j, 0, l);
        const c = cost(o);
        if (c < low - 1e-9) {
          best = o;
          low = c;
          better = true;
        }
      }
  }
  return best;
}

/* ── Stages: topics in layers, each to the right of what it needs ────────────────────────────────────── */

type Edge = { from: string; to: string; soft: boolean };
/** The stations of a line's drawing: its own, and the ones from other lines it leans on directly. */
export function around(a: Atlas, line: string) {
  const own = (a.paths.find((p) => p.id === line)?.topics ?? []).filter((t) => a.topics[t]);
  const mine = new Set(own);
  const rank = ranks(a);
  return {
    own,
    guests: [...new Set(own.flatMap((t) => a.topics[t].needs))]
      .filter((t) => a.topics[t] && !mine.has(t))
      .sort((x, y) => rank.get(x)! - rank.get(y)!),
  };
}

/** Connections among some topics. One is left out when a longer chain already says the same; a helpful one also when it would run backwards. */
export function links(a: Atlas, ids: string[], own: Set<string>): Edge[] {
  const here = new Set(ids);
  const next = new Map(ids.map((i) => [i, new Set<string>()]));
  const reach = (from: string, to: string, skip = false) => {
    const seen = new Set<string>();
    const stack = [...next.get(from)!].filter((n) => !skip || n !== to);
    while (stack.length) {
      const v = stack.pop()!;
      if (v === to) return true;
      if (!seen.has(v)) {
        seen.add(v);
        stack.push(...next.get(v)!);
      }
    }
    return false;
  };
  const hard = ids
    .filter((t) => own.has(t))
    .flatMap((to) => a.topics[to].needs.filter((n) => here.has(n)).map((from) => ({ from, to, soft: false })));
  for (const e of hard) next.get(e.from)!.add(e.to);
  const kept = hard.filter((e) => !reach(e.from, e.to, true));
  for (const to of ids.filter((t) => own.has(t)))
    for (const from of a.topics[to].helps)
      if (here.has(from) && from !== to && !reach(to, from) && !reach(from, to)) {
        next.get(from)!.add(to);
        kept.push({ from, to, soft: true });
      }
  return kept.filter((e) => !e.soft || !reach(e.from, e.to, true));
}

/** Layers by the longest chain; whatever waits is drawn just before the first thing that needs it. */
export function layers(ids: string[], edges: Edge[]) {
  const pre = new Map(ids.map((i) => [i, [] as string[]]));
  const suc = new Map(ids.map((i) => [i, [] as string[]]));
  const at = new Map<string, number>();
  for (const e of edges) {
    pre.get(e.to)!.push(e.from);
    suc.get(e.from)!.push(e.to);
  }
  const walk = (i: string): number => {
    if (at.has(i)) return at.get(i)!;
    at.set(i, 0);
    const v = Math.max(-1, ...pre.get(i)!.map(walk)) + 1;
    at.set(i, v);
    return v;
  };
  ids.forEach(walk);
  for (const i of [...ids].sort((x, y) => at.get(y)! - at.get(x)!))
    if (suc.get(i)!.length) at.set(i, Math.max(at.get(i)!, Math.min(...suc.get(i)!.map((s) => at.get(s)!)) - 1));
  return at;
}

export function line(a: Atlas, id: string, size: Size, measure: Measure): Scene {
  const { own, guests } = around(a, id);
  const ids = [...guests, ...own];
  const mine = new Set(own);
  const edges = links(a, ids, mine);
  const at = layers(ids, edges);
  const count = Math.max(0, ...at.values()) + 1;
  const left = 34;
  const right = 26;
  const top = size.head ?? 100;
  const bottom = 58;
  const gutter = 62;
  const col = Math.min(360, Math.max(188, (size.w - left - right + gutter * 0.5) / count));
  const r = 6.5;
  const names = new Map(ids.map((t) => [t, wrap(a.topics[t].title, col - gutter - 4, measure, 3)]));
  // What runs past a stage gets a place of its own there, so nothing runs through a name. All that leaves one station shares it, like a trunk, and branches off where it is needed.
  type Cell = { id: string; up: number; down: number };
  const rows: Cell[][] = Array.from({ length: count }, () => []);
  const cell = new Map<string, Cell>();
  const to = new Map<string, string[]>();
  const from = new Map<string, string[]>();
  const chains: { e: Edge; via: string[] }[] = [];
  const put = (l: number, c: Cell) => {
    rows[l].push(c);
    cell.set(c.id, c);
    to.set(c.id, []);
    from.set(c.id, []);
  };
  const join = (x: string, y: string) => {
    to.get(x)!.push(y);
    from.get(y)!.push(x);
  };
  for (const t of ids) put(at.get(t)!, { id: t, up: names.get(t)!.lines.length * LINE + r + 6, down: r + 4 });
  for (const e of edges) {
    const via = [e.from];
    for (let l = at.get(e.from)! + 1; l < at.get(e.to)!; l++) {
      const v = `~${e.from}.${l}`;
      if (!cell.has(v)) {
        put(l, { id: v, up: 7, down: 7 });
        join(via.at(-1)!, v);
      }
      via.push(v);
    }
    join(via.at(-1)!, e.to);
    via.push(e.to);
    chains.push({ e, via });
  }
  untangle(rows, to, from);
  let y = new Map<string, number>();
  let h = 0;
  let low = 0;
  const room = size.h - top - bottom;
  for (const gap of [26, 20, 15, 11, 8, 5, 3]) {
    y = settle(rows, to, from, gap);
    low = Math.min(...rows.flat().map((c) => y.get(c.id)! - c.up));
    h = Math.max(...rows.flat().map((c) => y.get(c.id)! + c.down)) - low;
    if (h <= room) break;
  }
  const lift = top + Math.max(0, (room - h) / 2) - low;
  const w = left + col * count - gutter * 0.5 + right;
  const x0 = left + Math.max(0, (size.w - w) / 2);
  const X = (l: number) => x0 + l * col;
  const Y = (v: string) => y.get(v)! + lift;
  // Everything is straight beside the names and bends only in the gaps between stages.
  const tracks = chains.map(({ e, via }) => {
    const pts: Pt[] = [[X(at.get(e.from)!), Y(e.from)]];
    const first = at.get(e.from)!;
    for (let i = 1; i < via.length; i++) {
      const x1 = X(first + i) - gutter + 8;
      const x2 = X(first + i) - 10;
      const y1 = Y(via[i - 1]);
      const y2 = Y(via[i]);
      pts.push(...ease([x1, y1], [x2, y2]));
    }
    pts.push([X(at.get(e.to)!), Y(e.to)]);
    return {
      key: `${e.from}>${e.to}`,
      from: e.from,
      to: e.to,
      path: e.soft ? id : mine.has(e.from) ? id : a.topics[e.from].paths[0],
      kind: e.soft ? "help" : "need",
      pts: even(pts),
    } satisfies Track;
  });
  const spots = new Map(
    ids.map((t) => {
      const { lines, w } = names.get(t)!;
      const guest = !mine.has(t);
      return [
        t,
        {
          id: t,
          x: X(at.get(t)!),
          y: Y(t),
          r: guest ? 4.5 : r,
          path: guest ? a.topics[t].paths[0] : id,
          guest,
          name: { lines, w, dx: -(guest ? 4.5 : r), dy: -r - 6, center: false },
        } satisfies Spot,
      ];
    }),
  );
  return {
    kind: "line",
    key: "line:" + id,
    w: Math.max(w, size.w),
    h: Math.max(h + top + bottom, size.h),
    spots,
    tracks,
    tags: [],
    stages: rows.map((_, l) => ({ x: X(l) - r, text: `Stage ${l + 1}` })),
    head: top,
  };
}
const ease = (p: Pt, q: Pt): Pt[] => {
  const m = (p[0] + q[0]) / 2;
  return Array.from({ length: 13 }, (_, i) => {
    const t = i / 12;
    const u = 1 - t;
    return [
      u * u * u * p[0] + 3 * u * u * t * m + 3 * u * t * t * m + t * t * t * q[0],
      u * u * u * p[1] + 3 * u * u * t * p[1] + 3 * u * t * t * q[1] + t * t * t * q[1],
    ] as Pt;
  });
};

type Rows = { id: string; up: number; down: number }[][];
type Adj = Map<string, string[]>;
/** Orders each stage by the middle of its neighbours, back and forth, and keeps the order with the fewest crossings. */
function untangle(rows: Rows, to: Adj, from: Adj) {
  const pos = new Map<string, number>();
  const index = () => rows.forEach((r) => r.forEach((c, i) => pos.set(c.id, i)));
  index();
  const mid = (id: string, n: string[]) =>
    n.length ? n.reduce((s, v) => s + pos.get(v)!, 0) / n.length : pos.get(id)!;
  const crossings = () => {
    let c = 0;
    for (let l = 0; l < rows.length - 1; l++) {
      const e = rows[l].flatMap((v) => to.get(v.id)!.map((w) => [pos.get(v.id)!, pos.get(w)!]));
      for (let i = 0; i < e.length; i++)
        for (let j = i + 1; j < e.length; j++) if ((e[i][0] - e[j][0]) * (e[i][1] - e[j][1]) < 0) c++;
    }
    return c;
  };
  let best = rows.map((r) => [...r]);
  let low = crossings();
  const sweep = (l: number, adj: Adj) => {
    const m = new Map(rows[l].map((c) => [c.id, mid(c.id, adj.get(c.id)!)]));
    rows[l].sort((p, q) => m.get(p.id)! - m.get(q.id)!);
    rows[l].forEach((c, i) => pos.set(c.id, i));
  };
  const keep = () => {
    const c = crossings();
    if (c < low) {
      low = c;
      best = rows.map((r) => [...r]);
    }
  };
  for (let i = 0; i < 24 && low; i++) {
    if (i % 2) for (let l = rows.length - 2; l >= 0; l--) sweep(l, to);
    else for (let l = 1; l < rows.length; l++) sweep(l, from);
    keep();
  }
  // Then swap neighbours while that helps.
  rows.forEach((_, l) => (rows[l] = best[l]));
  index();
  for (let better = low > 0, n = 0; better && n < 12; n++) {
    better = false;
    for (const r of rows)
      for (let i = 0; i < r.length - 1; i++) {
        [r[i], r[i + 1]] = [r[i + 1], r[i]];
        pos.set(r[i].id, i).set(r[i + 1].id, i + 1);
        const c = crossings();
        if (c < low) {
          low = c;
          better = true;
        } else {
          [r[i], r[i + 1]] = [r[i + 1], r[i]];
          pos.set(r[i].id, i).set(r[i + 1].id, i + 1);
        }
      }
  }
}
/** Heights: each as near its neighbours as the order and the room its name needs allow (isotonic regression, stage by stage). */
function settle(rows: Rows, to: Adj, from: Adj, gap: number) {
  const y = new Map<string, number>();
  for (const r of rows) {
    let s = 0;
    r.forEach((c, i) => {
      if (i) s += r[i - 1].down + c.up + gap;
      y.set(c.id, s);
    });
    const m = s / 2;
    r.forEach((c) => y.set(c.id, y.get(c.id)! - m));
  }
  const place = (r: Rows[number], near: (id: string) => string[]) => {
    const off = [0];
    for (let i = 1; i < r.length; i++) off[i] = off[i - 1] + r[i - 1].down + r[i].up + gap;
    const blocks: { s: number; n: number }[] = [];
    r.forEach((c, i) => {
      const n = near(c.id);
      blocks.push({ s: (n.length ? n.reduce((t, v) => t + y.get(v)!, 0) / n.length : y.get(c.id)!) - off[i], n: 1 });
      while (blocks.length > 1) {
        const b = blocks.at(-1)!;
        const p = blocks.at(-2)!;
        if (p.s / p.n <= b.s / b.n) break;
        p.s += b.s;
        p.n += b.n;
        blocks.pop();
      }
    });
    let k = 0;
    for (const b of blocks) for (let j = 0; j < b.n; j++, k++) y.set(r[k].id, b.s / b.n + off[k]);
  };
  for (let pass = 0; pass < 14; pass++) {
    for (let l = 1; l < rows.length; l++) place(rows[l], (v) => from.get(v)!);
    for (let l = rows.length - 2; l >= 0; l--) place(rows[l], (v) => to.get(v)!);
  }
  for (const r of rows) place(r, (v) => [...from.get(v)!, ...to.get(v)!]);
  return y;
}

/* ── The way: one line from here to the goal, turning at the edge of the window ──────────────────────── */

export function route(a: Atlas, ids: string[], key: string, size: Size, measure: Measure): Scene {
  const left = 96;
  const right = 96;
  const top = 50 + (size.head ?? 100);
  const bottom = 70;
  const across = Math.max(2, Math.min(ids.length, Math.floor((size.w - left - right) / 176) + 1));
  const rows = Math.ceil(ids.length / across);
  const dx = Math.min(240, (size.w - left - right) / Math.max(1, across - 1));
  const names = ids.map((t) => wrap(a.topics[t].title, dx - 26, measure, 3));
  const tall = Math.max(1, ...names.map((n) => n.lines.length)) * LINE;
  const dy = Math.max(tall + 84, Math.min(168, rows > 1 ? (size.h - top - bottom - tall) / (rows - 1) : 0));
  const h = (rows - 1) * dy + tall;
  const x0 = (size.w - dx * (across - 1)) / 2;
  const y0 = Math.max(top, (size.h - h) / 2);
  const r = 8;
  const at = (i: number): Pt => {
    const row = Math.floor(i / across);
    const c = i % across;
    return [x0 + (row % 2 ? across - 1 - c : c) * dx, y0 + row * dy];
  };
  const spots = new Map(
    ids.map((t, i) => {
      const [x, y] = at(i);
      const end = i === ids.length - 1;
      return [
        t,
        {
          id: t,
          x,
          y,
          r: end ? r * 1.35 : r,
          path: a.topics[t].paths[0],
          no: i + 1,
          end,
          name: { ...names[i], dx: 0, dy: r + 9, center: true },
        } satisfies Spot,
      ];
    }),
  );
  const tracks = ids.slice(1).map((t, i) => {
    const [p, q] = [at(i), at(i + 1)];
    const out = p[0] + (Math.floor(i / across) % 2 ? -1 : 1) * Math.min(62, left - 24);
    return {
      key: `${ids[i]}>${t}`,
      from: ids[i],
      to: t,
      path: a.topics[t].paths[0],
      kind: "way",
      pts: trace(p[1] === q[1] ? [p, q] : [p, [out, p[1]], [out, q[1]], q], 26),
    } satisfies Track;
  });
  const tags = ids.flatMap((t, i): Tag[] =>
    i && a.topics[ids[i - 1]].paths[0] === a.topics[t].paths[0]
      ? []
      : [{ path: a.topics[t].paths[0], x: at(i)[0], y: at(i)[1], above: true }],
  );
  return {
    kind: "way",
    key,
    w: size.w,
    h: Math.max(size.h, y0 + h + bottom),
    spots,
    tracks,
    tags,
    stages: [],
    head: 0,
  };
}
