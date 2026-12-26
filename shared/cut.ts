// Where on its page a figure, a table or a formula lies, so that it can be cut out of it. The text says how much room there
// is around a caption: up to the next paragraph, heading or caption. The ink on the page then says which part of that room is
// the figure, and on which side of its caption. Heights grow upwards here, as in the file.
import { shared, usual, type Bit } from "./papers.ts";

/** A stretch of a page in points: left, bottom, right, top. */
export type Box = [x0: number, y0: number, x1: number, y1: number];
/** Around a caption: where its figure can be. `ruled`: it is an algorithm, whose words look like a paragraph's, and only the
 *  rules around it say how far it goes. */
export type Room = { over: Box; under: Box; ruled?: boolean };
export type Column = [left: number, right: number];

export const boxOf = (bits: Bit[]): Box => [
  Math.min(...bits.map((b) => b.x)),
  Math.min(...bits.map((b) => b.y - b.size * 0.25)),
  Math.max(...bits.map((b) => b.x2)),
  Math.max(...bits.map((b) => b.y + b.size * 0.8)),
];
/** The columns of a page: where many of its lines begin, and where these end. */
export function columnsOf(bits: Bit[], size: number): Column[] {
  const out: Column[] = [];
  let left = bits.filter((b) => Math.abs(b.size - size) < 0.4 && b.text.length > 24);
  while (left.length > 2) {
    const x = usual(left, (b) => Math.round(b.x))!;
    const own = left.filter((b) => Math.abs(b.x - x) < 2);
    if (own.length < 3) break;
    const ends = own.map((b) => b.x2).sort((a, b) => a - b);
    const right = ends[Math.floor(ends.length * 0.85)];
    out.push([Math.min(...own.map((b) => b.x)), right]);
    // What begins further in, such as a list, belongs to the same column.
    left = left.filter((b) => b.x >= right || b.x2 <= x + 2);
  }
  return out.sort((a, b) => a[0] - b[0]);
}
/** The columns of each page. What stands within a column that is far more usual is a wide cell, or a box with words in it. */
export function layouts(pages: Bit[][], size: number): Column[][] {
  const all = pages.map((b) => columnsOf(b, size));
  const usually = (c: Column) =>
    all.filter((l) => l.some((o) => Math.abs(o[0] - c[0]) < 4 && Math.abs(o[1] - c[1]) < 4)).length;
  const known = new Map<string, number>();
  const count = (c: Column) => {
    const key = c.map(Math.round).join();
    if (!known.has(key)) known.set(key, usually(c));
    return known.get(key)!;
  };
  const every = [...new Map(all.flat().map((c) => [c.map(Math.round).join(), c])).values()].filter((c) => count(c) > 2);
  return all.map((l) =>
    l.filter(
      (c) =>
        !every.some(
          (o) => o[0] < c[0] - 8 && o[1] > c[1] - 4 && o[1] - o[0] > c[1] - c[0] + 40 && count(o) > count(c) * 2,
        ),
    ),
  );
}
/** The lines of paragraphs: they reach from one edge of a column to the other, or stand right under or over one that does. */
export function paragraphs(bits: Bit[], columns: Column[], size: number, font?: string): Bit[] {
  const out = new Set<Bit>();
  for (const [left, right] of columns) {
    const own = bits.filter(
      (b) => Math.abs(b.size - size) < 0.4 && b.x > left - 3 && b.x < left + 45 && b.x2 < right + 4,
    );
    const full = own.filter(
      (b) =>
        b.text.length > 24 &&
        (Math.abs(b.x2 - right) < 2.5 || (b.font === font && b.x < left + 3 && b.x2 - b.x > (right - left) * 0.7)),
    );
    const steps = full.slice(1).map((b, i) => full[i].y - b.y);
    const step = steps.filter((d) => d > size * 0.8 && d < size * 2).sort((a, b) => a - b)[0] ?? size * 1.25;
    for (let more = full; more.length;) {
      for (const b of more) out.add(b);
      const beside = (b: Bit) => (o: Bit) =>
        Math.abs(o.y - b.y) > size * 0.8 && Math.abs(o.y - b.y) < step * 1.15 && shared(o, b) > 0.8;
      more = own.filter((b) => !out.has(b) && (b.font === font || b.text.length > 12) && more.some(beside(b)));
    }
  }
  // A heading that the contents do not have: large, and alone at the edge of its column.
  const head = (b: Bit) =>
    b.size > size * 1.15 &&
    /\p{L}{4}/u.test(b.text) &&
    columns.some(([left]) => Math.abs(b.x - left) < 3) &&
    !bits.some((o) => o !== b && Math.abs(o.y - b.y) < b.size && o.x > b.x);
  return [...out, ...bits.filter(head)];
}

