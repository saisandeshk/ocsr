// Comparing and merging text by lines. The editor uses it to bring in changes from disk without losing the cursor,
// and both sides use it when a file changed in two places at once.

/** Lines [a0, a1) of the first text became lines [b0, b1) of the second. */
export type Hunk = { a0: number; a1: number; b0: number; b1: number };
export const lines = (text: string) => text.split("\n");

/** The differences between two lists of lines (Myers). Very different texts come back as one big change. */
export function compare(a: string[], b: string[], limit = 2000): Hunk[] {
  let s = 0;
  let ea = a.length;
  let eb = b.length;
  while (s < ea && s < eb && a[s] === b[s]) s++;
  while (ea > s && eb > s && a[ea - 1] === b[eb - 1]) (ea--, eb--);
  const n = ea - s;
  const m = eb - s;
  if (!n && !m) return [];
  const whole = [{ a0: s, a1: ea, b0: s, b1: eb }];
  if (!n || !m) return whole;
  // Numbers compare faster than strings.
  const ids = new Map<string, number>();
  const id = (l: string) => {
    let i = ids.get(l);
    if (i === undefined) ids.set(l, (i = ids.size));
    return i;
  };
  const A = Int32Array.from({ length: n }, (_, i) => id(a[s + i]));
  const B = Int32Array.from({ length: m }, (_, i) => id(b[s + i]));
  const max = Math.min(n + m, limit);
  const v = new Int32Array(2 * max + 3);
  const trail: Int32Array[] = [];
  let found = -1;
  for (let d = 0; d <= max && found < 0; d++) {
    trail.push(v.slice(max - d, max + d + 3));
    for (let k = -d; k <= d; k += 2) {
      let x = k === -d || (k !== d && v[max + k] < v[max + k + 2]) ? v[max + k + 2] : v[max + k] + 1;
      let y = x - k;
      while (x < n && y < m && A[x] === B[y]) (x++, y++);
      v[max + 1 + k] = x;
      if (x >= n && y >= m) {
        found = d;
        break;
      }
    }
  }
  if (found < 0) return whole;
  const out: Hunk[] = [];
  let x = n;
  let y = m;
  for (let d = found; d > 0; d--) {
    const at = (k: number) => trail[d][k + d + 1];
    const k = x - y;
    const down = k === -d || (k !== d && at(k - 1) < at(k + 1));
    const px = down ? at(k + 1) : at(k - 1);
    const py = px - (down ? k + 1 : k - 1);
    const h = { a0: s + px, a1: s + px + (down ? 0 : 1), b0: s + py, b1: s + py + (down ? 1 : 0) };
    const l = out[out.length - 1];
    if (l && l.a0 === h.a1 && l.b0 === h.b1) {
      l.a0 = h.a0;
      l.b0 = h.b0;
    } else out.push(h);
    x = px;
    y = py;
  }
  return out.reverse();
}

/** Merges two edits of the same text. Returns null where both changed the same lines in different ways. */
export function merge(base: string, mine: string, theirs: string): string | null {
  if (mine === theirs || base === theirs) return mine;
  if (base === mine) return theirs;
  const o = lines(base);
  const a = lines(mine);
  const b = lines(theirs);
  const A = compare(o, a);
  const B = compare(o, b);
  const out: string[] = [];
  let at = 0;
  let i = 0;
  let j = 0;
  while (i < A.length || j < B.length) {
    const x = A[i];
    const y = B[j];
    if (
      x &&
      y &&
      x.a0 === y.a0 &&
      x.a1 === y.a1 &&
      a.slice(x.b0, x.b1).join("\n") === b.slice(y.b0, y.b1).join("\n") &&
      x.b1 - x.b0 === y.b1 - y.b0
    ) {
      out.push(...o.slice(at, x.a0), ...a.slice(x.b0, x.b1));
      at = x.a1;
      i++;
      j++;
      continue;
    }
    // Changes that touch are not safe to combine: nobody knows which comes first.
    if (x && y && x.a0 <= y.a1 && y.a0 <= x.a1) return null;
    const mineFirst = !y || (x && x.a0 < y.a0);
    const h = mineFirst ? x : y;
    out.push(...o.slice(at, h.a0), ...(mineFirst ? a : b).slice(h.b0, h.b1));
    at = h.a1;
    if (mineFirst) i++;
    else j++;
  }
  return [...out, ...o.slice(at)].join("\n");
}
