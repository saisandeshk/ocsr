// Reads what callgrind has counted. Its files are made to be short: a name is written once and has a number from then on, a line
// is said as its distance from the last one, and zeros at the end of a row are left out.
import { none, plus, type Cache, type Call, type Cost, type Fn, type Sum } from "../../../shared/cost.ts";

type Row = {
  name: string;
  file: string;
  line: number;
  /** Where a call of it leads. The first line that cost something may be another one's, put into it by the compiler. */
  begins?: number;
  self: Sum;
  calls: Map<string, Call>;
};
const cache = (text: string, name: string): Cache | undefined => {
  const m = new RegExp(`^desc: ${name} cache: +(\\d+) B, (\\d+) B, (\\d+)-way`, "m").exec(text);
  return m ? { size: Number(m[1]), line: Number(m[2]), ways: Number(m[3]) } : undefined;
};

/** `own`: a file's path in the workspace, or null when it is somebody else's. */
export function parse(text: string, own: (file: string) => string | null): Omit<Cost, "id" | "path" | "lang" | "kind"> {
  const events = /^events: (.+)$/m.exec(text)?.[1].trim().split(/\s+/) ?? [];
  // Which of its columns go into which of ours.
  const into = events.map(
    (e) => ({ Ir: 0, Dr: 1, Dw: 1, D1mr: 2, D1mw: 2, DLmr: 3, DLmw: 3, Bc: 4, Bi: 4, Bcm: 5, Bim: 5 })[e] ?? -1,
  );
  const sum = (cells: string[], from: number): Sum => {
    const out = none();
    for (let i = from; i < cells.length; i++) {
      const k = into[i - from];
      if (k >= 0) out[k] += Number(cells[i]);
    }
    return out;
  };
  const names = { file: new Map<string, string>(), fn: new Map<string, string>() };
  /** "(12) name" says what 12 is from now on; "(12)" is that name. */
  const named = (all: Map<string, string>, s: string) => {
    const m = /^\((\d+)\)(?: (.*))?$/.exec(s);
    if (!m) return s;
    if (m[2] !== undefined) all.set(m[1], m[2]);
    return all.get(m[1]) ?? "";
  };
  const rows = new Map<string, Row>();
  const lines = new Map<string, Map<number, Sum>>();
  const paths = new Map<string, string | null>();
  const path = (file: string) => {
    let p = paths.get(file);
    if (p === undefined) paths.set(file, (p = file && file !== "???" ? own(file) : null));
    return p;
  };
  const row = (name: string, file: string) => {
    const key = `${file}\0${name}`;
    let r = rows.get(key);
    if (!r) rows.set(key, (r = { name, file, line: Infinity, self: none(), calls: new Map() }));
    return r;
  };
  const total = none();
  const outside = none();
  let file = "";
  let at = 0;
  let fn: Row | undefined;
  let callee = { file: "", name: "" };
  let calling: { count: number; begins: number } | null = null;
  const place = (s = "*") => (s === "*" ? at : s[0] === "+" || s[0] === "-" ? at + Number(s) : Number(s));
  for (const l of text.split("\n")) {
    const c = l.charCodeAt(0);
    if (!l) continue;
    if ((c >= 48 && c <= 57) || c === 43 || c === 45 || c === 42) {
      const cells = l.split(" ");
      const line = (at = place(cells[0]));
      const s = sum(cells, 1);
      if (!fn) continue;
      if (calling) {
        const to = `${callee.file}\0${callee.name}`;
        const key = `${to}\0${line}`;
        const known = fn.calls.get(key);
        if (known) {
          known.count += calling.count;
          plus(known.all, s);
        } else fn.calls.set(key, { from: 0, to: 0, line, count: calling.count, all: s });
        const other = row(callee.name, callee.file);
        other.begins ||= calling.begins;
        // The next call is into this file again, if it does not say otherwise.
        callee = { file: "", name: "" };
        calling = null;
        continue;
      }
      plus(total, s);
      plus(fn.self, s);
      if (file === fn.file) fn.line = Math.min(fn.line, line || Infinity);
      const p = path(file);
      if (p === null || !line) plus(outside, s);
      else {
        let f = lines.get(p);
        if (!f) lines.set(p, (f = new Map()));
        const old = f.get(line);
        if (old) plus(old, s);
        else f.set(line, s);
      }
      continue;
    }
    const eq = l.indexOf("=");
    if (eq < 1 || eq > 5) continue;
    const key = l.slice(0, eq);
    const value = l.slice(eq + 1);
    if (key === "fl") file = named(names.file, value);
    else if (key === "fi" || key === "fe") file = named(names.file, value);
    else if (key === "fn") {
      fn = row(named(names.fn, value), file);
      callee = { file: "", name: "" };
    } else if (key === "cfi" || key === "cfl") callee.file = named(names.file, value);
    else if (key === "cfn") callee.name = named(names.fn, value);
    else if (key === "calls") {
      const [count, to] = value.trim().split(" ");
      calling = { count: Number(count), begins: place(to) };
      // Without a file of its own, the function that is called is in this one.
      callee = { ...callee, file: callee.file || file };
    }
  }

  /* ── Functions, the reader's own and the others that matter ── */
  const all = [...rows.entries()].map(([key, r]) => {
    const inner = none();
    for (const [to, c] of r.calls) if (!to.startsWith(key + "\0")) plus(inner, c.all); // what it asks of itself is its own work
    const whole = plus([...r.self], inner).map((n, i) => Math.min(n, total[i]));
    return { key, r, path: path(r.file), whole };
  });
  const kept = all.filter((x) => x.path !== null && (x.whole[0] || x.r.calls.size));
  const others = all
    .filter((x) => x.path === null)
    .sort((a, b) => b.r.self[0] - a.r.self[0])
    .slice(0, 40)
    .filter((x) => x.r.self[0] * 500 > total[0]);
  const index = new Map([...kept, ...others].map((x, i) => [x.key, i]));
  const calls: Call[] = [];
  const count = new Map<number, number>();
  for (const { key, r } of all)
    for (const [to, c] of r.calls) {
      const [from, at] = [index.get(key), index.get(to.slice(0, to.lastIndexOf("\0")))];
      if (at !== undefined) count.set(at, (count.get(at) ?? 0) + c.count);
      if (from !== undefined && at !== undefined) calls.push({ ...c, from, to: at });
    }
  const fns = [...kept, ...others].map(({ r, path, whole }, i): Fn => ({
    name: r.name,
    ...(path !== null ? { path, line: r.begins || (Number.isFinite(r.line) ? r.line : undefined) } : {}),
    self: r.self,
    all: whole,
    calls: count.get(i) ?? 0,
  }));
  return {
    near: cache(text, "D1"),
    far: cache(text, "LL"),
    total,
    outside,
    files: Object.fromEntries([...lines].map(([p, f]) => [p, [...f].sort((a, b) => a[0] - b[0])])),
    fns,
    calls,
  };
}