/** `others` are the captions beside this one, `walls` what cannot be a part of a figure: paragraphs, headings, footnotes. */
export function roomOf(own: Bit[], others: Bit[][], walls: Bit[], bits: Bit[], columns: Column[], page: Box): Room {
  const [x0, y0, x1, y1] = boxOf(own);
  const col = columns.find(([l, r]) => x0 > l - 5 && x1 < r + 5);
  // Drawings hang over the edges of their column a little.
  const more = col ? 6 : 14;
  let left = Math.min(x0, ...(col ? [col] : columns).map((c) => c[0])) - more;
  let right = Math.max(x1, ...(col ? [col] : columns).map((c) => c[1])) + more;
  // Two figures beside each other, each over its own caption.
  const captions = others.map(boxOf);
  for (const b of captions) {
    if (b[3] < y0 - 4 || b[1] > y1 + 4) continue;
    if (b[2] <= x0) left = Math.max(left, (b[2] + x0) / 2);
    if (b[0] >= x1) right = Math.min(right, (b[0] + x1) / 2);
  }
  // A paragraph beside the caption goes round the figure.
  for (const w of walls) {
    if (w.y > y1 || w.y + w.size < y0) continue;
    if (w.x2 < x0) left = Math.max(left, w.x2 + 2);
    if (w.x > x1) right = Math.min(right, w.x - 2);
  }
  // What crosses the edge of the column stands over all of them: the title of the paper, a wide figure's words.
  const across = col
    ? bits.filter((b) => !own.includes(b) && (b.x < left - 6 ? b.x2 > left + 6 : b.x < right - 6 && b.x2 > right + 6))
    : [];
  const stops = [...[...walls, ...across].map((w) => boxOf([w])), ...captions].filter(
    (b) => Math.min(b[2], right) - Math.max(b[0], left) > 4,
  );
  const top = Math.min(page[3], ...stops.filter((b) => b[1] > y1 - 2).map((b) => b[1]));
  const low = Math.max(page[1], ...stops.filter((b) => b[3] < y0 + 2).map((b) => b[3]));
  return { over: [left, y1, right, top], under: [left, low, right, y0] };
}

/** The ink of a page, one point to a pixel, row by row from its top. `x` and `y` are its left and its upper edge in the file. */
export type Ink = { x: number; y: number; w: number; h: number; on: Uint8Array };
export function inkOf(rgba: Uint8ClampedArray, w: number, h: number, x = 0, y = h): Ink {
  const n = new Map<number, number>();
  for (let i = 0; i < rgba.length; i += 4 * 7) {
    const c = (rgba[i] << 16) | (rgba[i + 1] << 8) | rgba[i + 2];
    n.set(c, (n.get(c) ?? 0) + 1);
  }
  const paper = [...n].reduce((a, b) => (b[1] > a[1] ? b : a))[0];
  const [r, g, b] = [paper >> 16, (paper >> 8) & 255, paper & 255];
  const on = new Uint8Array(w * h);
  for (let i = 0; i < on.length; i++)
    if (Math.abs(rgba[i * 4] - r) + Math.abs(rgba[i * 4 + 1] - g) + Math.abs(rgba[i * 4 + 2] - b) > 36) on[i] = 1;
  return { x, y, w, h, on };
}

