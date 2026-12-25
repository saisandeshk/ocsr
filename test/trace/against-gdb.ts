// Holds the time machine against gdb: records a program, runs the same binary under gdb with the same surroundings, stops
// at the same places, and compares every variable of every frame, the globals and the heap. Run by hand:
//
//   node test/trace/against-gdb.ts [--flags "-O1"] [--limit 1500] [--only word] [--show 40] [--exact] FILE|FOLDER…
//   node test/trace/against-gdb.ts --lessons programs.json      [{ source, attrs: { file, args, stdin, cflags }, files }]
//   node test/trace/against-gdb.ts --exercises                  the references under content/tests, also test by test
//
// `--exact` keeps the flags that the time machine leaves out, such as -O2.
//
// Under gdb, memory that nobody has written holds a byte of its own (poison.c, against_gdb.py). So it is also known
// whether the program has stored a value, and both mistakes show: "unknown" for a value that is there, and a value for
// a place that nobody has written. What is compared are bare fields: the library's containers are taken apart. How they
// are shown, a vector as a list and a map as pairs, is held against the printers that come with the library.
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { basename, dirname, extname, join, relative, resolve } from "node:path";
import type { Type } from "../../shared/trace/program.ts";
import type { Value } from "../../shared/trace/timeline.ts";
import { record, tested } from "../lib/record.ts";
import { scratch as folder } from "../lib/scratch.ts";
const { recorderTools } = await import("../../server/modules/trace/native.ts");
const { launch } = await import("../../server/modules/run/guard.ts");

type Leaf = [path: string, at: number, size: number, bit: number, bits: number, kind: string, names: Record<string, string> | null];
type Var = [name: string, at: number | null, content: number, line: number, param: number, hidden: number, shown: string[] | null];
type Stop = { pc: number; sp: number; frames: [low: number, line: number, inlined: number, vars: Var[]][]; globals: [string, number | null, number][]; memory: string[] };
/** `kind`: what is wrong. The rest says where, and what each of the two shows. */
export type Difference = { kind: string; where: string; what: string; here: string; there: string; times: number };
/** `views`: containers of the library, compared as they are shown. `varies`: values that differ from run to run by themselves, such as the time. */
export type Report = { name: string; stops: number; values: number; views: number; varies: number; problem?: string; differences: Difference[]; ms: number };

const here = import.meta.dirname;
const scratch = folder("ocsr-gdb");
process.on("exit", () => rmSync(scratch, { recursive: true, force: true }));
const poison = join(scratch, "poison.so");
execFileSync("gcc", ["-O2", "-fPIC", "-shared", "-w", join(here, "poison.c"), "-o", poison]);

/** Rust's own printers for gdb, which its compiler brings along. */
const printers = (() => { try { return join(execFileSync("rustc", ["--print", "sysroot"], { encoding: "utf8" }).trim(), "lib/rustlib/etc"); } catch { return ""; } })();

