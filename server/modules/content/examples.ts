// Which picture belongs to an input of a problem with cases, and where the answer is in it. What a parameter looks like follows from
// its type and its name. Where the answer points into the input (a position, a stretch, a path), a rule of the problem finds it there.
// A rule never trusts an answer: one that is not to be found marks nothing.
import { draw, twigs, type Mark, type Twig, type View } from "./drawn.ts";

export type CaseProblem = {
  function: { name: string; params: { name: string; type: string }[]; returns: string };
  limits?: { timeMs?: number };
  hints?: string[];
  cases: { id: string; visible?: boolean; perf?: boolean; input?: Input; expected?: unknown; [k: string]: unknown }[];
  stress?: { inputs: Record<string, unknown> };
  [k: string]: unknown;
};
type Input = Record<string, any>;
/** An answer to be shown in the picture. `as`: whether it is the right one or the reader's, where both are there. */
export type Said = { value: unknown; label: string; as?: "ok" | "bad" };
type Rule = ((i: Input, a: any) => View | View[] | null) & {
  /** The answer is itself a place in the input. */ points?: true;
};

const range = (from: number, to: number) => Array.from({ length: Math.max(0, to - from + 1) }, (_, k) => from + k);
const sum = (l: number[]) => l.reduce((s, x) => s + x, 0);
const whole = (from: number, to: number): Mark[] =>
  to >= from && from >= 0 ? [{ on: range(from, to), whole: true }] : [];
const only = (on: (number | string)[], as?: Mark["as"]): Mark[] => (on.length ? [{ on, as }] : []);
const isInt = (x: unknown): x is number => Number.isInteger(x);

/* ── lists and strings ── */
const cells = (v: ArrayLike<any>, marks: Mark[] = [], label?: string): View => ({
  kind: "cells",
  values: Array.from(v),
  marks,
  label,
});
/** The first stretch for which this holds. */
function first(n: number, holds: (from: number, to: number) => boolean): Mark[] {
  for (let i = 0; i < n; i++) for (let j = i; j < n; j++) if (holds(i, j)) return whole(i, j);
  return [];
}
/** The answer is the length of a stretch that is right in itself. */
const long =
  (of: string, holds: (part: any[], i: Input) => boolean): Rule =>
  (i, a) => {
    const v = Array.from(i[of] as ArrayLike<any>);
    return cells(
      v,
      first(v.length, (x, y) => y - x + 1 === a && holds(v.slice(x, y + 1), i)),
    );
  };
/** The answer is a number that a stretch comes to. */
const comes =
  (of: string, to: (part: number[]) => number, long?: (i: Input) => number): Rule =>
  (i, a) =>
    cells(
      i[of],
      first(i[of].length, (x, y) => to(i[of].slice(x, y + 1)) === a && (!long || y - x + 1 === long(i))),
    );
/** The answer is a position in it, or several. */
const place = (of: string): Rule =>
  Object.assign(
    (i: Input, a: any) =>
      cells(i[of], only((Array.isArray(a) ? a : [a]).filter((x) => isInt(x) && x >= 0 && x < i[of].length))),
    { points: true as const },
  );
/** The answer is a value in it, or several: each marks the first place where it stands, or all. */
const value =
  (of: string, all = false): Rule =>
  (i, a) => {
    const v = Array.from(i[of] as ArrayLike<any>);
    const want = Array.isArray(a) ? a : [a];
    return cells(
      v,
      only(
        all
          ? range(0, v.length - 1).filter((k) => want.includes(v[k]))
          : want.map((x) => v.indexOf(x)).filter((k) => k >= 0),
      ),
    );
  };
/** The answer is a piece of it. */
const piece =
  (of: string): Rule =>
  (i, a) =>
    typeof a === "string" && a && i[of].includes(a)
      ? cells(i[of], whole(i[of].indexOf(a), i[of].indexOf(a) + a.length - 1))
      : cells(i[of]);
/** The answer has a value for every one of them. */
const under =
  (of: string): Rule =>
  (i, a) => ({
    kind: "cells",
    values: Array.from(i[of] as ArrayLike<any>),
    under: (Array.isArray(a) || typeof a === "string") && a.length === i[of].length ? Array.from(a) : undefined,
  });
/** Some of them, at these places, that hold together: tried from the fewest places on. */
function choose(n: number, holds: (at: number[]) => boolean, apart = 1): number[] {
  if (n > 16) return [];
  const go = (from: number, at: number[]): number[] | null => {
    if (holds(at)) return at;
    for (let k = from; k < n; k++) {
      const r = go(k + apart, [...at, k]);
      if (r) return r;
    }
    return null;
  };
  return go(0, []) ?? [];
}
const adds =
  (of: string, to: (i: Input, a: any) => number | null, apart = 1): Rule =>
  (i, a) => {
    const want = to(i, a);
    return cells(
      i[of],
      want === null
        ? []
        : only(choose(i[of].length, (at) => at.length > 0 && sum(at.map((k) => i[of][k])) === want, apart)),
    );
  };
/** The longest row of places in which each fits after the one before. */
function climb(v: number[], fits: (before: number[], k: number) => boolean): number[] {
  let best: number[] = [];
  const at: number[][] = [];
  v.forEach((_, k) => {
    at[k] = [k];
    for (let j = 0; j < k; j++) if (fits(at[j], k) && at[j].length >= at[k].length) at[k] = [...at[j], k];
    if (at[k].length > best.length) best = at[k];
  });
  return best;
}
/** Cut into stretches, each as long as the limit lets it be. */
const cut =
  (of: string): Rule =>
  (i, a) => {
    if (!isInt(a) || Math.max(...i[of]) > a) return cells(i[of]);
    const marks: Mark[] = [];
    let [from, all] = [0, 0];
    i[of].forEach((x: number, k: number) => {
      if (all + x > a) {
        marks.push(...whole(from, k - 1));
        [from, all] = [k, 0];
      }
      all += x;
    });
    return cells(i[of], [...marks, ...whole(from, i[of].length - 1)]);
  };
const same = (a: any[]) => new Set(a).size <= 1;
const kinds = (a: any[]) => new Set(a).size;
const count = (a: any[], x: any) => a.filter((y) => y === x).length;
const most = (a: any[]) => Math.max(...[...new Set(a)].map((x) => count(a, x)));
const sorted = (a: ArrayLike<any>) => Array.from(a).sort().join("\n");
const balanced = (p: string[]) => {
  let deep = 0;
  return p.every((c) => (deep += c === "(" ? 1 : -1) >= 0) && deep === 0;
};
/** Two that are alike, no further apart than this. */
const twins =
  (near: (i: Input) => number = () => Infinity): Rule =>
  (i, a) => {
    const v = i.nums as number[];
    for (let k = 0; k < v.length; k++)
      for (let j = k - 1; j >= 0 && k - j <= near(i); j--)
        if (a === true && v[k] === v[j]) return cells(v, only([j, k]));
    return cells(v);
  };