const within = (v: number, most: number) => Math.max(0, Math.min(most, Math.round(v)));
type Part = { box: Box; gap: number };
/** The part of a room that carries ink, and how far from the caption it begins. */
function filled(ink: Ink, [x0, y0, x1, y1]: Box, over: boolean, ruled = false): Part | null {
  const [l, r] = [within(x0 - ink.x, ink.w), within(x1 - ink.x, ink.w)];
  // The rule can be as close to the caption as its lowest letters.
  const close = ruled ? 5 : 0;
  const [t, b] = [within(ink.y - y1 - (over ? 0 : close), ink.h), within(ink.y - y0 + (over ? close : 0), ink.h)];
  if (r - l < 24 || b - t < 12) return null;
  const row = (k: number) => (over ? b - 1 - k : t + k) * ink.w;
  /** Rows with ink, in stretches, from the caption outwards. */
  const runs: { from: number; to: number }[] = [];
  /** Rows that are a line from one side to the other. */
  const rules: number[] = [];
  for (let k = 0; k < b - t; k++) {
    const y = row(k);
    if (ink.on.subarray(y + l, y + r).indexOf(1) < 0) continue;
    let n = 0;
    for (let x = l; x < r; x++) n += ink.on[y + x];
    if (n > (r - l) * 0.8 && rules.at(-1) !== k - 1) rules.push(k);
    const last = runs.at(-1);
    if (last?.to === k - 1) last.to = k;
    else runs.push({ from: k, to: k });
  }
  if (ruled) {
    const [a, z] = rules;
    if (!(a < 18) || !(z - a > 20) || !runs.some((x) => x.to > a + 6 && x.from < z - 6)) return null;
    runs.splice(0, runs.length, { from: a, to: z });
  }
  const thin = (x?: { from: number; to: number }) => !!x && x.to - x.from < 3;
  // A lone rule at the far end is the edge of the page's head, or of its footnotes. A little ink at the caption is its own.
  while (
    runs.length > 1 &&
    thin(runs.at(-1)) &&
    runs.at(-1)!.from - runs.at(-2)!.to > 5 &&
    b - t - runs.at(-1)!.to < 10
  )
    runs.pop();
  if (
    runs.length > 1 &&
    !rules.includes(runs[0].from) &&
    thin(runs[0]) &&
    runs[0].from < 3 &&
    runs[1].from - runs[0].to > 3
  )
    runs.shift();
  // What stands far apart from the rest is something else.
  const apart = runs.findIndex((x, i) => i > 0 && x.from - runs[i - 1].to > 44);
  if (apart > 0) runs.length = apart;
  if (!runs.length || runs.at(-1)!.to - runs[0].from < 12) return null;
  const [near, far] = [runs[0].from, runs.at(-1)!.to];
  let [m, n] = [r, l];
  for (let k = near; k <= far; k++)
    for (let x = l; x < r; x++)
      if (ink.on[row(k) + x]) {
        if (x < m) m = x;
        if (x >= n) n = x + 1;
      }
  if (n - m < 24) return null;
  const [y, z] = over ? [b - 1 - far, b - near] : [t + near, t + far + 1];
  return { box: [ink.x + m, ink.y - z, ink.x + n, ink.y - y], gap: near };
}
/** The figures that belong to the captions of a page, without them. Null where that cannot be told. A caption keeps closer to
 *  its own figure than to the next one, so the nearest pairs come first, and no figure goes to two captions. Where one is as
 *  near above as below, it is the one above. */
export function cutOut(ink: Ink, rooms: Room[]): (Box | null)[] {
  const pairs = rooms
    .flatMap((room, i) => [
      { i, part: filled(ink, room.over, true, room.ruled), more: 0 },
      { i, part: filled(ink, room.under, false, room.ruled), more: 4 },
    ])
    .flatMap(({ i, part, more }) => (part && part.gap < 44 ? [{ i, box: part.box, far: part.gap + more }] : []))
    .sort((a, b) => a.far - b.far);
  const both = (a: Box, b: Box) =>
    Math.min(a[2], b[2]) - Math.max(a[0], b[0]) > 4 && Math.min(a[3], b[3]) - Math.max(a[1], b[1]) > 4;
  const out: (Box | null)[] = rooms.map(() => null);
  for (const { i, box } of pairs) if (!out[i] && !out.some((o) => o && both(o, box))) out[i] = box;
  return out;
}
