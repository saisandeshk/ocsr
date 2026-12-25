// How a run is drawn: every call is a row, in the order in which they began, and every process or thread a lane beside the rows,
// from its birth to its end. What waited stands as a bar as long as other things went on, and lines lead from one lane to another:
// where a process was started, and where one gave another what it had been waiting for.
import { cause, kinds, type Call, type Fold, type Gap, type Kind } from "../../../../shared/kernel.ts";
import { plain, tell } from "./say.ts";
import type { Story } from "./story.ts";

export type Row =
  | { key: number; c: Call; /** Shown because a fold was opened, or the library's own calls too. */ faint?: boolean }
  | { key: string; fold: Fold; c?: undefined; open: boolean }
  | { key: string; gap: Gap; c?: undefined };
export type Want = {
  kind?: Kind | "all";
  search?: string;
  /** Also what is folded away: where a search finds nothing else. */ deep?: true;
  /** Only this process. */ pid?: number | null;
  /** The library's own calls too. */ house?: boolean;
  open?: ReadonlySet<number>;
};
const kindsOf = new WeakMap<Call, Set<Kind>>();
export const sorts = (c: Call) => {
  let k = kindsOf.get(c);
  if (!k) kindsOf.set(c, (k = kinds(c)));
  return k;
};
const texts = new WeakMap<Call, string>();
/** What a search looks through: the sentence, and the call as it is. */
function words(c: Call, w: Story) {
  let t = texts.get(c);
  if (t === undefined) {
    const spot = w.places[c.place ?? -1]?.[0];
    t = [
      plain(tell(c, w)),
      c.name,
      c.args.join(" "),
      spot ? `${spot[0]}:${spot[1]} ${spot[2]}` : "",
      w.name(c.pid, c.id),
      c.pid,
    ]
      .join(" ")
      .toLowerCase();
    texts.set(c, t);
  }
  return t;
}
export function rows(w: Story, want: Want): Row[] {
  const out: Row[] = [];
  const seen = new Set<number>();
  const search = want.search?.trim().toLowerCase();
  const all = !search && (want.kind ?? "all") === "all";
  let gap = all ? w.gap : undefined;
  for (const c of w.calls) {
    if (gap && c.id > gap.from) {
      out.push({ key: "gap", gap });
      gap = undefined;
    }
    if (want.pid && w.main(c.pid) !== want.pid) continue;
    if (c.fold !== undefined && !want.deep) {
      const f = w.folds.get(c.fold);
      if (!all || !f) continue;
      const open = !!want.open?.has(f.id);
      if (!seen.has(f.id)) out.push({ key: "f" + f.id, fold: f, open });
      seen.add(f.id);
      if (open) out.push({ key: c.id, c, faint: true });
      continue;
    }
    if (c.house && !want.house && !want.deep) continue;
    if (!all) {
      if (want.kind && want.kind !== "all" && !sorts(c).has(want.kind)) continue;
      if (search && !words(c, w).includes(search)) continue;
    }
    out.push(c.house || c.fold !== undefined ? { key: c.id, c, faint: true } : { key: c.id, c });
  }
  return out.length || !search || want.deep ? out : rows(w, { ...want, deep: true });
}
const id = (r: Row) => (r.c ? r.c.id : "fold" in r ? r.fold.first : r.gap.from);
/** The last row that began no later than a call. */
export function rowAt(list: Row[], call: number) {
  let a = 0;
  let b = list.length;
  while (a < b) {
    const m = (a + b) >> 1;
    if (id(list[m]) <= call) a = m + 1;
    else b = m;
  }
  return a - 1;
}

export type Lane = {
  pid: number;
  /** Which lane it is. */ x: number;
  from: number;
  to: number;
  /** It goes on below the last row. */ alive: boolean;
  /** The row and the lane it was started from. */ born?: { row: number; x: number };
};
/** From row to row: a wait in one lane. */
export type Bar = { x: number; from: number; to: number; pending: boolean };
/** The call in row `from` gave the one in row `to` something: the end of its wait, or what it came for later. */
export type Link = { from: number; to: number; x: number; tx: number; waited: boolean };
export type Drawing = { lanes: Lane[]; bars: Bar[]; links: Link[]; width: number; x: Int8Array };
/** More beside each other cannot be told apart. */
export const MOST = 10;

