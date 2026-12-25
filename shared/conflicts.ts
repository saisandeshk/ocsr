// What git leaves in a file where two changes meet: both versions, one below the other, between marks.

/** Lines, counted from 0. `base` is where the older text begins, for those who have git show it. */
export type Conflict = { from: number; base: number | null; mid: number; to: number };
export type Keep = "first" | "second" | "both";

export function conflicts(lines: string[]): Conflict[] {
  const out: Conflict[] = [];
  let c: { from: number; base: number | null; mid: number | null } | null = null;
  lines.forEach((l, i) => {
    if (/^<{7}( |$)/.test(l)) c = { from: i, base: null, mid: null };
    else if (!c) return;
    else if (c.mid === null) {
      if (/^\|{7}( |$)/.test(l)) c.base = i;
      else if (/^={7}$/.test(l)) c.mid = i;
    } else if (/^>{7}( |$)/.test(l)) {
      out.push({ ...c, mid: c.mid, to: i });
      c = null;
    }
  });
  return out;
}
/** The lines that stand there once it is settled. */
export const kept = (lines: string[], c: Conflict, keep: Keep) => [
  ...(keep === "second" ? [] : lines.slice(c.from + 1, c.base ?? c.mid)),
  ...(keep === "first" ? [] : lines.slice(c.mid + 1, c.to)),
];