/** All places where a piece stands in a text. */
const places = (text: string, part: string) =>
  range(0, text.length - part.length).filter((k) => part && text.startsWith(part, k));

/* ── bars ── */
const bars = (values: number[], marks: Mark[] = [], more: Partial<View & { kind: "bars" }> = {}): View => ({
  kind: "bars",
  values,
  marks,
  ...more,
});

/* ── grids ── */
const grid = (rows: any[][], marks: Mark[] = []): View => ({ kind: "grid", rows, marks });
const at = (g: any[][], r: number, c: number) => r * Math.max(...g.map((x) => x.length)) + c;
/** The first square or rectangle of ones with so many cells. */
const block =
  (of: string, square = false): Rule =>
  (i, a) => {
    const g = i[of] as number[][];
    for (let r = 0; r < g.length; r++)
      for (let c = 0; c < g[0].length; c++)
        for (let r2 = r; r2 < g.length; r2++)
          for (let c2 = c; c2 < g[0].length; c2++)
            if (
              (r2 - r + 1) * (c2 - c + 1) === a &&
              (!square || r2 - r === c2 - c) &&
              range(r, r2).every((x) => range(c, c2).every((y) => g[x][y] === 1))
            )
              return grid(g, [{ on: range(r, r2).flatMap((x) => range(c, c2).map((y) => at(g, x, y))), whole: true }]);
    return grid(g);
  };
/** The way through a grid that costs what the answer says, if the cheapest does. `steps` lead from a cell to the next ones. */
const way =
  (
    of: string,
    steps: [number, number][],
    o: {
      cost?: (c: number) => number;
      open?: (c: number) => boolean;
      top?: boolean;
      end?: (g: number[][], r: number, c: number) => boolean;
    } = {},
  ): Rule =>
  (i, a) => {
    const g = i[of] as number[][];
    const { cost = (c) => c, open = () => true, end = (g, r, c) => r === g.length - 1 && c === g[r].length - 1 } = o;
    const triangle = of === "triangle";
    const show = (marks: Mark[]): View => ({ kind: "grid", rows: g, marks, triangle });
    if (!g.length || !g[0].length || !open(g[0][0])) return show([]);
    const best = new Map<string, { all: number; way: [number, number][] }>();
    for (const c of o.top ? range(0, g[0].length - 1) : [0]) best.set(`0 ${c}`, { all: cost(g[0][c]), way: [[0, c]] });
    for (let more = true; more;) {
      more = false;
      for (const { all, way } of [...best.values()]) {
        const [r, c] = way.at(-1)!;
        for (const [dr, dc] of steps) {
          const [x, y] = [r + dr, c + dc];
          if (g[x]?.[y] === undefined || !open(g[x][y])) continue;
          const next = all + cost(g[x][y]);
          if (next < (best.get(`${x} ${y}`)?.all ?? Infinity)) {
            best.set(`${x} ${y}`, { all: next, way: [...way, [x, y]] });
            more = true;
          }
        }
      }
    }
    const done = [...best.values()].filter((w) => end(g, ...w.way.at(-1)!)).sort((x, y) => x.all - y.all)[0];
    return show(done?.all === a ? [{ on: done.way.map(([r, c]) => at(g, r, c)), trail: true }] : []);
  };
const DOWN: [number, number][] = [
  [1, 0],
  [0, 1],
];
const ALL: [number, number][] = range(-1, 1)
  .flatMap((r) => range(-1, 1).map((c): [number, number] => [r, c]))
  .filter(([r, c]) => r || c);
/** Everything that hangs together with a cell. */
function patch(g: number[][], r: number, c: number): number[] {
  const [kind, seen] = [g[r][c], new Set<number>()];
  const todo = [[r, c]];
  for (const [x, y] of todo)
    if (g[x]?.[y] === kind && !seen.has(at(g, x, y))) {
      seen.add(at(g, x, y));
      for (const [a, b] of [
        [1, 0],
        [-1, 0],
        [0, 1],
        [0, -1],
      ])
        todo.push([x + a, y + b]);
    }
  return [...seen];
}
/** Where a word runs through letters. */
function trace(board: string[], word: string): number[] {
  const g = board.map((r) => [...r]);
  const go = (r: number, c: number, k: number, seen: number[]): number[] | null => {
    if (g[r]?.[c] !== word[k] || seen.includes(at(g, r, c))) return null;
    const now = [...seen, at(g, r, c)];
    if (k === word.length - 1) return now;
    for (const [a, b] of [
      [0, 1],
      [1, 0],
      [0, -1],
      [-1, 0],
    ]) {
      const w = go(r + a, c + b, k + 1, now);
      if (w) return w;
    }
    return null;
  };
  if (word)
    for (let r = 0; r < g.length; r++)
      for (let c = 0; c < g[r].length; c++) {
        const w = go(r, c, 0, []);
        if (w) return w;
      }
  return [];
}

/* ── trees ── */
const tree = (values: any[], marks: Mark[] = []): View => ({ kind: "tree", values, marks });
const holding = (root: any[], of: unknown) => {
  const want = Array.isArray(of) ? of : [of];
  return twigs(root)
    .filter((t) => want.includes(t.value))
    .map((t) => t.id);
};
/** The answer is a value in the tree, or several, and these are the ones that are asked about. */
const node =
  (...asked: string[]): Rule =>
  (i, a) =>
    tree(i.root, [
      ...only(
        holding(
          i.root,
          asked.map((k) => i[k]),
        ),
        "q",
      ),
      ...only(holding(i.root, a)),
    ]);
const deep = (t?: Twig): Twig[] => {
  const [a, b] = [t?.left && deep(t.left), t?.right && deep(t.right)];
  return t ? [t, ...((a?.length ?? 0) >= (b?.length ?? 0) ? (a ?? []) : b!)] : [];
};
const below = (t?: Twig): Twig[] => (t ? [t, ...below(t.left), ...below(t.right)] : []);
const trail = (l: Twig[]): Mark[] => (l.length ? [{ on: l.map((t) => t.id), trail: true }] : []);
/** The way from the root down to a leaf for which this holds. */
function down(t: Twig | undefined, holds: (way: Twig[]) => boolean, way: Twig[] = []): Twig[] {
  if (!t) return [];
  const now = [...way, t];
  if (!t.left && !t.right) return holds(now) ? now : [];
  const l = down(t.left, holds, now);
  return l.length ? l : down(t.right, holds, now);
}
/** The heaviest way from a node downwards. */
const heavy = (t?: Twig): { all: number; way: Twig[] } => {
  if (!t) return { all: 0, way: [] };
  const best = [heavy(t.left), heavy(t.right)].sort((a, b) => b.all - a.all)[0];
  return best.all > 0
    ? { all: (t.value as number) + best.all, way: [t, ...best.way] }
    : { all: t.value as number, way: [t] };
};

/* ── graphs ── */
type Graph = { n: number; edges: number[][]; from?: number; directed?: boolean; marks?: Mark[]; says?: any[] };
const graph = ({ n, edges, from = 0, directed, marks, says }: Graph): View => ({
  kind: "graph",
  n,
  from,
  edges,
  directed,
  marks,
  says,
});
const plain =
  (edges = "edges", directed = false): Rule =>
  (i) =>
    graph({ n: i.n, edges: i[edges], directed });
