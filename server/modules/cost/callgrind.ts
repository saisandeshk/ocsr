// Reads what callgrind has counted, instruction by instruction, and gives each one to the line that is to blame for it. The files
// are made to be short: a name is written once and has a number from then on, a place is said as its distance from the last one,
// and zeros at the end of a row are left out.
import { bare, none, plain, plus, type Cache, type Call, type Cost, type Fn, type Sum } from "../../../shared/cost.ts";
import type { Spot } from "./spots.ts";

/** `file` is that of its first instruction, which may be one that was put into it from elsewhere. */
type Fun = {
  name: string;
  object: string;
  file: string;
  /** Where a call of it leads. */ entry: number;
  begins: number;
};
/** One instruction, or a line where the instructions are not known. With `to`, what a call from there has cost. */
type Cell = { fn: Fun; object: string; at: number; file: string; line: number; sum: Sum; to?: Fun; count: number };
export type Raw = { near?: Cache; far?: Cache; cells: Cell[] };

const cache = (text: string, name: string): Cache | undefined => {
  const m = new RegExp(`^desc: ${name} cache: +(\\d+) B, (\\d+) B, (\\d+)-way`, "m").exec(text);
  return m ? { size: Number(m[1]), line: Number(m[2]), ways: Number(m[3]) } : undefined;
};
export function read(text: string): Raw {
  const events = /^events: (.+)$/m.exec(text)?.[1].trim().split(/\s+/) ?? [];
  /** Lines alone, or an instruction and its line. */
  const columns = /^positions: (.+)$/m.exec(text)?.[1].trim().split(/\s+/).length ?? 1;
  // Which of its columns go into which of ours.
  const into = events.map(
    (e) => ({ Ir: 0, Dr: 1, Dw: 1, D1mr: 2, D1mw: 2, DLmr: 3, DLmw: 3, Bc: 4, Bi: 4, Bcm: 5, Bim: 5 })[e] ?? -1,
  );
  const sums = (cells: string[]): Sum => {
    const out = none();
    for (let i = columns; i < cells.length; i++) {
      const k = into[i - columns];
      if (k >= 0) out[k] += Number(cells[i]);
    }
    return out;
  };
  const names = { file: new Map<string, string>(), fn: new Map<string, string>(), object: new Map<string, string>() };
  /** "(12) name" says what 12 is from now on; "(12)" is that name. */
  const named = (all: Map<string, string>, s: string) => {
    const m = /^\((\d+)\)(?: (.*))?$/.exec(s);
    if (!m) return s;
    if (m[2] !== undefined) all.set(m[1], m[2]);
    return all.get(m[1]) ?? "";
  };
  const funs = new Map<string, Fun>();
  const fun = (name: string, file: string, object: string) => {
    const key = `${object}\0${file}\0${name}`;
    let f = funs.get(key);
    if (!f) funs.set(key, (f = { name, object, file, entry: 0, begins: 0 }));
    return f;
  };
  const cells: Cell[] = [];
  let [object, file] = ["", ""];
  let [at, line] = [0, 0];
  let fn: Fun | undefined;
  const nobody = { object: "", file: "", name: "" };
  let callee = nobody;
  let calling: { count: number; entry: number; begins: number } | null = null;
  const place = (s: string, last: number) =>
    s === "*" ? last : s[0] === "+" || s[0] === "-" ? last + Number(s) : Number(s);
  /** The columns that say where: the instruction, when there is one, and the line. */
  const where = (cells: string[]) => [
    columns > 1 ? place(cells[0] ?? "*", at) : 0,
    place(cells[columns - 1] ?? "*", line),
  ];
  for (const l of text.split("\n")) {
    const c = l.charCodeAt(0);
    if (!l) continue;
    if ((c >= 48 && c <= 57) || c === 43 || c === 45 || c === 42) {
      const parts = l.trimEnd().split(" ");
      [at, line] = where(parts);
      if (!fn) continue;
      const cell: Cell = { fn, object, at, file, line, sum: sums(parts), count: 0 };
      if (calling) {
        // Without a file or a program of its own, the function that is called is in this one.
        cell.to = fun(callee.name, callee.file || file, callee.object || object);
        cell.to.entry ||= calling.entry;
        cell.to.begins ||= calling.begins;
        cell.count = calling.count;
        callee = nobody;
        calling = null;
      }
      cells.push(cell);
      continue;
    }
    const eq = l.indexOf("=");
    if (eq < 1 || eq > 5) continue;
    const key = l.slice(0, eq);
    const value = l.slice(eq + 1);
    if (key === "ob") object = named(names.object, value);
    else if (key === "cob") callee = { ...callee, object: named(names.object, value) };
    else if (key === "fl" || key === "fi" || key === "fe") file = named(names.file, value);
    else if (key === "fn") {
      fn = fun(named(names.fn, value), file, object);
      callee = nobody;
    } else if (key === "cfi" || key === "cfl") callee = { ...callee, file: named(names.file, value) };
    else if (key === "cfn") callee = { ...callee, name: named(names.fn, value) };
    else if (key === "calls") {
      const [count, ...to] = value.trim().split(" ");
      const [entry, begins] = where(to);
      calling = { count: Number(count), entry, begins };
    }
  }
  return { near: cache(text, "D1"), far: cache(text, "LL"), cells };
}

