// Questions about the roadmap as a graph: what comes before, what is next, and the way to a goal.
import type { Atlas } from "../../../../shared/types";
import type { State } from "../../../../shared/progress";

const cached = <T>(make: (a: Atlas) => T) => {
  const seen = new WeakMap<Atlas, T>();
  return (a: Atlas) => {
    let v = seen.get(a);
    if (v === undefined) seen.set(a, (v = make(a)));
    return v;
  };
};

/** Everything a topic rests on, nearest or not. */
export function before(a: Atlas, id: string, out = new Set<string>()): Set<string> {
  for (const n of a.topics[id]?.needs ?? [])
    if (a.topics[n] && !out.has(n)) {
      out.add(n);
      before(a, n, out);
    }
  return out;
}
/** Everything that rests on a topic. */
export function after(a: Atlas, id: string, out = new Set<string>()): Set<string> {
  for (const n of a.topics[id]?.opens ?? [])
    if (a.topics[n] && !out.has(n)) {
      out.add(n);
      after(a, n, out);
    }
  return out;
}

/** How many topics must come first, along the longest chain. */
export const depths = cached((a) => {
  const d = new Map<string, number>();
  const walk = (id: string): number => {
    if (d.has(id)) return d.get(id)!;
    d.set(id, 0);
    const v = Math.max(-1, ...(a.topics[id]?.needs ?? []).filter((n) => a.topics[n]).map(walk)) + 1;
    d.set(id, v);
    return v;
  };
  Object.keys(a.topics).forEach(walk);
  return d;
});
/** One reading order for the whole map: by line, then by place on the line. */
export const ranks = cached((a) => {
  const r = new Map<string, number>();
  for (const p of a.paths) for (const t of p.topics) if (a.topics[t]?.paths[0] === p.id && !r.has(t)) r.set(t, r.size);
  for (const t of Object.keys(a.topics)) if (!r.has(t)) r.set(t, r.size);
  return r;
});

/** What is still between the reader and a goal (a topic, or a line's destination), in an order that can be followed. It stays on a line as long as it can. */
export function way(a: Atlas, goal: string, known: (id: string) => boolean): string[] {
  const line = a.paths.find((p) => p.id === goal);
  const ends = line ? line.topics.filter((t) => a.topics[t]) : a.topics[goal] ? [goal] : [];
  const need = new Set<string>();
  const visit = (id: string) => {
    if (need.has(id) || (known(id) && !(ends.length === 1 && id === goal))) return;
    need.add(id);
    a.topics[id].needs.forEach((n) => a.topics[n] && visit(n));
  };
  ends.forEach(visit);
  const rank = ranks(a);
  const out: string[] = [];
  const left = new Set(need);
  let on = "";
  while (left.size) {
    let ready = [...left].filter((id) => !a.topics[id].needs.some((n) => left.has(n)));
    if (!ready.length) ready = [...left];
    const pick = ready.sort(
      (x, y) =>
        Number(a.topics[y].paths[0] === on) - Number(a.topics[x].paths[0] === on) || rank.get(x)! - rank.get(y)!,
    )[0];
    out.push(pick);
    left.delete(pick);
    on = a.topics[pick].paths[0];
  }
  return out;
}

/** The new stations of a line in the order to take them: from one on, or from the furthest you have been, and around; those whose needs you have at least begun come first. */
export function onward(a: Atlas, line: string, state: (id: string) => State, from?: string): string[] {
  const ids = (a.paths.find((p) => p.id === line)?.topics ?? []).filter((t) => a.topics[t]);
  const at = from && ids.includes(from) ? ids.indexOf(from) : ids.findLastIndex((t) => state(t) !== "new");
  const left = [...ids.slice(at + 1), ...ids.slice(0, at + 1)].filter((t) => t !== from && state(t) === "new");
  const ready = (t: string) => a.topics[t].needs.every((n) => state(n) !== "new");
  return [...left.filter(ready), ...left.filter((t) => !ready(t))];
}