/** The answer names nodes. */
const nodes =
  (edges = "edges", directed = false): Rule =>
  (i, a) =>
    graph({ n: i.n, edges: i[edges], directed, marks: only(Array.isArray(a) ? a.filter(isInt) : []) });
/** The answer has a number for every node, counted from one that is asked about. */
const distances =
  (edges = "edges"): Rule =>
  (i, a) =>
    graph({
      n: i.n,
      edges: i[edges],
      directed: true,
      marks: only([i.source], "q"),
      says: Array.isArray(a) && a.length === i.n ? a.map((x: unknown) => (x === -1 ? "–" : x)) : undefined,
    });
const joining = (n: number) => {
  const root = range(0, n);
  const find = (k: number): number => (root[k] === k ? k : (root[k] = find(root[k])));
  return (a: number, b: number) => {
    const [x, y] = [find(a), find(b)];
    root[x] = y;
    return x !== y;
  };
};
/** The edges of a cheapest tree that holds everything together. */
function tied(n: number, edges: number[][]): number[] {
  const join = joining(n);
  return edges
    .map((_, k) => k)
    .sort((x, y) => edges[x][2] - edges[y][2])
    .filter((k) => join(edges[k][0], edges[k][1]));
}
/** The cheapest way over at most so many edges. */
function route(
  edges: number[][],
  from: number,
  to: number,
  most: number,
  both = false,
): { all: number; way: number[]; on: number[] } | null {
  let best: { all: number; way: number[]; on: number[] } | null = null;
  let now = [{ all: 0, way: [] as number[], on: [from] }];
  for (let k = 0; k <= most && now.length && now.length < 5000; k++) {
    for (const w of now) if (w.on.at(-1) === to && (!best || w.all < best.all)) best = w;
    now = now.flatMap((w) =>
      edges.flatMap(([a, b, c = 1], e) => {
        const next = w.on.at(-1) === a ? b : both && w.on.at(-1) === b ? a : -1;
        return next < 0 || w.on.includes(next) ? [] : [{ all: w.all + c, way: [...w.way, e], on: [...w.on, next] }];
      }),
    );
  }
  return best;
}
const course: Rule = (i) =>
  graph({ n: i.num_courses, edges: i.prerequisites.map(([a, b]: number[]) => [b, a]), directed: true });

/* ── stretches of a line, and points ── */
const spans = (spans: number[][], then?: number[][]): View | null =>
  spans.length ? { kind: "spans", spans, then: then && [{ spans: then }] } : null;
const pairs = (a: number[], b: number[]) => a.map((x, k) => [x, b[k]]);
/** Points between which nothing is drawn say less than their numbers when they are far out. */
const near = (p: number[][]) => p.length > 0 && p.every((q) => q.every((x) => Math.abs(x) <= 60));