async function underGdb(job: object, cwd: string, stdin: string, env: Record<string, string>) {
  // The surroundings the recorder gives a program, so that its stack begins at the same place.
  const l = await launch("", [], { dir: cwd, env });
  l.report();
  const { OCSR_WHERE: _, OCSR_DIR: __, ...same } = l.env;
  const dir = mkdtempSync(join(scratch, "job-"));
  const out = join(dir, "out");
  writeFileSync(join(dir, "job.json"), JSON.stringify({ ...job, out }));
  const p = spawn("gdb", ["-nx", "-batch", ...(printers ? ["--directory=" + printers, "-iex", "add-auto-load-safe-path " + printers] : []), "-x", join(here, "against_gdb.py")], {
    cwd, detached: true, stdio: ["pipe", "ignore", "pipe"], env: { ...same, PYTHONPATH: printers, OCSR_JOB: join(dir, "job.json") },
  });
  p.stdin.on("error", () => {});
  p.stdin.end(stdin);
  let said = "";
  p.stderr.on("data", (d) => (said = said.length > 1500 ? said : said + d));
  // The program is in a group of its own, and what it has started may outlive it.
  const end = () => { for (const pid of [p.pid!, Number(/^\["i",(\d+)\]/m.exec(existsSync(out) ? readFileSync(out, "utf8").slice(0, 100) : "")?.[1])]) try { process.kill(-pid, "SIGKILL"); } catch {} };
  const late = setTimeout(end, 120_000);
  await new Promise((done) => p.on("exit", done));
  clearTimeout(late);
  end();
  const types: Leaf[][] = [];
  // A large array is written down anew with every change: as many of those as there are would not fit in memory at once.
  const contents: string[] = [];
  let last: [number, { type: number; values: string[] }] | undefined;
  const content = (i: number) => {
    if (last?.[0] !== i) {
      const [, , type, values] = JSON.parse(contents[i]);
      last = [i, { type, values }];
    }
    return last![1];
  };
  const stops: Stop[] = [];
  let why = "gdb was stopped";
  for (const line of existsSync(out) ? readFileSync(out, "utf8").split("\n") : []) {
    const v = /^\["v",\s*(\d+)/.exec(line);
    if (v) { contents[+v[1]] = line; continue; }
    let r;
    try { r = JSON.parse(line); } catch { continue; }
    if (r[0] === "t") types[r[1]] = r[2];
    else if (r[0] === "s") stops.push({ pc: r[1], frames: r[2], globals: r[3], sp: r[4], memory: [] });
    else if (r[0] === "m") stops.at(-1)!.memory = r[1];
    else if (r[0] === "e") why = r[1];
  }
  rmSync(dir, { recursive: true, force: true });
  return { types, content, stops, why: stops.length ? why : why + " " + said };
}

/** The numbers of a long double in two notations, to 18 digits. */
const digits = (s: string) => {
  const m = /^(-?)(\d*)\.?(\d*)(?:e([-+]?\d+))?$/i.exec(s.trim());
  if (!m) return s.trim();
  const all = m[2] + m[3];
  const lead = all.length - all.replace(/^0+/, "").length;
  if (lead === all.length) return m[1] + "0";
  const power = Number(m[4] ?? 0) + m[2].length - lead;
  const n = BigInt((all.slice(lead) + "0".repeat(24)).slice(0, 24));
  return { sign: m[1], power, n };
};
const near = (a: string, b: string) => {
  const x = digits(a);
  const y = digits(b);
  if (typeof x === "string" || typeof y === "string") return x === y;
  const apart = x.power === y.power ? x.n - y.n : x.power === y.power + 1 ? x.n * 10n - y.n : x.power + 1 === y.power ? x.n - y.n * 10n : 10n ** 24n;
  return x.sign === y.sign && apart <= 6_000_000n && apart >= -6_000_000n;
};

/** A value taken apart: what is simple in it, and the stretches of memory it does not show whole. */
function parts(v: Value, out: { v: Value; path: string }[], cut: [number, number][], cased: Set<string>, kinds: Value[] = [], path = "") {
  if (v.to && /&( const)?$/.test(v.type)) return void out.push({ v, path }); // another name for something: only where it leads is compared
  const [, at, size] = v.place.split("/");
  const lo = parseInt(at, 36);
  if (cased.has(v.type)) kinds.push(v);
  if (cased.has(v.type) || (v.items ? v.items.length < (v.total ?? 0) : v.kind === "none" || v.kind === "text" || v.kind === "array" || v.kind === "struct" || v.kind === "table")) cut.push([lo, lo + Number(size)]);
  if (v.items) for (const x of v.items) parts(x, out, cut, cased, kinds, `${path}.${x.name}`);
  else if (v.kind !== "text" && v.kind !== "array" && v.kind !== "struct" && !(cased.has(v.type) && v.num === undefined)) out.push({ v, path });
}
/** The simple parts of a value the way it is shown, in order. Nothing if a part of it is not known. */
function shownParts(t: any, v: Value, out: string[] = []): string[] | undefined {
  if (!v.set) return;
  if (v.items) {
    for (const x of v.items) if (!shownParts(t, x, out)) return;
  } else if (v.kind === "text") {
    try { out.push("s" + JSON.parse(v.text.replace(/…$/, ""))); } catch { return; }
  } else if (v.kind === "bool") out.push(v.text === "true" ? "i1" : "i0");
  else if (v.kind === "pointer") out.push("i" + BigInt(t.word(Number.parseInt(v.place.split("/")[1], 36))));
  else if (v.kind === "number" && v.num !== undefined && /\.|e|inf|nan/.test(String(v.text)) ) out.push("f" + v.num);
  else if (v.kind === "none") return out;
  else if (v.kind === "enum" && v.num === undefined) out.push("=" + v.text);
  else if (v.num !== undefined || v.kind === "number") out.push("i" + (v.num ?? v.text));
  else return;
  return out;
}
/** Whether two parts mean the same. */
const alike = (a: string, b: string) =>
  a === b || (a[0] !== "s" && b[0] !== "s" && (Number(a.slice(1).replace("inf", "Infinity")) === Number(b.slice(1).replace("inf", "Infinity")) || (/nan/i.test(a) && /nan/i.test(b))));
/** The first bit of a value's place, and how many it has. */
function bitsOf(v: Value): [number, number] {
  const [, at, size, , , bit, bits] = v.place.split("/");
  return bit === undefined ? [parseInt(at, 36) * 8, Number(size) * 8] : [parseInt(at, 36) * 8 + Number(bit), Number(bits)];
}

export async function against(name: string, files: Record<string, string>, o: { main?: string; args?: string[]; stdin?: string; flags?: string; options?: Record<string, any>; limit?: number; dir?: string; memory?: boolean; exact?: boolean; exe?: string; env?: Record<string, string>; /** It runs in a process that the test starts. */ child?: boolean } = {}): Promise<Report> {
  const from = performance.now();
  const limit = o.limit ?? 1500;
  const found = new Map<string, Difference>();
  const report = (stops: number, values: number, problem?: string): Report => ({ name, stops, values, views, varies, problem, differences: [...found.values()], ms: performance.now() - from });
  let varies = 0;
  let views = 0;
  const dir = o.dir ?? mkdtempSync(join(scratch, "program-"));
  let r;
  let again;
  const once = () => record(files, { main: o.main, args: o.args, stdin: o.stdin, dir, limit, exact: o.exact, exe: o.exe, options: { flags: o.flags, ...o.options }, env: { ...o.env, LD_PRELOAD: poison, OCSR_POISON: "0" }, most: 120_000 });
  try {
    r = await once();
    again = (await once()).t as any;
  } catch (e: any) {
    return report(0, 0, "not recorded: " + e.message + " " + String(e.output ?? "").replace(/\x1b\[[\d;]*[mK]/g, "").slice(0, 600));
  }
  const t = r.t as any;
  const types: Type[] = t.types;
  const bare = types.map((x) => (x.k === "struct" && x.view ? { ...x, view: undefined } : x));
  /** Of these only one case is shown, by its name. */
  const cased = new Set(types.filter((x) => x.k === "struct" && x.cases).map((x) => x.name));
  const bias: number = t.bias;
  const steps: number = t.length;
  if (!steps) return report(0, 0, "nothing was recorded " + r.problem);
  const points = r.program.points.at;
  const later: number[] = t.program.points.at.slice(points.length).filter((x: number | undefined) => x !== undefined);
  const bareState = (n: number) => {
    t.types = bare;
    const s = t.state(n);
    t.types = types;
    return s;
  };
  const ask = Array.from({ length: Math.min(steps, limit) }, (_, n): [number, number][] =>
    bareState(n).objects.filter((x: any) => x.where === "heap" && !x.freed && x.size).map((x: any) => [Number(x.address), Math.min(x.size, 4096)]));
  const elf = readFileSync(r.exe);
  const { shim } = await recorderTools();
  const g = await underGdb({
    child: !!o.child, exe: r.exe, args: (o.args ?? []).join(" "), limit, ask: o.memory === false ? [] : ask, entry: Number(elf.readBigUInt64LE(24)) + bias, files: r.program.files.map((f) => join(dir, f)),
    points: points.map((x) => x + bias), after: later.map((x) => x + bias),
    functions: r.program.functions.map((f) => [f.low + bias, f.high + bias, 4096 - Math.min(0, ...f.vars.filter((v) => v.loc.in === "frame").map((v) => v.loc.at))]),
    env: { ...r.env, LD_PRELOAD: `${poison}:${shim}`, OCSR_TRACE_PRELOAD: poison, OCSR_TRACE_LOG: "900", OCSR_POISON: "1" },
  }, dir, o.stdin ?? "", r.env);

  let values = 0;
  let stops = 0;
  const differ = (kind: string, n: number, frame: string, what: string, a: string, b: string) => {
    const where = `${frame} ${t.path(n)}`;
    const key = [kind, where, what.replace(/\d+/g, "#")].join("|");
    const old = found.get(key);
    if (old) old.times++;
    else found.set(key, { kind, where: `step ${n}, line ${t.line(n)}, ${where}`, what, here: a, there: b, times: 1 });
  };
  /** Whether a place holds something else each time the program runs. */
  const steady = (at: number, size: number) => !Buffer.compare(t.memory.read(at, size), again.memory.read(at, size));
  /** Compares one variable with what gdb holds at the same place. */
  const compare = (n: number, frame: string, v: Value, at: number | null, held: { type: number; values: string[] }) => {
    if (held.type < 0) return; // gdb does not know
    const mine: { v: Value; path: string }[] = [];
    const cut: [number, number][] = [];
    const kinds: Value[] = [];
    parts(v, mine, cut, cased, kinds);
    const base = at ?? bitsOf(v)[0] / 8;
    const all = new Map<string, { said: string; leaf: Leaf; met: boolean }[]>();
    g.types[held.type].forEach((leaf, i) => {
      const key = `${(base + leaf[1]) * 8 + leaf[3]}:${leaf[4] || leaf[2] * 8}`;
      const same = all.get(key) ?? [];
      if (!same.length) all.set(key, same);
      same.push({ said: held.values[i], leaf, met: false });
    });
    // Which case one of Rust's enums is in.
    for (const c of kinds) {
      const said = all.get(`${bitsOf(c).join(":")}`)?.find((s) => s.leaf[5] === "n" && !s.met);
      if (!said) continue;
      said.met = true;
      const [mark, size] = said.leaf[6] as any;
      if (said.said === "~" || t.memory.read(base + mark, size).every((b: number) => b === 0xff)) continue; // gdb takes the highest number for -1
      values++;
      const name = said.leaf[0].split("=").pop()!;
      if (c.set && (c.kind === "pointer" ? (c.to?.state === "null" ? "None" : "Some") !== name : !new RegExp(`(^|::)${name}\\b`).test(c.text))) differ("VALUE DIFFERS", n, frame, `${v.name} (${c.type})`, c.text, name);
    }
    for (const { v: x, path } of mine) {
      const [bit, bits] = bitsOf(x);
      const same = all.get(`${bit}:${bits}`);
      const what = `${v.name}${path} (${x.type})`;
      if (!same) {
        if (x.set && x.kind !== "none" && x.kind !== "enum" && bits) differ("gdb has no such part", n, frame, what, x.text, "");
        continue;
      }
      values++;
      const wrong = same.map((s) => { s.met = true; return unlike(x, bit / 8, s.said, s.leaf); });
      if (wrong.every(Boolean) && !steady(bit / 8, Math.ceil(bits / 8))) varies++;
      else if (wrong.every(Boolean)) differ(wrong[0]!, n, frame, what, x.set ? x.text : `? (${x.text})`, same[0].said);
    }
    for (const [key, same] of all) {
      const at = Number(key.split(":")[0]) / 8;
      const s = same.find((s) => !s.met && s.leaf[5] !== "n" && s.said[0] !== "~" && s.said !== "o" && s.said !== "!");
      if (s && !same.some((s) => s.met) && !cut.some(([lo, hi]) => at >= lo && at < hi)) differ("a part is missing here", n, frame, v.name + s.leaf[0], "", s.said);
    }
  };
  let sp = 0;
  let now = 0;
  const word = (said: string) => said.slice(1);
  /** What is wrong with a simple value, if anything is. */
  const unlike = (x: Value, at: number, said: string, leaf: Leaf): string | undefined => {
    if (said === "o" || said === "!") return;
    if (/^(_Float128|f128|__float128)$/.test(x.type)) return; // gdb's Python cannot say what one holds
    // An array of variable length is released before its function ends, and what it held is still there.
    if (said === "~") return x.set && !(at < sp && at > sp - 2 ** 24) ? "shown, but never written" : undefined;
    if (!x.set && t.zig && [...t.memory.read(at, leaf[2])].every((b) => b === 0xaa)) return; // what Zig writes for `undefined`
    if (!x.set) return t.written(at, leaf[2], 0, now) < 0 ? "unknown here, but written" : "unknown here, and written before it began";
    if (leaf[5] === "m") return Buffer.compare(t.memory.read(at, leaf[2]), Buffer.from(word(said), "hex")) ? "VALUE DIFFERS" : undefined;
    if (said[0] === "~") {
      const mine: Uint8Array = t.memory.read(at, leaf[2]);
      return Buffer.from(said.slice(1), "hex").every((b, i) => b === 0xa5 || b === mine[i]) ? undefined : "VALUE DIFFERS";
    }
    let same = true;
    if (x.text === "None" && !leaf[6]) return; // what marks an Option without anything is no value of its own
    if (said[0] === "x") return x.kind === "number" ? (word(said) === Buffer.from(t.memory.read(at, leaf[2])).toString("hex") ? undefined : "VALUE DIFFERS") : "not shown";
    if (said[0] === "i") {
      const n = BigInt(word(said));
      if (/&( const)?$/.test(x.type)) same = BigInt(t.word(at)) === n;
      else if (x.kind === "bool") same = x.text === (n ? "true" : "false");
      else if (x.kind === "char") same = BigInt(x.num!) === n || BigInt.asUintN(leaf[2] * 8, BigInt(x.num!)) === BigInt.asUintN(leaf[2] * 8, n);
      // A reference to a box is shown as what the box leads to.
      else if (x.kind === "pointer" || x.to) same = (x.text.startsWith("0x") && !/^&.*Box</.test(x.type) ? BigInt(x.text) : BigInt(t.word(at))) === n;
      else if (x.kind === "enum" && leaf[6]) {
        const called = leaf[6][word(said)]?.split("::").pop();
        same = called === undefined ? BigInt(x.num ?? x.text) === n : r.program.types.some((y) => y.k === "enum" && y.names.some((z) => z[0] === x.text.split("::").pop() && String(z[1]) === word(said)));
      }
      else if (x.kind === "number") same = x.text === word(said);
      else return "not shown";
    } else if (said[0] === "f") {
      const n = Number(word(said).replace("inf", "Infinity"));
      same = Object.is(Number(x.text.replace("inf", "Infinity")), n) || (leaf[2] < 8 && Object.is(x.num, n));
    } else if (said[0] === "L") same = near(x.text, word(said)) || (/nan/i.test(word(said)) && x.text === "nan") || word(said) === x.text;
    else if (said[0] === "c") {
      const [a, b, a2, b2] = [...x.text.matchAll(/([+-]?) ?([\d.]+(?:e[+-]?\d+)?|inf|nan)/g), ...word(said).matchAll(/([+-]?) ?([\d.]+(?:e[+-]?\d+)?|inf|nan)/g)].map((m) => (m[1] === "-" ? "-" : "") + m[2]);
      same = a2 !== undefined && (near(a, a2) || Math.fround(+a) === Math.fround(+a2)) && (near(b, b2) || Math.fround(+b) === Math.fround(+b2));
    } else return "not shown";
    return same ? undefined : "VALUE DIFFERS";
  };

  let n = 0;
  for (const stop of g.stops) {
    if (n >= ask.length) break;
    const point = t.pointOf.data[n];
    if (t.program.points.at[point] + bias !== stop.pc) {
      differ("other order", n, "", "", `0x${(t.program.points.at[point] ?? 0).toString(16)}`, `0x${(stop.pc - bias).toString(16)}`);
      break;
    }
    t.seek(n);
    again.seek(Math.min(n, again.length - 1));
    const s = bareState(n);
    now = n;
    sp = stop.sp;
    const quiet = !!t.program.points.quiet[point];
    stops++;
    // Inlined functions are part of the one they stand in.
    const frames: { low: number; line: number; vars: Var[] }[] = [];
    let open: { line: number; vars: Var[] } | undefined;
    for (const [low, line, inlined, vars] of stop.frames) {
      open ??= { line, vars: [] };
      open.vars.push(...vars);
      if (!inlined) { frames.push({ low, ...open }); open = undefined; }
    }
    const shown = s.gap ? s.frames.slice(0, 40) : s.frames;
    const count = Math.min(frames.length, shown.length);
    if (frames[0]?.vars.some((x) => x[6]) && !quiet) {
      const whole = t.state(n).frames[0];
      for (const x of frames[0].vars) {
        const v = x[6] && !x[5] && whole?.vars.find((y: Value) => y.name === x[0] && bitsOf(y)[0] / 8 === x[1]);
        const [leads, text] = x[6] ?? [];
        if (v && v.set && leads?.[0] === "p") {
          views++;
          const state = v.to?.state ?? "ok";
          const said = state === "null" ? "p0" : state === "gone" || state === "wild" ? "p-" : "p+";
          if (said !== leads && state !== "freed") differ("LEADS ELSEWHERE", n, whole.name, `${v.name} (${v.type})`, state, leads);
          const held = Buffer.from(text ?? "", "hex");
          const known = v.text.endsWith("…") ? held.toString().startsWith(JSON.parse(v.text.slice(0, -1))) : v.text === JSON.stringify(held.toString());
          if (text !== undefined && v.text.startsWith('"') && !held.includes(0xa5) && !known) differ("SHOWN DIFFERENTLY", n, whole.name, `${v.name} (${v.type})`, v.text, held.toString());
          continue;
        }
        const mine = v && shownParts(t, v);
        if (!mine) continue;
        views++;
        const cut = mine.length < x[6]!.length && JSON.stringify(v).includes('"total"');
        if ((!cut && mine.length !== x[6]!.length) || mine.some((y, i) => !alike(y, x[6]![i] ?? ""))) differ("SHOWN DIFFERENTLY", n, whole.name, `${v.name} (${v.type})`, v.text, x[6]!.join(" "));
      }
    }
    if (stop.frames.length < 12 && frames.length !== s.frames.length) differ("other frames", n, s.frames[0]?.name ?? "", "", s.frames.map((f: any) => f.name).join(" < "), String(frames.length));
    for (let i = 0; i < count; i++) {
      const f = shown[i];
      const slot = t.slots[f.call];
      if (slot.fn.low + bias !== frames[i].low) { differ("other frames", n, f.name, "", f.name, "0x" + (frames[i].low - bias).toString(16)); break; }
      if (f.line !== frames[i].line && !(quiet && !i)) differ("other line", n, f.name, i ? "caller" : "", String(f.line), String(frames[i].line));
      const met = new Set<Var>();
      for (const v of f.vars as Value[]) {
        const at = bitsOf(v)[0] / 8;
        const named = frames[i].vars.filter((x) => x[0] === v.name);
        const hit = named.find((x) => x[1] === at) ?? named.find((x) => x[1] === null);
        if (!hit) {
          differ(named.length ? "OTHER PLACE" : "gdb has no such variable", n, f.name, `${v.name} (${v.type})`, `${v.text} at ${at.toString(16)}`, named.map((x) => x[1]?.toString(16)).join());
          named.forEach((x) => met.add(x));
          continue;
        }
        met.add(hit);
        compare(n, f.name, v, hit[1], g.content(hit[2]));
      }
      if (quiet && !i) continue;
      for (const x of frames[i].vars) {
        const held = g.content(x[2]);
        if (met.has(x) || x[5] || t.hidden.has(x[0]) || /^(__closure|__vtt_parm|_task_context|_Coro_.*|frame_ptr|T\d{3}|\w+\.\w.*)$/.test(x[0]) || (!x[4] && x[3] >= f.line)) continue;
        const known = held.values.find((w) => w[0] !== "~" && w !== "!");
        if (known === "o") differ("optimised away, and this is not said", n, f.name, x[0], "", "o");
        else if (known !== undefined) differ("a variable is missing here", n, f.name, x[0], "", known);
      }
    }
    for (const [name, at, held] of stop.globals) {
      const v = (s.globals as Value[]).find((v) => v.name.split(/::|\./).pop() === name.split(/::|\./).pop() && bitsOf(v)[0] / 8 === at);
      if (v) compare(n, "globals", v, at, g.content(held));
      else if (!r.program.functions.some((f) => f.vars.some((x) => x.fixed && x.loc.at + bias === at))) differ("a global is missing here", n, "", name, "", g.content(held).values[0]);
    }
    // The heap: gdb's bytes at the places the recorder shows.
    ask[n].forEach(([at], i) => {
      const bytes = Buffer.from(stop.memory[i] ?? "", "hex");
      const o = s.objects.find((x: any) => x.where === "heap" && Number(x.address) === at);
      const all: { v: Value; path: string }[] = [];
      parts(o.value, all, [], cased);
      for (const { v, path } of all) {
        const [bit, bits] = bitsOf(v);
        const lo = Math.floor(bit / 8) - at;
        const hi = Math.ceil((bit + bits) / 8) - at;
        if (lo < 0 || hi > bytes.length || v.kind === "opaque") continue;
        values++;
        const b = bytes.subarray(lo, hi);
        const never = b.every((x) => x === 0xa5 || (t.zig && x === 0xaa));
        const mine = Buffer.from(t.memory.read(at + lo, hi - lo));
        if (v.type === "long double" && b.length === 16) b.fill(0, 10), mine.fill(0, 10);
        const what = `${o.value.type}${path} (${v.type})`;
        if (!steady(at + lo, hi - lo)) varies++;
        else if (never && v.set) differ("shown, but never written", n, "heap", what, v.text, "~");
        else if (!never && !v.set) differ("unknown here, but written", n, "heap", what, "?", b.toString("hex"));
        else if (!never && b.some((x, i) => x !== 0xa5 && x !== mine[i])) differ("VALUE DIFFERS", n, "heap", what, v.text, b.toString("hex"));
      }
    });
    n++;
  }
  const cut = stops < Math.min(steps - 1, limit) ? `gdb made ${g.stops.length} stops of ${steps}: ${g.why}` : undefined;
  if (!o.dir) rmSync(dir, { recursive: true, force: true });
  return report(stops, values, cut);
}

/* ── By hand ───────────────────────────────────────────────────────────────── */

type Job = { name: string; files: Record<string, string>; o: NonNullable<Parameters<typeof against>[2]>; /** One test in a file of tests. */ test?: [string, string] };
const isSource = /\.(c|cpp|cc|rs|zig)$/;
const walk = (p: string): string[] => (statSync(p).isDirectory() ? readdirSync(p).flatMap((x) => walk(join(p, x))) : isSource.test(p) ? [p] : []);
/** The solutions, and those that are wrong on purpose: with the input of a few cases, or called by a few of the tests. */
function exercises(): Job[] {
  const jobs: Job[] = [];
  const top = join(here, "../../content/tests");
  for (const at of new Set(walk(top).filter((f) => basename(dirname(f)) === "reference").map(dirname))) {
    const home = dirname(at);
    const all = Object.fromEntries(readdirSync(at).filter((f) => /\.(c|h|cpp|hpp|rs)$/.test(f)).map((f) => [f, readFileSync(join(at, f), "utf8")]));
    const cases = existsSync(join(home, "cases.json")) ? JSON.parse(readFileSync(join(home, "cases.json"), "utf8")) : [];
    const mains = Object.keys(all).filter((f) => /^(solution|wrong-.*)\.(c|cpp|rs)$/.test(f));
    const others = Object.fromEntries(Object.entries(all).filter(([f]) => !mains.includes(f)));
    for (const main of mains) {
      const right = main.startsWith("solution");
      const files = { [main]: all[main], ...others };
      const name = `${relative(top, home)}/${main}:`;
      const tests = join(home, "tests" + extname(main));
      if (existsSync(tests)) {
        const checks = readFileSync(tests, "utf8");
        const ids = [...checks.matchAll(/^TEST\((\w+)\)/gm)].map((m) => m[1]);
        const own = (id: string) => /\bfork\(\)/.test(checks) || checks.split(/^(?=TEST\()/m).some((x) => x.startsWith(`TEST(${id})`) && x.includes("check_program("));
        for (const id of right ? ids.slice(0, 4) : ids.slice(1, 2)) jobs.push({ name: name + id, files, o: { main, child: own(id) }, test: [tests, id] });
      } else if (/\bmain\s*\(/.test(all[main]))
        for (const c of cases.slice(0, right ? 3 : 1))
          jobs.push({ name: name + c.name, files: { ...files, ...Object.fromEntries(Object.entries(c.files ?? {}).filter((x) => x[1] !== null)) }, o: { main, args: c.args ? c.args.split(/\s+/) : [], stdin: c.stdin ?? "", flags: main.endsWith(".rs") ? "" : "-pthread" } });
    }
  }
  return jobs;
}
function programs(paths: string[], flags: string): Job[] {
  // A program is its file, the headers beside it, and the sources that belong to those.
  const beside = (p: string) => {
    const all = readdirSync(dirname(p));
    return [basename(p), ...all.filter((x) => x.endsWith(".h") || (/\.(c|cpp)$/.test(x) && x !== basename(p) && all.includes(x.replace(/\.\w+$/, ".h"))))];
  };
  return paths.flatMap(walk).map((p) => ({ name: relative(process.cwd(), p), files: Object.fromEntries(beside(p).map((x) => [x, readFileSync(join(dirname(p), x), "utf8")])), o: { main: basename(p), flags } }));
}
if (process.argv[1] === import.meta.filename) {
  const args = process.argv.slice(2);
  const option = (name: string) => { const i = args.indexOf("--" + name); return i < 0 ? undefined : args.splice(i, 2)[1]; };
  const flags = option("flags") ?? "";
  const limit = Number(option("limit") ?? 1500);
  const show = Number(option("show") ?? 60);
  const only = option("only");
  const many = Number(option("jobs") ?? 12);
  const save = option("save");
  const lessons = option("lessons");
  const all: Job[] = args.includes("--exercises") ? exercises() : lessons
    ? JSON.parse(readFileSync(lessons, "utf8")).flatMap((e: any, i: number) => {
        const a = e.attrs ?? {};
        const main = a.file || "main.c";
        return a.compile ? [] : [{ name: `${i} ${e.lesson}/${main}`, files: { ...e.files, [main]: e.source }, o: { main, args: a.args ? a.args.split(/\s+/) : [], stdin: a.stdin ? (e.files?.[a.stdin] ?? "one 2 three 4.5\nfive 6\n") : "", flags: `${a.cflags ?? ""} ${flags}`.trim() } }];
      })
    : programs(args.filter((x) => !x.startsWith("--")).map((x) => resolve(x)), flags);
  const chosen = all.filter((x) => !only || x.name.includes(only));
  const reports: Report[] = [];
  let next = 0;
  await Promise.all(Array.from({ length: many }, async () => {
    while (next < chosen.length) {
      const p = chosen[next++];
      let made: Awaited<ReturnType<typeof tested>> | undefined;
      try {
        made = p.test && (await tested(...p.test, p.files));
        reports.push(await against(p.name, p.files, { ...p.o, limit, exact: args.includes("--exact"), dir: made?.dir, exe: made?.exe, env: made?.env }));
      }
      catch (e: any) { reports.push({ name: p.name, stops: 0, values: 0, views: 0, varies: 0, differences: [], ms: 0, problem: "the tool failed: " + e.stack }); }
      finally { made?.end(); }
    }
  }));
  const kinds = new Map<string, { programs: Set<string>; places: number; times: number }>();
  for (const r of reports) for (const d of r.differences) {
    const k = kinds.get(d.kind) ?? { programs: new Set(), places: 0, times: 0 };
    kinds.set(d.kind, k);
    k.programs.add(r.name);
    k.places++;
    k.times += d.times;
  }
  let left = show;
  for (const r of reports.sort((a, b) => a.name.localeCompare(b.name, "en", { numeric: true })))
    for (const d of r.differences) if (left-- > 0) console.log(`${r.name}\n    ${d.kind}: ${d.where}: ${d.what}   here ${d.here.slice(0, 90)}   gdb ${d.there.slice(0, 90)}   ×${d.times}`);
  for (const r of reports) if (r.problem) console.log(`${r.name}: ${r.problem.replaceAll("\n", " | ").slice(0, 700)}`);
  const sum = (f: (r: Report) => number) => reports.reduce((n, r) => n + f(r), 0);
  console.log(`\n${reports.filter((r) => r.stops).length} of ${reports.length} programs, ${sum((r) => r.stops)} stops, ${sum((r) => r.values)} values, ${sum((r) => r.views)} views (${sum((r) => r.varies)} vary by themselves)`);
  for (const [k, v] of [...kinds].sort()) console.log(`  ${k}: ${v.places} places, ${v.times} times, in ${v.programs.size} programs`);
  if (save) mkdirSync(dirname(resolve(save)), { recursive: true }), writeFileSync(save, JSON.stringify(reports, null, 1));
  process.exit(0);
}
