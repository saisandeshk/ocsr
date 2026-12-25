// What the window knows of a run: it is told what is new, and keeps everything in the order in which it began. Besides the calls
// themselves it knows what every process had open at any moment, which is told from the changes.
import {
  items,
  field,
  result,
  sort,
  type Call,
  type Fold,
  type Gap,
  type News,
  type Open,
  type Proc,
  type Spot,
  type Sum,
  type Watched,
} from "../../../../shared/kernel.ts";

export type Table = Map<number, Open>;
const NOTHING: Sum = { calls: 0, failed: 0, ms: 0, waits: {} };

export class Story {
  run: Watched | null = null;
  calls: Call[] = [];
  procs = new Map<number, Proc>();
  folds = new Map<number, Fold>();
  places: Spot[][] = [];
  lines = new Map<string, Map<number, number>>();
  gap?: Gap;
  sum = NOTHING;
  /** The pipes the reader's program made, in their order. */
  private pipes = new Map<string, number>();
  /** Of each process the calls that changed what it has open. */
  private changes = new Map<number, Pick<Call, "id" | "fds">[]>();
  private tables = new Map<number, { upto: number; table: Table }>();
  private heaps = new Map<number, number>();
  private grown = new Map<number, number>();

  apply(n: News) {
    if (n.run) this.run = n.run;
    if (n.all) {
      this.calls = [];
      this.places = [];
      this.gap = undefined;
      for (const m of [this.procs, this.folds, this.lines, this.pipes, this.changes, this.heaps]) m.clear();
      this.grown.clear();
    }
    this.tables.clear();
    this.sum = n.sum;
    for (const p of n.procs) this.procs.set(p.pid, p);
    for (const f of n.folds) this.folds.set(f.id, f);
    n.places[1].forEach((p, i) => (this.places[n.places[0] + i] = p));
    for (const [path, line, calls] of n.lines) {
      let l = this.lines.get(path);
      if (!l) this.lines.set(path, (l = new Map()));
      l.set(line, calls);
    }
    const gone = new Set(n.gone);
    if (n.gap) {
      this.gap = n.gap;
      const { from, to, stay } = n.gap;
      this.calls = this.calls.filter((c) => c.id < from || c.id > to || stay.includes(c.id));
    }
    if (gone.size) this.calls = this.calls.filter((c) => !gone.has(c.id));
    for (const c of n.calls) this.put(c);
    // Whatever has gone is in here too. It is rare enough to begin again.
    if (gone.size || n.gap) {
      this.changes.clear();
      for (const c of this.calls) this.change(c);
      // What was left out counts as one change, after the last of its calls.
      for (const [pid, fds] of this.gap?.fds ?? []) this.change({ pid, id: this.gap!.to + 0.5, fds, house: true });
    }
  }
  private put(c: Call) {
    const all = this.calls;
    if (!all.length || all.at(-1)!.id < c.id) all.push(c);
    else {
      const i = this.at(c.id);
      all.splice(i, all[i]?.id === c.id ? 1 : 0, c);
    }
    this.change(c);
    const main = this.main(c.pid);
    if (c.name === "brk") {
      const to = result(c);
      const from = this.heaps.get(main);
      if (to && from && !this.grown.has(c.id)) this.grown.set(c.id, to - from);
      if (to) this.heaps.set(main, to);
    }
  }
  private change(c: Pick<Call, "id" | "pid" | "fds" | "house" | "fold">) {
    if (!c.fds) return;
    const main = this.main(c.pid);
    let l = this.changes.get(main);
    if (!l) this.changes.set(main, (l = []));
    const i = l.findLastIndex((x) => x.id <= c.id);
    l.splice(l[i]?.id === c.id ? i : i + 1, l[i]?.id === c.id ? 1 : 0, c);
    if (!c.house && c.fold === undefined)
      for (const [, o] of c.fds)
        if (o && sort(o.name) === "pipe" && !this.pipes.has(o.name)) this.pipes.set(o.name, this.pipes.size + 1);
  }