const none: Rule = () => null;
const RULES: Record<string, Rule> = {
  // 1 basics, 2 sorting
  "has-duplicate": twins(),
  "max-subarray-sum": comes("nums", sum),
  "range-sums": (i) => cells(i.nums),
  "longest-unique-substring": long("s", (p) => kinds(p) === p.length),
  "k-smallest": value("nums"),
  "count-in-range": (i) => cells(i.sorted_nums),
  "count-subset-sums": none,
  "lcm-of-list": none,
  "kth-largest": value("nums"),
  "second-largest": value("nums"),
  "rotate-left": (i) => cells(i.nums, whole(0, i.nums.length ? (i.k % i.nums.length) - 1 : -1)),
  "partition-array": (i) => cells(i.nums, only(i.nums.length ? [i.nums.length - 1] : [], "q")),
  // 3 arrays
  "max-consecutive-ones": long("nums", (p) => p.every((x) => x === 1)),
  "single-number": value("nums"),
  "longest-subarray-sum-k": long("nums", (p, i) => sum(p) === i.k),
  "longest-subarray-sum-k-any": long("nums", (p, i) => sum(p) === i.k),
  "array-leaders": (i, a) => {
    const v = i.nums as number[];
    const lead = range(0, v.length - 1).filter((k) => v.slice(k + 1).every((x) => x < v[k]));
    return cells(v, String(lead.map((k) => v[k])) === String(a) ? only(lead) : []);
  },
  "pivot-index": place("nums"),
  "two-sum-first-pair": place("nums"),
  "majority-element": value("nums", true),
  "majority-element-thirds": value("nums", true),
  "best-time-to-trade": (i, a) => {
    const p = i.prices as number[];
    for (let y = 1; y < p.length; y++)
      for (let x = 0; x < y; x++) if (a > 0 && p[y] - p[x] === a) return bars(p, only([x, y]));
    return bars(p);
  },
  "best-time-to-trade-ii": (i) => bars(i.prices),
  "stock-with-cooldown": (i) => bars(i.prices),
  "stock-with-k-transactions": (i) => bars(i.prices),
  "longest-consecutive-run": (i, a) => {
    const v = i.nums as number[];
    const from = v.find((x) => isInt(a) && a > 0 && range(x, x + a - 1).every((y) => v.includes(y)));
    return cells(v, from === undefined ? [] : only(range(from, from + a - 1).map((x) => v.indexOf(x))));
  },
  "spiral-order": (i, a) => {
    const g = i.matrix as number[][];
    const flat = g.flat();
    const on = Array.isArray(a) ? a.map((x) => flat.indexOf(x)) : [];
    return grid(
      g,
      kinds(flat) === flat.length && on.every((k) => k >= 0) && on.length > 1 ? [{ on, trail: true }] : [],
    );
  },
  "max-subarray-range": (i, a) =>
    cells(i.nums, Array.isArray(a) && isInt(a[1]) && isInt(a[2]) && a[2] < i.nums.length ? whole(a[1], a[2]) : []),
  "merge-intervals": (i, a) =>
    spans(
      i.intervals,
      Array.isArray(a) &&
        a.length &&
        a.length <= LARGE.spans &&
        a.every((s) => Array.isArray(s) && s.length === 2 && s.every(isInt) && s[0] <= s[1])
        ? a
        : undefined,
    ),
  "repeating-and-missing": (i, a) =>
    cells(i.nums, Array.isArray(a) ? only(range(0, i.nums.length - 1).filter((k) => i.nums[k] === a[0])) : []),
  "max-product-subarray": comes("nums", (p) => p.reduce((x, y) => x * y, 1)),
  "count-frequencies": (i) => cells(i.nums),
  // 4 hashing
  "first-unique-character": place("s"),
  "isomorphic-strings": (i) => [cells(i.s, [], "s"), cells(i.t, [], "t")],
  "contains-nearby-duplicate": twins((i) => i.k),
  "longest-zero-sum-subarray": long("nums", (p) => sum(p) === 0),
  "four-sum-count": none,
  "valid-sudoku": (i, a) => {
    const b = i.board as number[][];
    const house = (r: number, c: number) => [`r${r}`, `c${c}`, `b${Math.floor(r / 3)}${Math.floor(c / 3)}`];
    for (let k = 0; k < 81 && a === false; k++)
      for (let j = 0; j < k; j++) {
        const [r, c, x, y] = [Math.floor(k / 9), k % 9, Math.floor(j / 9), j % 9];
        if (b[r][c] && b[r][c] === b[x][y] && house(r, c).some((h) => house(x, y).includes(h)))
          return { kind: "grid", rows: b, thirds: true, marks: only([j, k]) };
      }
    return { kind: "grid", rows: b, thirds: true };
  },
  "top-k-frequent": value("nums", true),
  // 5 binary search
  "binary-search-index": place("nums"),
  "lower-bound": place("nums"),
  "upper-bound": place("nums"),
  "first-and-last-position": (i, a) =>
    cells(i.nums, Array.isArray(a) && a.every(isInt) && a[1] < i.nums.length ? whole(a[0], a[1]) : []),
  "count-occurrences": (i) => cells(i.nums, whole(i.nums.indexOf(i.target), i.nums.lastIndexOf(i.target))),
  "floor-and-ceil": value("nums"),
  "search-in-rotated": place("nums"),
  "search-in-rotated-duplicates": (i, a) =>
    cells(i.nums, a === true ? only([i.nums.indexOf(i.target)].filter((k) => k >= 0)) : []),
  "rotated-minimum": value("nums"),
  "rotation-count": place("nums"),
  "single-non-duplicate": value("nums"),
  "mountain-peak": (i, a) => bars(i.nums, only(isInt(a) && a >= 0 && a < i.nums.length ? [a] : [])),
  "koko-eating-bananas": (i) => cells(i.piles),
  "min-days-bouquets": (i, a) =>
    cells(i.bloom, isInt(a) && a > 0 ? only(range(0, i.bloom.length - 1).filter((k) => i.bloom[k] <= a)) : []),
  "smallest-divisor": none,
  "ship-within-days": cut("weights"),
  "allocate-books": cut("pages"),
  "aggressive-cows": (i, a) => {
    const by = range(0, i.stalls.length - 1).sort((x, y) => i.stalls[x] - i.stalls[y]);
    const at: number[] = [];
    if (isInt(a) && a > 0)
      for (const k of by) if (at.length < i.cows && (!at.length || i.stalls[k] - i.stalls[at.at(-1)!] >= a)) at.push(k);
    return cells(i.stalls, at.length === i.cows ? only(at) : []);
  },
  "search-sorted-matrix": (i, a) =>
    grid(i.matrix, a === true ? only([i.matrix.flat().indexOf(i.target)].filter((k) => k >= 0)) : []),
  "search-rows-and-columns": (i, a) =>
    grid(i.matrix, a === true ? only([i.matrix.flat().indexOf(i.target)].filter((k) => k >= 0)) : []),
  "row-with-most-ones": (i, a) =>
    grid(
      i.matrix,
      isInt(a) && i.matrix[a]
        ? [{ on: range(0, i.matrix[a].length - 1).map((c) => at(i.matrix, a, c)), whole: true }]
        : [],
    ),
  // 6 strings
  "longest-palindromic-substring": piece("s"),
  "largest-odd-number": piece("num"),
  "max-nesting-depth": none,
  // 7 recursion
  "all-subset-sums": none,
  "all-subsets": none,
  "all-permutations": none,
  "subsets-with-duplicates": none,
  "unique-permutations": none,
  "combination-sum": none,
  "combination-sum-ii": none,
  "word-search": (i, a) => {
    const on = a === true ? trace(i.board, i.word) : [];
    return grid(
      i.board.map((r: string) => [...r]),
      on.length ? [{ on, trail: true }] : [],
    );
  },
  "rat-in-a-maze": (i, a) => {
    const [way] = Array.isArray(a) ? a : [];
    let [r, c] = [0, 0];
    const on = [0];
    for (const d of typeof way === "string" ? way : "") {
      r += d === "D" ? 1 : d === "U" ? -1 : 0;
      c += d === "R" ? 1 : d === "L" ? -1 : 0;
      if (i.maze[r]?.[c] === undefined) return grid(i.maze);
      on.push(at(i.maze, r, c));
    }
    return grid(i.maze, on.length > 1 ? [{ on, trail: true }] : []);
  },
  "graph-coloring": plain(),
  // 8 linked lists
  "middle-of-linked-list": (i, a) => ({
    kind: "chain",
    values: i.head,
    marks: only(Array.isArray(a) && a.length && a.length <= i.head.length ? [i.head.length - a.length] : []),
  }),
  "linked-list-cycle-start": (i, a) => ({
    kind: "chain",
    values: i.head.values,
    cycle: i.head.cycle,
    marks: only(isInt(a) && a >= 0 ? [a] : []),
  }),
  "linked-list-cycle-length": (i) => ({
    kind: "chain",
    values: i.head.values,
    cycle: i.head.cycle,
    marks: i.head.cycle >= 0 ? only(range(i.head.cycle, i.head.values.length - 1)) : [],
  }),
  "intersection-of-two-lists": (i, a) => {
    const { values, join } = Array.isArray(i.list_b) ? { values: i.list_b, join: null } : i.list_b;
    if (!join || join.index < 0)
      return [
        { kind: "chain", values: i.list_a, label: "list_a" },
        { kind: "chain", values, label: "list_b" },
      ];
    return {
      kind: "joined",
      values: i.list_a,
      other: values,
      at: join.index,
      names: ["list_a", "list_b"],
      marks: only(isInt(a) && a >= 0 ? [a] : []),
    };
  },
  "remove-nth-from-end": (i) => ({ kind: "chain", values: i.head, marks: only([i.head.length - i.n], "q") }),
  "reverse-linked-list-between": (i) => ({
    kind: "chain",
    values: i.head,
    marks: only(range(i.left - 1, i.left + i.size - 2), "q"),
  }),
  // 9 bits
  "single-number-ii": value("nums"),
  "two-single-numbers": value("nums"),
  "maximum-xor-of-two-numbers": (i, a) => {
    const v = i.nums as number[];
    for (let y = 1; y < v.length; y++)
      for (let x = 0; x < y; x++) if ((v[x] ^ v[y]) === a) return cells(v, only([x, y]));
    return cells(v);
  },
  // 10 stacks and queues
  "largest-rectangle-histogram": (i, a) => {
    const h = i.heights as number[];
    for (let x = 0; x < h.length; x++)
      for (let y = x; y < h.length; y++) {
        const low = Math.min(...h.slice(x, y + 1));
        if (low * (y - x + 1) === a && a > 0) return bars(h, [], { box: [x, y, low] });
      }
    return bars(h);
  },
  "maximal-rectangle": block("matrix"),
  "daily-temperatures": under("temps"),
  "stock-span": under("prices"),
  "first-non-repeating-in-stream": under("s"),
  "reveal-cards-in-increasing-order": none,
  "shortest-subarray-with-sum-at-least-k": long("nums", (p, i) => sum(p) >= i.k),
  "longest-subarray-within-limit": long("nums", (p, i) => Math.max(...p) - Math.min(...p) <= i.limit),
  // 11 windows and two pointers
  "is-subsequence": (i, a) => {
    let k = 0;
    const on = range(0, i.t.length - 1).filter((j) => i.t[j] === i.s[k] && ++k);
    return i.t ? cells(i.t, a === true && k === i.s.length ? only(on) : []) : null;
  },
  "container-with-most-water": (i, a) => {
    const h = i.heights as number[];
    for (let x = 0; x < h.length; x++)
      for (let y = x + 1; y < h.length; y++)
        if (a > 0 && Math.min(h[x], h[y]) * (y - x) === a)
          return bars(h, only([x, y]), { water: h.map((_, k) => (k > x && k < y ? Math.min(h[x], h[y]) : 0)) });
    return bars(h);
  },
  "trapping-rain-water": (i) => {
    const h = i.heights as number[];
    return bars(h, [], { water: h.map((_, k) => Math.min(Math.max(...h.slice(0, k + 1)), Math.max(...h.slice(k)))) });
  },
  "three-sum-closest": adds("nums", () => null),
  "longest-mountain": (i, a) => {
    const h = i.arr as number[];
    const up = (x: number, y: number) => {
      const top = h.indexOf(Math.max(...h.slice(x, y + 1)), x);
      return top > x && top < y && range(x, y - 1).every((k) => (k < top ? h[k] < h[k + 1] : h[k] > h[k + 1]));
    };
    const m = first(h.length, (x, y) => y - x + 1 === a && up(x, y));
    return bars(
      h,
      m.map(({ on }) => ({ on })),
    );
  },
  "find-the-duplicate-number": value("nums", true),
  "max-sum-subarray-of-size-k": comes("nums", sum, (i) => i.k),
  "longest-substring-with-k-distinct": long("s", (p, i) => kinds(p) <= i.k),
  "longest-repeating-character-replacement": long("s", (p, i) => p.length - most(p) <= i.k),
  "fruit-into-baskets": long("fruits", (p) => kinds(p) <= 2),
  "minimum-size-subarray-sum": long("nums", (p, i) => sum(p) >= i.target),
  "permutation-in-string": (i, a) =>
    i.s2
      ? cells(i.s2, a === true ? first(i.s2.length, (x, y) => sorted(i.s2.slice(x, y + 1)) === sorted(i.s1)) : [])
      : null,
  "find-all-anagrams": (i, a) =>
    i.s
      ? cells(
          i.s,
          Array.isArray(a) && i.p
            ? a.filter((k) => isInt(k) && k + i.p.length <= i.s.length).flatMap((k) => whole(k, k + i.p.length - 1))
            : [],
        )
      : null,
  "minimum-window-substring": piece("s"),
  "max-consecutive-ones-iii": long("nums", (p, i) => count(p, 0) <= i.k),
  "maximum-points-from-cards": (i, a) => {
    const [v, k] = [i.points as number[], i.k];
    const left = range(0, k).find((x) => sum(v.slice(0, x)) + sum(v.slice(v.length - k + x)) === a);
    return cells(
      v,
      left === undefined ? [] : only([...range(0, left - 1), ...range(v.length - k + left, v.length - 1)]),
    );
  },
  // 12 greedy
  "assign-cookies": (i) => [cells(i.greed, [], "greed"), cells(i.sizes, [], "sizes")],
  "activity-selection": (i) => spans(pairs(i.starts, i.ends)),
  "minimum-platforms": (i) => spans(pairs(i.arrivals, i.departures)),
  "jump-game": (i, a) => {
    const v = i.nums as number[];
    let far = 0;
    v.forEach((x, k) => k <= far && (far = Math.max(far, k + x)));
    return cells(v, a === false && far < v.length - 1 ? only([far]) : []);
  },
  "jump-game-ii": (i, a) => {
    const v = i.nums as number[];
    let ways: number[][] = [[0]];
    const seen = new Set([0]);
    while (ways.length && !ways.some((w) => w.at(-1) === v.length - 1))
      ways = ways.flatMap((w) =>
        range(w.at(-1)! + 1, Math.min(v.length - 1, w.at(-1)! + v[w.at(-1)!]))
          .filter((k) => !seen.has(k) && seen.add(k))
          .map((k) => [...w, k]),
      );
    const w = ways.find((w) => w.at(-1) === v.length - 1);
    return cells(v, w && w.length - 1 === a && a > 0 ? only(w) : []);
  },
  "non-overlapping-intervals": (i) => spans(i.intervals),
  "minimum-arrows-to-burst-balloons": (i) => spans(i.points),
  candy: (i) => bars(i.ratings),
  "partition-labels": (i, a) => {
    if (!i.s || !Array.isArray(a) || sum(a) !== i.s.length) return i.s ? cells(i.s) : null;
    let from = 0;
    return cells(
      i.s,
      a.flatMap((n: number) => whole(from, (from += n) - 1)),
    );
  },
  "largest-number": none,
  "wiggle-subsequence": (i, a) => {
    const v = i.nums as number[];
    const on = climb(v, (b, k) => {
      const [x, y] = [v[b.at(-1)!], b.length > 1 ? v[b.at(-2)!] : null];
      return v[k] !== x && (y === null || v[k] > x !== x > y);
    });
    return bars(v, on.length === a ? only(on) : []);
  },
  // 13 heaps
  "last-stone-weight": none,
  "k-closest-points": (i, a) =>
    near(i.points)
      ? {
          kind: "points",
          points: i.points,
          marks: Array.isArray(a)
            ? only(range(0, i.points.length - 1).filter((k) => a.some((p) => String(p) === String(i.points[k]))))
            : [],
        }
      : null,
  "connect-ropes": none,
  "kth-smallest-in-sorted-matrix": (i, a) => grid(i.matrix, only([i.matrix.flat().indexOf(a)].filter((k) => k >= 0))),
  "kth-largest-in-a-stream": none,
  "running-median": under("nums"),
  "meeting-rooms-ii": (i) => spans(i.meetings),
  "ipo-maximize-capital": none,
  "furthest-building-you-can-reach": (i, a) =>
    bars(i.heights, only(isInt(a) && a >= 0 && a < i.heights.length ? [a] : [])),
  "hand-of-straights": none,
  // 14 trees
  "binary-tree-right-side-view": (i, a) => {
    const rows = new Map<number, Twig>();
    const far = (t: Twig): number => (t.up ? far(t.up) + 1 : 0);
    for (const t of twigs(i.root)) rows.set(far(t), t);
    const last = [...rows.values()];
    return tree(i.root, String(last.map((t) => t.value)) === String(a) ? only(last.map((t) => t.id)) : []);
  },
  "maximum-depth": (i, a) => {
    const w = deep(twigs(i.root)[0]);
    return tree(i.root, w.length === a ? trail(w) : []);
  },
  "minimum-depth": (i, a) => tree(i.root, trail(down(twigs(i.root)[0], (w) => w.length === a))),
  "path-sum": (i, a) =>
    tree(
      i.root,
      a === true ? trail(down(twigs(i.root)[0], (w) => sum(w.map((t) => t.value as number)) === i.target)) : [],
    ),
  "diameter-of-binary-tree": (i, a) => {
    for (const t of twigs(i.root)) {
      const [l, r] = [deep(t.left), deep(t.right)];
      if (a > 0 && l.length + r.length === a) return tree(i.root, trail([...l, t, ...r]));
    }
    return tree(i.root);
  },
  "binary-tree-maximum-path-sum": (i, a) => {
    for (const t of twigs(i.root)) {
      const [l, r] = [heavy(t.left), heavy(t.right)];
      const way = [...(l.all > 0 ? l.way : []), t, ...(r.all > 0 ? r.way : [])];
      if (sum(way.map((x) => x.value as number)) === a) return tree(i.root, trail(way));
    }
    return tree(i.root);
  },
  "lowest-common-ancestor": node("p", "q"),
  "nodes-at-distance-k": node("target"),
  "time-to-burn-a-tree": (i) => tree(i.root, only(holding(i.root, i.start), "q")),
  "build-tree-from-preorder-and-inorder": none,
  // 15 search trees
  "search-in-a-bst": (i, a) => {
    const t = twigs(i.root).find((t) => t.value === i.val);
    return tree(
      i.root,
      t && Array.isArray(a) && a[0] === t.value ? [{ on: below(t).map((x) => x.id), trail: true }] : [],
    );
  },
  "insert-into-a-bst": (i) => tree(i.root),
  "delete-node-in-a-bst": (i) => tree(i.root, only(holding(i.root, i.key), "q")),
  "kth-smallest-in-a-bst": node(),
  "floor-and-ceil-in-a-bst": node(),
  "lowest-common-ancestor-of-a-bst": node("p", "q"),
  "range-sum-of-a-bst": (i) =>
    tree(
      i.root,
      only(
        twigs(i.root)
          .filter((t) => (t.value as number) >= i.low && (t.value as number) <= i.high)
          .map((t) => t.id),
      ),
    ),
  "closest-value-in-a-bst": node(),
  "inorder-successor-in-a-bst": node("p"),
  "two-sum-in-a-bst": (i, a) => {
    const all = twigs(i.root);
    const x = all.find((t) => all.some((u) => u !== t && (u.value as number) + (t.value as number) === i.k));
    return tree(i.root, a === true && x ? only(holding(i.root, [x.value, i.k - (x.value as number)])) : []);
  },
  "convert-sorted-array-to-bst": none,
  "bst-from-preorder": none,
  "largest-bst-subtree": (i, a) => {
    const ordered = (t?: Twig): number[] => (t ? [...ordered(t.left), t.value as number, ...ordered(t.right)] : []);
    const t = twigs(i.root).find((t) => below(t).length === a && ordered(t).every((x, k, l) => !k || l[k - 1] < x));
    return tree(i.root, trail(below(t)));
  },
  // 16 graphs
  "max-area-of-island": (i, a) => {
    const g = i.grid as number[][];
    for (let r = 0; r < g.length; r++)
      for (let c = 0; c < g[r].length; c++)
        if (g[r][c] === 1 && patch(g, r, c).length === a) return grid(g, only(patch(g, r, c)));
    return grid(g);
  },
  "flood-fill": (i) => grid(i.image, only([at(i.image, i.sr, i.sc)], "q")),
  "shortest-path-in-binary-matrix": way("grid", ALL, { cost: () => 1, open: (c) => c === 0 }),
  "pacific-atlantic-water-flow": (i, a) =>
    grid(
      i.heights,
      Array.isArray(a)
        ? only(
            a
              .filter((p) => Array.isArray(p) && i.heights[p[0]]?.[p[1]] !== undefined)
              .map((p) => at(i.heights, p[0], p[1])),
          )
        : [],
    ),
  "connected-components": plain(),
  "valid-path": (i, a) => {
    const w = a === true ? route(i.edges, i.source, i.destination, i.n, true) : null;
    return graph({
      n: i.n,
      edges: i.edges,
      marks: [...only([i.source, i.destination], "q"), ...only(w?.way.map((e) => "e" + e) ?? [])],
    });
  },
  "is-graph-bipartite": (i, a) => {
    const side: (number | undefined)[] = [];
    if (a === true)
      for (let s = 0; s < i.n; s++) {
        if (side[s] !== undefined) continue;
        side[s] = 0;
        const todo = [s];
        for (const u of todo)
          for (const [x, y] of i.edges as number[][])
            for (const [p, q] of [
              [x, y],
              [y, x],
            ])
              if (p === u && side[q] === undefined) {
                side[q] = 1 - side[u]!;
                todo.push(q);
              }
      }
    return graph({ n: i.n, edges: i.edges, marks: only(range(0, i.n - 1).filter((k) => side[k] === 1)) });
  },
  "detect-cycle-undirected": plain(),
  "detect-cycle-directed": plain("edges", true),
  "eventual-safe-states": nodes("edges", true),
  "course-schedule": course,
  "course-schedule-order": course,
  "dijkstra-shortest-paths": distances(),
  "bellman-ford": distances(),
  "cheapest-flights-within-k-stops": (i, a) => {
    const w = route(i.flights, i.src, i.dst, i.k + 1);
    return graph({
      n: i.n,
      edges: i.flights,
      directed: true,
      marks: [...only([i.src, i.dst], "q"), ...only(w && w.all === a ? w.way.map((e) => "e" + e) : [])],
    });
  },
  "floyd-warshall": plain("edges", true),
  "number-of-shortest-paths": plain("roads"),
  "swim-in-rising-water": (i) => grid(i.grid),
  "path-with-minimum-effort": (i) => grid(i.heights),
  "redundant-connection": (i, a) => {
    const n = Math.max(...i.edges.flat());
    const e = Array.isArray(a) ? i.edges.findIndex((x: number[]) => String(x) === String(a)) : -1;
    return graph({ n, from: 1, edges: i.edges, marks: only(e < 0 ? [] : ["e" + e]) });
  },
  "is-graph-a-tree": plain(),
  "connect-the-network": plain("connections"),
  "most-stones-removed": (i) => (near(i.stones) ? { kind: "points", points: i.stones } : null),
  "making-a-large-island": (i) => grid(i.grid),
  "minimum-spanning-tree": (i, a) => {
    const t = tied(i.n, i.edges);
    return graph({
      n: i.n,
      edges: i.edges,
      marks: only(sum(t.map((e) => i.edges[e][2])) === a ? t.map((e) => "e" + e) : []),
    });
  },
  "min-cost-to-connect-all-points": (i, a) => {
    const p = i.points as number[][];
    if (!near(p)) return null;
    const edges = p.flatMap((x, k) =>
      p.slice(k + 1).map((y, j) => [k, k + 1 + j, Math.abs(x[0] - y[0]) + Math.abs(x[1] - y[1])]),
    );
    const t = tied(p.length, edges).map((e) => edges[e]);
    return {
      kind: "points",
      points: p,
      lines: sum(t.map((e) => e[2])) === a ? t.map((e): [number, number] => [e[0], e[1]]) : [],
    };
  },
  "critical-connections": (i, a) => {
    const on = Array.isArray(a)
      ? a.map((x) => i.connections.findIndex((e: number[]) => sorted(e) === sorted(x))).filter((k) => k >= 0)
      : [];
    return graph({ n: i.n, edges: i.connections, marks: only(on.map((k) => "e" + k)) });
  },
  "articulation-points": nodes(),
  "strongly-connected-components": plain("edges", true),
  "minimum-height-trees": nodes(),
  // 17 dynamic programming
  "min-cost-climbing-stairs": (i, a) => {
    const v = i.cost as number[];
    const ok = (at: number[]) =>
      at[0] <= 1 &&
      at.every((k, j) => !j || k - at[j - 1] <= 2) &&
      at.at(-1)! >= v.length - 2 &&
      sum(at.map((k) => v[k])) === a;
    return cells(v, only(choose(v.length, (at) => at.length > 0 && ok(at))));
  },
  "house-robber": adds("nums", (_, a) => (a > 0 ? a : null), 2),
  "house-robber-ii": (i, a) => {
    const v = i.nums as number[];
    return cells(
      v,
      only(
        a > 0
          ? choose(
              v.length,
              (at) => sum(at.map((k) => v[k])) === a && !(at.length > 1 && at[0] === 0 && at.at(-1) === v.length - 1),
              2,
            )
          : [],
      ),
    );
  },
  "coin-change": none,
  "coin-change-ii": none,
  "longest-increasing-subsequence": (i, a) => {
    const on = climb(i.nums, (b, k) => i.nums[b.at(-1)!] < i.nums[k]);
    return bars(i.nums, on.length === a ? only(on) : []);
  },
  "partition-equal-subset-sum": adds("nums", (i, a) => (a === true ? sum(i.nums) / 2 : null)),
  "subset-sum": adds("nums", (i, a) => (a === true && i.target ? i.target : null)),
  "unique-paths-with-obstacles": (i) => grid(i.grid),
  "minimum-path-sum": way("grid", DOWN),
  "triangle-minimum-path": way(
    "triangle",
    [
      [1, 0],
      [1, 1],
    ],
    { end: (g, r) => r === g.length - 1 },
  ),
  "maximal-square": block("matrix", true),
  "minimum-falling-path-sum": way(
    "matrix",
    [
      [1, -1],
      [1, 0],
      [1, 1],
    ],
    { top: true, end: (g, r) => r === g.length - 1 },
  ),
  "longest-common-substring": (i, a) => {
    const from = range(0, i.a.length - 1).find(
      (k) => a > 0 && i.b.includes(i.a.slice(k, k + a)) && k + a <= i.a.length,
    );
    if (from === undefined) return null;
    const part = i.a.slice(from, from + a);
    return [
      cells(i.a, whole(from, from + a - 1), "a"),
      cells(i.b, whole(i.b.indexOf(part), i.b.indexOf(part) + a - 1), "b"),
    ];
  },
  "longest-common-subsequence": (i, a) => {
    const t = Array.from({ length: i.a.length + 1 }, () => Array(i.b.length + 1).fill(0));
    for (let x = i.a.length - 1; x >= 0; x--)
      for (let y = i.b.length - 1; y >= 0; y--)
        t[x][y] = i.a[x] === i.b[y] ? t[x + 1][y + 1] + 1 : Math.max(t[x + 1][y], t[x][y + 1]);
    if (t[0][0] !== a || !a) return null;
    const [p, q]: number[][] = [[], []];
    for (let [x, y] = [0, 0]; t[x][y];)
      if (i.a[x] === i.b[y]) {
        p.push(x++);
        q.push(y++);
      } else t[x + 1][y] >= t[x][y + 1] ? x++ : y++;
    return [cells(i.a, only(p), "a"), cells(i.b, only(q), "b")];
  },
  "longest-palindromic-subsequence": (i, a) => {
    const v = [...i.s];
    const on =
      v.length <= 14
        ? choose(v.length, (at) => at.length === a && at.every((k, j) => v[k] === v[at[at.length - 1 - j]]))
        : [];
    return on.length ? cells(v, only(on)) : null;
  },
  "zero-one-knapsack": (i, a) => {
    const on = choose(
      i.weights.length,
      (at) => sum(at.map((k) => i.weights[k])) <= i.capacity && sum(at.map((k) => i.values[k])) === a,
    );
    return i.weights.length ? [cells(i.weights, only(on), "weights"), cells(i.values, only(on), "values")] : null;
  },
  "rod-cutting": none,
  "burst-balloons": none,
  "matrix-chain-multiplication": none,
  "travelling-salesman": (i) => grid(i.dist),
  "job-scheduling-with-profit": (i, a) => {
    const j = i.jobs as number[][];
    const on = choose(
      j.length,
      (at) =>
        sum(at.map((k) => j[k][2])) === a &&
        at.every((x) => at.every((y) => x === y || j[x][1] <= j[y][0] || j[y][1] <= j[x][0])),
    );
    return j.length ? { kind: "spans", spans: j.map((x) => x.slice(0, 2)), marks: only(on) } : null;
  },
  "minimum-cost-to-cut-a-stick": none,
  "longest-valid-parentheses": long("s", balanced),
  // 18 tries, 19 strings, 20 maths, 21 design
  "maximum-xor-with-queries": none,
  "word-search-ii": (i, a) => {
    const ways = Array.isArray(a) ? a.filter((w) => typeof w === "string").map((w) => trace(i.board, w)) : [];
    return grid(
      i.board.map((r: string) => [...r]),
      ways.filter((on) => on.length).map((on) => ({ on, trail: true })),
    );
  },
  "index-pairs-of-a-string": (i, a) =>
    i.text
      ? cells(
          i.text,
          Array.isArray(a) ? a.filter((p) => Array.isArray(p) && p.every(isInt)).flatMap(([x, y]) => whole(x, y)) : [],
        )
      : null,
  "find-the-needle": (i, a) =>
    i.haystack ? cells(i.haystack, isInt(a) && a >= 0 && i.needle ? whole(a, a + i.needle.length - 1) : []) : null,
  "prefix-function": under("s"),
  "z-function": under("s"),
  "count-overlapping-occurrences": (i, a) =>
    i.text ? cells(i.text, places(i.text, i.pattern).length === a ? only(places(i.text, i.pattern)) : []) : null,
  "repeated-substring-pattern": (i, a) => {
    const n = range(1, Math.floor(i.s.length / 2)).find((k) => i.s === i.s.slice(0, k).repeat(i.s.length / k));
    return a === true && n
      ? cells(
          i.s,
          range(0, i.s.length / n - 1).flatMap((k) => whole(k * n, k * n + n - 1)),
        )
      : null;
  },
  "longest-happy-prefix": (i, a) =>
    typeof a === "string" && a && i.s.startsWith(a)
      ? cells(i.s, [...whole(0, a.length - 1), ...whole(i.s.length - a.length, i.s.length - 1)])
      : null,
  "longest-repeated-substring": (i, a) => {
    const from = range(0, i.s.length - 1).find(
      (k) => a > 0 && i.s.indexOf(i.s.slice(k, k + a), k + 1) >= 0 && k + a <= i.s.length,
    );
    if (from === undefined) return null;
    const next = i.s.indexOf(i.s.slice(from, from + a), from + 1);
    return cells(i.s, [...whole(from, from + a - 1), ...whole(next, next + a - 1)]);
  },
  "suffix-array": (i) => (i.s ? cells(i.s) : null),
  "longest-substring-with-at-least-k-repeating": long("s", (p, i) => p.every((c) => count(p, c) >= i.k)),
  "chinese-remainder-theorem": none,
  "super-pow": none,
  "max-points-on-a-line": (i, a) => {
    const p = i.points as number[][];
    if (!near(p)) return null;
    for (let x = 0; x < p.length; x++)
      for (let y = x + 1; y < p.length; y++) {
        const on = range(0, p.length - 1).filter(
          (k) => (p[y][0] - p[x][0]) * (p[k][1] - p[x][1]) === (p[y][1] - p[x][1]) * (p[k][0] - p[x][0]),
        );
        if (on.length === a) {
          const by = [...on].sort((k, j) => p[k][0] - p[j][0] || p[k][1] - p[j][1]);
          return { kind: "points", points: p, marks: only(on), lines: [[by[0], by.at(-1)!]] };
        }
      }
    return { kind: "points", points: p };
  },
  "fenwick-tree": (i) => cells(i.nums),
  "segment-tree-minimum": (i) => cells(i.nums),
  "sparse-table": (i) => cells(i.nums),
};
/** What they give back is a grid like the one they were given. */
const GRIDS = new Set([
  "transpose-matrix",
  "set-matrix-zeroes",
  "rotate-matrix",
  "flood-fill",
  "distance-to-nearest-zero",
  "sudoku-solver",
]);
/** What comes back is a part of what was given, and marked there. */
const PART = new Set(["middle-of-linked-list", "search-in-a-bst"]);
const GRID = /^(matrix|grid|board|maze|image|mat|heights|dungeon|dist)$/;

