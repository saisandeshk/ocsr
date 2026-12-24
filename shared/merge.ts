// Comparing and merging text by lines. The editor uses it to bring in changes from disk without losing the cursor,
// and both sides use it when a file changed in two places at once.

/** Lines [a0, a1) of the first text became lines [b0, b1) of the second. */
export type Hunk = { a0: number; a1: number; b0: number; b1: number };
export const lines = (text: string) => text.split("\n");

/** The differences between two lists of lines (Myers). Very different texts come back as one big change. */
export function compare(a: string[], b: string[], limit = 2000): Hunk[] {
  let s = 0, ea = a.length, eb = b.length;
  while (s < ea && s < eb && a[s] === b[s]) s++;
  while (ea > s && eb > s && a[ea - 1] === b[eb - 1]) ea--, eb--;
  const n = ea - s, m = eb - s; if (!n && !m) return [];
  const whole = [{ a0: s, a1: ea, b0: s, b1: eb }]; if (!n || !m) return whole;
  // Numbers compare faster than strings.
  const ids = new Map<string, number>(), id = (l: string) => { let i = ids.get(l); if (i === undefined) ids.set(l, (i = ids.size)); return i; };
  const A = Int32Array.from({ length: n }, (_, i) => id(a[s + i])), B = Int32Array.from({ length: m }, (_, i) => id(b[s + i]));
  const max = Math.min(n + m, limit), v = new Int32Array(2 * max + 3), trail: Int32Array[] = []; let found = -1;
  for (let d = 0; d <= max && found < 0; d++) {
    trail.push(v.slice(max - d, max + d + 3));
    for (let k = -d; k <= d; k += 2) {
      let x = k === -d || (k !== d && v[max + k] < v[max + k + 2]) ? v[max + k + 2] : v[max + k] + 1, y = x - k;
      while (x < n && y < m && A[x] === B[y]) x++, y++;
      v[max + 1 + k] = x; if (x >= n && y >= m) { found = d; break; }
    }
  }
  if (found < 0) return whole;
  const out: Hunk[] = []; let x = n, y = m;
  for (let d = found; d > 0; d--) {
    const at = (k: number) => trail[d][k + d + 1], k = x - y, down = k === -d || (k !== d && at(k - 1) < at(k + 1)), px = down ? at(k + 1) : at(k - 1), py = px - (down ? k + 1 : k - 1);
    const h = { a0: s + px, a1: s + px + (down ? 0 : 1), b0: s + py, b1: s + py + (down ? 1 : 0) }, l = out[out.length - 1];
    if (l && l.a0 === h.a1 && l.b0 === h.b1) { l.a0 = h.a0; l.b0 = h.b0; } else out.push(h);
    x = px; y = py;
  }
  return out.reverse();
}

/** Merges two edits of the same text. Returns null where both changed the same lines in different ways. */
export function merge(base: string, mine: string, theirs: string): string | null {
  if (mine === theirs || base === theirs) return mine;
  if (base === mine) return theirs;
  const o = lines(base), a = lines(mine), b = lines(theirs), A = compare(o, a), B = compare(o, b), out: string[] = []; let at = 0, i = 0, j = 0;
  while (i < A.length || j < B.length) {
    const x = A[i], y = B[j];
    if (x && y && x.a0 === y.a0 && x.a1 === y.a1 && a.slice(x.b0, x.b1).join("\n") === b.slice(y.b0, y.b1).join("\n") && x.b1 - x.b0 === y.b1 - y.b0) { out.push(...o.slice(at, x.a0), ...a.slice(x.b0, x.b1)); at = x.a1; i++; j++; continue; }
    // Changes that touch are not safe to combine: nobody knows which comes first.
    if (x && y && x.a0 <= y.a1 && y.a0 <= x.a1) return null;
    const mineFirst = !y || (x && x.a0 < y.a0), h = mineFirst ? x : y;
    out.push(...o.slice(at, h.a0), ...(mineFirst ? a : b).slice(h.b0, h.b1)); at = h.a1; if (mineFirst) i++; else j++;
  }
  return [...out, ...o.slice(at)].join("\n");
}