  /** Where a call stands, or would stand. */
  at(id: number) {
    let a = 0;
    let b = this.calls.length;
    while (a < b) {
      const m = (a + b) >> 1;
      if (this.calls[m].id < id) a = m + 1;
      else b = m;
    }
    return a;
  }
  call(id: number | undefined): Call | undefined {
    const c = id && this.calls[this.at(id)];
    return c && c.id === id ? c : undefined;
  }
  /** The process that a thread belongs to. */
  main = (pid: number) => this.procs.get(pid)?.of ?? pid;
  /** What a process was called when it made a call. */
  name(pid: number, id = Infinity) {
    const p = this.procs.get(this.main(pid));
    return p?.names.findLast(([from]) => from <= id)?.[1] ?? p?.names[0]?.[1] ?? "";
  }
  /** Threads are counted from the first that was started. */
  thread(pid: number) {
    const main = this.main(pid);
    let n = 1;
    for (const p of this.procs.values())
      if (p.pid === pid) break;
      else if (p.of === main) n++;
    return `thread ${n}`;
  }
  /** A process that still runs the program of its parent has no name of its own. Which child it is, or 0. */
  child(pid: number, id = Infinity) {
    const p = this.procs.get(pid);
    if (p?.parent === undefined || p.names.findLast(([from]) => from <= id && from > p.names[0][0])) return 0;
    let n = 1;
    for (const x of this.procs.values())
      if (x.pid === pid) break;
      else if (x.parent !== undefined && x.of === undefined) n++;
    return n;
  }
  /** The only pipe, or which one. */
  pipe(name: string) {
    const n = this.pipes.get(name);
    return n && this.pipes.size > 1 ? `pipe ${n}` : n ? "the pipe" : "a pipe";
  }
  /** By how much a `brk` moved the end of the heap. */
  growth = (c: Call) => this.grown.get(c.id);

  /** What a process had open just before a call, or with `after` when it had returned. */
  table(pid: number, id: number, after = false): Table {
    const main = this.main(pid);
    const list = this.changes.get(main) ?? [];
    const upto = list.findLastIndex((c) => (after ? c.id <= id : c.id < id));
    let known = this.tables.get(main);
    if (!known || known.upto > upto) {
      const p = this.procs.get(main);
      const table: Table =
        p?.parent !== undefined && p.by
          ? new Map(this.table(p.parent, p.by))
          : new Map([0, 1, 2].map((n) => [n, { name: p?.given?.[n] ?? "", by: 0, end: n ? "w" : "r" }]));
      this.tables.set(main, (known = { upto: -1, table }));
    }
    // Mostly one goes from call to call, so the last table is where the next one begins.
    if (known.upto < upto) {
      const table = new Map(known.table);
      for (const c of list.slice(known.upto + 1, upto + 1))
        for (const [n, open] of c.fds!) open ? table.set(n, open) : table.delete(n);
      this.tables.set(main, (known = { upto, table }));
    }
    return known.table;
  }
  /** Who could still write into a pipe at a moment, and with which descriptor. */
  writers(pipe: string, id: number) {
    const out: { pid: number; fd: number }[] = [];
    for (const p of this.procs.values()) {
      if (p.of !== undefined || p.first > id || (p.last && p.last <= id)) continue;
      for (const [fd, o] of this.table(p.pid, id, true))
        if (o.name === pipe && o.end === "w") out.push({ pid: p.pid, fd });
    }
    return out;
  }
  /** What a process left open that it had opened itself. */
  left(c: Call) {
    const main = this.main(c.pid);
    return [...this.table(c.pid, c.id)].filter(([n, o]) => {
      const by = this.call(o.by);
      return n > 2 && by && !by.house && by.fold === undefined && this.main(by.pid) === main;
    });
  }
}