/** What a parameter looks like, by its type. */
function usual(p: CaseProblem["function"], i: Input): View[] {
  const out: View[] = [];
  for (const { name, type } of p.params) {
    const v = i[name];
    if (type === "ListNode")
      out.push({ kind: "chain", values: Array.isArray(v) ? v : v.values, cycle: v.cycle, label: name });
    else if (type === "list[ListNode]") for (const l of v) out.push({ kind: "chain", values: l });
    else if (type === "TreeNode") out.push({ kind: "tree", values: v, label: name });
    else if (type === "list[int]" && v.length) out.push(cells(v, [], name));
    else if (type === "list[list[int]]" && GRID.test(name) && v[0]?.length)
      out.push({ kind: "grid", rows: v, thirds: name === "board" && v.length === 9, label: name });
    else if (type === "list[list[int]]" && /^(lists|arrays)$/.test(name))
      for (const l of v) if (l.length) out.push(cells(l));
  }
  if (out.length === 1) delete out[0].label;
  return out;
}
/** Too much of it is no picture any more. */
const LARGE = { cells: 40, bars: 40, chain: 24, joined: 20, tree: 40, spans: 16, points: 20, graph: 14, grid: 14 };
const size = (v: View): number =>
  v.kind === "graph"
    ? v.n
    : v.kind === "grid"
      ? Math.max(v.rows.length, v.rows[0]?.length ?? 99)
      : v.kind === "spans"
        ? v.spans.length
        : v.kind === "points"
          ? v.points.length
          : v.values.length;