type Row = {
  name: string;
  path: string | null;
  /** Where calls of it lead, and the first of its lines that cost something. */ begins: number;
  first: number;
  self: Sum;
  all: Sum;
  calls: number;
  /** The functions the compiler has put it into. */ into: Set<string>;
};
type Frame = { row: Row; path: string | null; line: number };

/** `own`: a file's path in the workspace, or null when it is somebody else's. `behind`: what stands behind the instructions of
 *  the program itself, where that is known, and the names it has for them. */
export function place(
  raw: Raw,
  own: (file: string) => string | null,
  behind: { object: string; spots: Map<number, Spot[]>; name?(at: number): string } = { object: "", spots: new Map() },
): Omit<Cost, "id" | "path" | "lang" | "kind"> {
  const paths = new Map<string, string | null>();
  const path = (file: string) => {
    let p = paths.get(file);
    if (p === undefined) paths.set(file, (p = file && file !== "???" ? own(file) : null));
    return p;
  };
  const rows = new Map<string, Row>();
  // A compiler makes variants of a function, for one of its callers or for its rare half. They are one function to the reader.
  const row = (name: string, file: string) => {
    const p = path(file);
    const key = `${p ?? file}\0${bare(name)}`;
    let r = rows.get(key);
    if (!r)
      rows.set(
        key,
        (r = {
          name: bare(name),
          path: p,
          begins: 0,
          first: Infinity,
          self: none(),
          all: none(),
          calls: 0,
          into: new Set(),
        }),
      );
    return r;
  };
  const behindOf = (object: string, at: number) => (object === behind.object ? behind.spots.get(at) : undefined);
  // Where a function is at home, any of its instructions can tell.
  const homes = new Map<Fun, string>();
  for (const c of raw.cells) {
    const last = !homes.has(c.fn) && behindOf(c.object, c.at)?.at(-1);
    if (last) homes.set(c.fn, last.file);
  }
  const known = new Map<Fun, Row>();
  const rowOf = (f: Fun) => {
    let r = known.get(f);
    if (!r) {
      const home = homes.get(f) ?? f.file;
      // A label in assembly is not said to be a function. The counter knows it by its address.
      const name =
        /^0x/.test(f.name) && f.object === behind.object && path(home) !== null ? behind.name?.(Number(f.name)) : "";
      known.set(f, (r = row(name || f.name, home)));
      r.begins ||= behindOf(f.object, f.entry)?.at(-1)?.line ?? f.begins;
    }
    return r;
  };
  /** The lines that are to blame, the innermost first: that of the function that is really there comes last. */
  const frames = (c: Cell): Frame[] => {
    const real = rowOf(c.fn);
    const spots = behindOf(c.object, c.at);
    if (!spots) return [{ row: real, path: path(c.file), line: c.line }];
    return spots.map((s, i) => ({
      row: i === spots.length - 1 ? real : row(s.name, s.file),
      path: path(s.file),
      line: s.line,
    }));
  };

  const total = none();
  const outside = none();
  const lines = new Map<string, Map<number, Sum>>();
  const links = new Map<Row, Map<Row, Map<number, { count: number; all: Sum }>>>();
  const link = (from: Row, to: Row, line: number, count: number, sum: Sum) => {
    let a = links.get(from);
    if (!a) links.set(from, (a = new Map()));
    let b = a.get(to);
    if (!b) a.set(to, (b = new Map()));
    const x = b.get(line);
    if (!x) b.set(line, { count, all: [...sum] });
    else {
      x.count += count;
      plus(x.all, sum);
    }
  };
  for (const c of raw.cells) {
    const all = frames(c);
    // The reader's innermost line pays, also for what a library put there. Without one, it is the library's.
    const first = all.findIndex((f) => f.path !== null && f.line);
    const mine =
      first < 0 ? all.slice(-1) : all.slice(first).filter((f, i, l) => f.path !== null || i === l.length - 1);
    const who = mine[0];
    if (c.to) {
      const to = rowOf(c.to);
      to.calls += c.count;
      link(who.row, to, who.line, c.count, c.sum);
      // What a function asks of itself is its own work already.
      for (const r of new Set(mine.map((f) => f.row))) if (r !== to) plus(r.all, c.sum);
    } else {
      plus(total, c.sum);
      plus(who.row.self, c.sum);
      for (const r of new Set(mine.map((f) => f.row))) plus(r.all, c.sum);
      if (first < 0) plus(outside, c.sum);
      else {
        if (who.row.path === who.path) who.row.first = Math.min(who.row.first, who.line);
        let f = lines.get(who.path!);
        if (!f) lines.set(who.path!, (f = new Map()));
        const old = f.get(who.line);
        if (old) plus(old, c.sum);
        else f.set(who.line, [...c.sum]);
        // What the line has taken in from a library.
        if (first > 0) {
          link(who.row, all[first - 1].row, who.line, 0, c.sum);
          plus(all[first - 1].row.all, c.sum);
        }
      }
    }
    // What was put into each other: from the outer one to the inner one, without a call.
    for (let i = 1; i < mine.length; i++)
      if (mine[i].row !== mine[i - 1].row) {
        link(mine[i].row, mine[i - 1].row, mine[i].line, 0, c.sum);
        mine[i - 1].row.into.add(plain(mine[i].row.name));
      }
  }
  /** A call into a library goes over a step without a name, which only leads on. */
  const through = (r: Row): Row => {
    const on = /^0x/.test(r.name) ? [...(links.get(r)?.keys() ?? [])] : [];
    return on.length === 1 && on[0] !== r ? on[0] : r;
  };

  /* ── The reader's functions, and the others that matter ── */
  const list = [...rows.values()];
  const kept = list.filter((r) => r.path !== null && (r.all[0] || r.calls));
  // Of the others those that cost something, and those a line of the reader's calls or has taken in.
  const asked = new Set(kept.flatMap((r) => [...(links.get(r)?.keys() ?? [])].map(through)));
  const others = list
    .filter((r) => r.path === null && (r.self[0] * 500 > total[0] || (asked.has(r) && r.all[0] * 500 > total[0])))
    .sort((a, b) => b.self[0] - a.self[0])
    .slice(0, 60);
  const fns = [...kept, ...others];
  const index = new Map(fns.map((r, i) => [r, i]));
  const calls: Call[] = [];
  for (const [from, all] of links)
    for (const [to, at] of all)
      for (const [line, x] of at) {
        const [a, b] = [index.get(from), index.get(through(to))];
        if (a !== undefined && b !== undefined) calls.push({ from: a, to: b, line, ...x });
      }
  return {
    near: raw.near,
    far: raw.far,
    total,
    outside,
    files: Object.fromEntries([...lines].map(([p, f]) => [p, [...f].sort((a, b) => a[0] - b[0])])),
    fns: fns.map((r): Fn => {
      const line = r.begins || (Number.isFinite(r.first) ? r.first : 0);
      return {
        name: r.name,
        ...(r.path !== null ? { path: r.path, ...(line ? { line } : {}) } : {}),
        self: r.self,
        all: r.all.map((n, i) => Math.min(n, total[i])),
        calls: r.calls,
        ...(r.into.size ? { into: [...r.into] } : {}),
      };
    }),
    calls,
  };
}
