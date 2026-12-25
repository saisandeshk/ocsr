// Back and forward for one site. The browser keeps a single history for the whole window, so "back" there could move
// another page, or the app itself. This keeps a list for each site and works out where each arrival belongs in it.
import type { Place } from "../../../../shared/helper";
/** `seq` orders arrivals across all sites; `key` is the browser's name for the entry, unknown once another page took its place. */
export type Step = { url: string; key: string; seq: number; at?: Place };
export type Trail = {
  steps: Step[];
  i: number;
  /** Set while we are on our way to a step by ourselves. */ want: number;
};
export const start = (): Trail => ({ steps: [], i: -1, want: -1 });

export function arrive(t: Trail, e: { url: string; key: string; nav: string }, seq: number): Trail {
  const { steps, i, want } = t;
  const fresh: Step = { url: e.url, key: e.key, seq };
  if (i < 0) return { steps: [fresh], i: 0, want: -1 };
  if (want >= 0 && e.nav !== "push") {
    // Reached by loading its address again, the step now sits in the entry of the one we left.
    return {
      steps: steps.map((s, n) =>
        n === want ? { ...s, url: e.url, key: e.key } : s.key === e.key ? { ...s, key: "" } : s,
      ),
      i: want,
      want: -1,
    };
  }
  if (e.nav === "push") return { steps: [...steps.slice(0, i + 1), fresh], i: i + 1, want: -1 };
  const known = e.nav === "traverse" ? steps.findIndex((s) => s.key === e.key) : i;
  const n = known < 0 ? i : known;
  return { steps: steps.map((s, k) => (k === n ? { ...s, url: e.url, key: e.key } : s)), i: n, want: -1 };
}
const origin = (s: Step) => URL.parse(s.url)?.origin;
/** Whether the browser may walk to a step itself: it still knows the entry, the way there never leaves the site (a page is shown
    no entries beyond that), and no other site has moved since, which would be pulled back too. */
export const walkable = (t: Trail, to: number, others: Trail[]) =>
  !!t.steps[to]?.key &&
  t.steps.slice(Math.min(t.i, to), Math.max(t.i, to) + 1).every((s) => origin(s) === origin(t.steps[t.i])) &&
  !others.some((o) => o.steps.slice(1).some((s) => s.seq > Math.min(t.steps[t.i].seq, t.steps[to].seq)));