function fits(v: View): boolean {
  const n = size(v);
  const empty = n === 0 && !["chain", "tree"].includes(v.kind);
  return !empty && n <= LARGE[v.kind] && !(v.kind === "graph" && v.edges.length > 24);
}
function result(p: CaseProblem["function"], name: string, s: Said): View | null {
  if (!Array.isArray(s.value) || PART.has(name)) return null;
  const { label } = s;
  if (p.returns === "ListNode") return { kind: "chain", values: s.value, label };
  if (p.returns === "TreeNode") return { kind: "tree", values: s.value, label };
  if (GRIDS.has(name) && s.value.length && s.value.every((r) => Array.isArray(r) && r.length))
    return { kind: "grid", rows: s.value, thirds: name === "sudoku-solver", label };
  return null;
}

/** Puts a second answer into the picture of the first. What is in both has a color of its own: only the rest is worth looking at. */
function join(a: View, b: View) {
  const single = (m: Mark) => !m.whole && !m.trail && m.as !== "q";
  const [mine, theirs] = [a, b].map((v) => (v.marks ?? []).filter(single).flatMap((m) => m.on));
  const both = new Set(mine.filter((x) => theirs.includes(x)));
  const rest = [...(a.marks ?? []), ...(b.marks ?? []).filter((m) => m.as !== "q")].map((m) =>
    single(m) ? { ...m, on: m.on.filter((x) => !both.has(x)) } : m,
  );
  a.marks = both.size ? [...rest, { on: [...both], as: "both" }] : rest;
  if (a.kind === "spans" && b.kind === "spans" && b.then) a.then = [...(a.then ?? []), ...b.then];
}

