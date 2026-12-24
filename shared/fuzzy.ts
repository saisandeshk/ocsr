// Fuzzy matching of names: every letter in order, best where words begin and where letters follow each other.
export type Fit = { score: number; marks: number[] };
const sep = /[\s/\\_.\-:]/;

function one(q: string, text: string, low: string): Fit | null {
  let j = 0;
  for (const c of q) {
    j = low.indexOf(c, j);
    if (j < 0) return null;
    j++;
  }
  // The best way to end letter i of the question at place j of the text, and where the letter before it stood.
  const n = text.length;
  const m = q.length;
  if (n > 400) return { score: 1, marks: [] };
  let before = new Float64Array(n).fill(0);
  const from = new Int16Array(n * m).fill(-1);
  for (let i = 0; i < m; i++) {
    const now = new Float64Array(n).fill(-Infinity);
    let best = i ? -Infinity : 0;
    let where = -1;
    for (let j = i; j < n; j++) {
      // `best` is the best earlier end; every letter skipped since makes it a little worse.
      if (i && j) {
        best -= 0.15;
        if (before[j - 1] > best) {
          best = before[j - 1];
          where = j - 1;
        }
      }
      if (low[j] !== q[i] || best === -Infinity) continue;
      const p = text[j - 1];
      const start = !j || sep.test(p);
      const hump = !start && /[a-z0-9]/.test(p) && /[A-Z]/.test(text[j]);
      const score = 1 + (start ? 8 : hump ? 6 : 0);
      const follow = i && j ? before[j - 1] + score + 5 : -Infinity;
      const jump = best + score;
      if (follow >= jump) {
        now[j] = follow;
        from[i * n + j] = j - 1;
      } else {
        now[j] = jump;
        from[i * n + j] = where;
      }
    }
    before = now;
  }
  let end = -1;
  for (let j = 0; j < n; j++) if (before[j] > -Infinity && (end < 0 || before[j] > before[end])) end = j;
  if (end < 0) return null;
  const marks: number[] = [];
  for (let i = m - 1, j = end; i >= 0; i--) {
    marks.unshift(j);
    j = from[i * n + j];
  }
  return { score: before[end], marks };
}
/** Several words may match in any order. Shorter texts win ties. */
export function fuzzy(q: string, text: string): Fit | null {
  const low = text.toLowerCase();
  const marks = new Set<number>();
  let score = 0;
  if (low.length !== text.length) return low.includes(q.toLowerCase()) ? { score: 1, marks: [] } : null;
  for (const w of q.toLowerCase().split(/\s+/).filter(Boolean)) {
    const f = one(w, text, low);
    if (!f) return null;
    score += f.score;
    f.marks.forEach((m) => marks.add(m));
  }
  return { score: score - text.length * 0.02, marks: [...marks].sort((a, b) => a - b) };
}
/** A path: a match in the file's own name counts for more than one spread over its folders. */
export function fuzzyPath(q: string, path: string): Fit | null {
  const cut = path.lastIndexOf("/") + 1;
  const name = path.slice(cut);
  if (!q.includes("/")) {
    const f = fuzzy(q, name);
    if (f)
      return {
        score: f.score + 12 + (name.toLowerCase().startsWith(q.toLowerCase()) ? 10 : 0),
        marks: f.marks.map((m) => m + cut),
      };
  }
  return fuzzy(q, path);
}