export function draw(list: Row[], w: Story): Drawing {
  const spans = new Map<number, Lane>();
  const pidOf = (r: Row) => (r.c ? r.c.pid : "fold" in r ? r.fold.pid : 0);
  list.forEach((r, i) => {
    const pid = pidOf(r);
    if (!pid) return;
    const l = spans.get(pid);
    if (l) l.to = i;
    else spans.set(pid, { pid, x: 0, from: i, to: i, alive: false });
  });
  const exact = (call: number | undefined) => {
    if (!call) return -1;
    const i = rowAt(list, call);
    return list[i]?.c?.id === call ? i : -1;
  };
  const over = !!w.run?.done;
  for (const l of spans.values()) {
    const p = w.procs.get(l.pid);
    const by = exact(p?.by);
    if (by >= 0 && by < l.from) l.from = by;
    if (!over && p?.last === undefined) {
      l.to = list.length - 1;
      l.alive = true;
    }
  }
  // The first free lane, from left to right. A parent is there before its children, so they stand to its right.
  const lanes = [...spans.values()].sort((a, b) => a.from - b.from || a.pid - b.pid);
  const until: number[] = [];
  for (const l of lanes) {
    const p = w.procs.get(l.pid);
    const by = exact(p?.by);
    const parent = by >= 0 && list[by].c ? spans.get(list[by].c.pid) : undefined;
    let x = until.findIndex((to) => to < l.from);
    if (x < 0) x = Math.min(until.length, MOST - 1);
    l.x = x;
    until[x] = Math.max(until[x] ?? -1, l.to);
    if (parent) l.born = { row: by, x: parent.x };
  }
  const x = new Int8Array(list.length).fill(-1);
  const bars: Bar[] = [];
  const links: Link[] = [];
  list.forEach((r, i) => {
    const l = spans.get(pidOf(r));
    if (!l) return;
    x[i] = l.x;
    const c = r.c;
    if (!c) return;
    // Under watch every call is a little late. Only what waits by its nature, or was very late, is a wait.
    const pending = c.took === undefined;
    if (
      !c.times &&
      c.name !== "end" &&
      c.name !== "signal" &&
      (cause(c) ? pending || c.took! >= 0.1 : pending || c.took! >= 8)
    ) {
      const to = pending ? list.length - 1 : c.until ? Math.max(i, rowAt(list, c.until)) : i;
      if (to > i || pending || c.took! >= 1) bars.push({ x: l.x, from: i, to, pending });
    }
    const from = exact(c.from);
    if (from >= 0 && list[from].c!.pid !== c.pid)
      links.push({
        from,
        to: i,
        x: x[from] >= 0 ? x[from] : spans.get(list[from].c!.pid)!.x,
        tx: l.x,
        waited: from > i,
      });
  });
  return { lanes, bars, links, width: Math.max(1, Math.min(MOST, until.length)), x };
}
/** How high a row is: what took long takes room, though not in proportion. */
export const HIGH = 26;
export function height(r: Row) {
  const c = r.c;
  if (!c || c.times || c.took === undefined || c.took < 10 || c.name === "end" || !cause(c)) return HIGH;
  return HIGH + Math.min(56, Math.round(14 * Math.log10(c.took)));
}
/** Where each row begins, and where the last one ends. */
export function tops(list: Row[]) {
  const y = new Float64Array(list.length + 1);
  for (let i = 0; i < list.length; i++) y[i + 1] = y[i] + height(list[i]);
  return y;
}
/** The row at a height. */
export function under(y: Float64Array, at: number) {
  let a = 0;
  let b = y.length - 1;
  while (a < b) {
    const m = (a + b + 1) >> 1;
    if (y[m] <= at) a = m;
    else b = m - 1;
  }
  return Math.min(a, y.length - 2);
}