/** The picture of an input, with the answers in it. Empty where a picture says nothing that the text does not. */
export function picture(name: string, p: CaseProblem["function"], input: Input, said: Said[]): string {
  name = name.replace(/^sheet-/, "");
  const rule = RULES[name];
  const look = (a: unknown): View[] => {
    const v = rule ? rule(input, a) : usual(p, input);
    return v === null ? [] : [v].flat();
  };
  let views: View[] = [];
  said.forEach((s, k) => {
    // An answer of the reader may be anything at all.
    let v: View[] = [];
    try {
      v = look(s.value);
    } catch {}
    // A right number is found again in the input. A wrong one may stand there as well, and yet the reader did not get it from there.
    if (s.as === "bad" && p.returns === "int" && !rule?.points)
      for (const x of v) x.marks = x.marks?.filter((m) => m.as === "q");
    for (const m of v.flatMap((x) => x.marks ?? [])) if (m.as !== "q" && s.as) m.as = s.as;
    for (const t of v.flatMap((x) => (x.kind === "spans" && x.then) || [])) t.as = s.as;
    if (!k) views = v;
    else v.forEach((x, j) => views[j]?.kind === x.kind && join(views[j], x));
  });
  const all = [...views, ...said.flatMap((s) => result(p, name, s) ?? [])].filter(fits);
  // One number in a box says no more than the number.
  if (all.length > 6 || all.every((v) => size(v) < 2)) return "";
  return draw(all);
}
