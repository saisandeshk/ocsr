// Holds the Python recorder against a second, plain tracer (settrace.py) that writes everything out again at every line:
// the order of steps, the names and values of every frame, which names lead to the same object, what calls give back,
// and exceptions. The program is also run without either, to see that its output and its end stay the same. By hand:
//
//   node test/trace/against-settrace.ts [--limit 1500] [--show 40] [--jobs 8] [--python python3] FILE|FOLDER…
//   node test/trace/against-settrace.ts --lessons programs.json      [{ name, source, args, stdin, files }]
import { spawn } from "node:child_process";
import { mkdtempSync, readdirSync, readFileSync, realpathSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join, relative, resolve } from "node:path";
import type { State, Value } from "../../shared/trace/timeline.ts";
import { recordPy } from "../lib/record.ts";

type Ref = string | [number];
type Thing = [type: string, kind: "list" | "set" | "dict" | "fields" | "cells" | "other", parts: any[], shape?: number[]];
type Event = [what: "line" | "return" | "back" | "exception", frames: [number, string, number, Record<string, Ref>][], objects: Record<string, Thing>, more: any];
export type Difference = { kind: string; where: string; what: string; here: string; there: string; times: number };
export type Report = { name: string; events: number; values: number; varies: number; problem?: string; differences: Difference[]; ms: number };

const scratch = mkdtempSync(join(tmpdir(), "ocsr-settrace-"));
process.on("exit", () => rmSync(scratch, { recursive: true, force: true }));
let count = 0;

const ENV = { PYTHONHASHSEED: "0", PYTHONDONTWRITEBYTECODE: "1", PYTHONUTF8: "1", MPLBACKEND: "Agg", OMP_NUM_THREADS: "1" };
function run(python: string, args: string[], cwd: string, stdin: string) {
  return new Promise<{ out: string; err: string; code: number | null }>((done) => {
    const p = spawn(python, args, { cwd, detached: true, env: { ...process.env, ...ENV } });
    const said = ["", ""];
    p.stdin.on("error", () => {});
    p.stdin.end(stdin);
    [p.stdout, p.stderr].forEach((s, i) => s.setEncoding("utf8").on("data", (d: string) => (said[i] += d)));
    const late = setTimeout(() => { try { process.kill(-p.pid!, "SIGKILL"); } catch {} }, 60_000);
    p.on("close", (code) => { clearTimeout(late); done({ out: said[0], err: said[1], code }); });
  });
}
async function traced(python: string, dir: string, main: string, args: string[], stdin: string, limit: number) {
  const out = join(scratch, "out" + ++count);
  const r = await run(python, ["-u", join(import.meta.dirname, "settrace.py"), out, realpathSync(dir) + "/", String(limit), join(realpathSync(dir), main), ...args], dirname(join(dir, main)), stdin);
  let events: Event[] = [];
  try { events = readFileSync(out, "utf8").split("\n").filter(Boolean).flatMap((l) => { try { return [JSON.parse(l)]; } catch { return []; } }); } catch {}
  rmSync(out, { force: true });
  return { events, ...r };
}

const plainName = (s: string) => (s === "<module>" ? "top level" : s.replaceAll("<locals>.", "").replaceAll("<lambda>", "lambda"));
/** The same text, where the recorder may have cut it short. */
const alike = (here: string, there: string) => {
  if (here === there) return true;
  const cut = here.indexOf("…");
  if (cut >= 0 && there.startsWith(here.slice(0, cut).replace(/['"]$/, ""))) return true;
  return /an integer of \d+ bits/.test(here) && there.length > 400;
};
/** The numbers of an array, row by row. */
const cells = (v: Value): Value[] => (v.items ?? []).flatMap((x) => (x.kind === "array" ? cells(x) : [x]));
const parts = (v: Value) => (v.kind === "table" ? (v.items ?? []).map((p) => p.items!) : (v.items ?? []));

export async function against(name: string, files: Record<string, string>, o: { main?: string; args?: string[]; stdin?: string; limit?: number; python?: string } = {}): Promise<Report> {
  const from = performance.now();
  const python = o.python ?? "python3";
  const main = o.main ?? Object.keys(files)[0];
  const limit = o.limit ?? 1500;
  const r: Report = { name, events: 0, values: 0, varies: 0, differences: [], ms: 0 };
  Object.assign(process.env, ENV);
  const mine = await recordPy(files, { main, args: o.args, stdin: o.stdin, limit: limit * 2, python });
  const { t, dir } = mine;
  const [one, two, plain] = await Promise.all([
    traced(python, dir, main, o.args ?? [], o.stdin ?? "", limit),
    traced(python, dir, main, o.args ?? [], o.stdin ?? "", limit),
    run(python, ["-u", join(realpathSync(dir), main), ...(o.args ?? [])], dirname(join(dir, main)), o.stdin ?? ""),
  ]);
  const found = new Map<string, Difference>();
  const differ = (kind: string, where: string, what: string, here: string, there: string) => {
    const key = kind + what.replace(/\[.*/, "");
    const d = found.get(key);
    if (d) d.times++;
    else found.set(key, { kind, where, what, here: here.slice(0, 90), there: there.slice(0, 90), times: 1 });
  };
  // Output and end, as they are without anyone looking.
  const mask = (s: string) => s.replace(/0x[0-9a-f]{6,}/g, "0x").replaceAll(dir, "").trimEnd();
  if (!t.paused) {
    const said = (e: boolean) => mask(t.printedBefore(Infinity).filter((x) => x.error === e).map((x) => x.text).join(""));
    if (mask(plain.out) === mask(one.out) || one.events.length >= limit) {
      if (said(false) !== mask(plain.out)) differ("OUTPUT DIFFERS", "", "stdout", said(false).slice(-90), mask(plain.out).slice(-90));
      if (said(true) !== mask(plain.err)) differ("OUTPUT DIFFERS", "", "stderr", said(true).slice(-90), mask(plain.err).slice(-90));
    }
    if (t.ending?.code !== plain.code) differ("OUTPUT DIFFERS", "", "exit code", String(t.ending?.code), String(plain.code));
  }
  let n = -1; // our step
  let last: State | undefined;
  let ids = new Map<number, string>(); // their object → ours, while it lives
  let raised = 0;
  const errors = t.events.filter((e) => e.kind === "error" || (e.kind === "crash" && t.ending && !t.ending.signal));
  const seenErrors = new Set<number>();
  for (let e = 0; e < one.events.length; e++) {
    const [what, frames, objects, more] = one.events[e];
    const again = two.events[e];
    if (!again || again[0] !== what || again[1].length !== frames.length || again[1][0]?.[2] !== frames[0]?.[2]) {
      if (e < two.events.length) r.problem = "runs in another order each time";
      break;
    }
    const where = `event ${e}, ${what} ${frames[0]?.[1]} line ${frames[0]?.[2]}`;
    if (what === "exception") {
      if (seenErrors.has(more[1]) || e === raised) continue;
      seenErrors.add(more[1]);
      const mineSaid = errors[seenErrors.size - 1];
      const text = more[2] === null ? null : more[2] ? `${more[0]}: ${more[2]}` : more[0];
      if (!mineSaid) { if (!t.paused) differ("exception missing", where, more[0], "", String(text)); }
      else if (text === null ? !mineSaid.text.startsWith(more[0]) : !alike(mineSaid.text, text)) differ("exception differs", where, more[0], mineSaid.text, String(text));
      continue;
    }
    const line = frames[0][2];
    let next = n + 1 < t.length ? t.state(n + 1) : undefined;
    // A generator that goes on in the middle of a line, and there waits for another, gets a step for that.
    while (next && t.calls[next.frames[0].call].start === n + 1 && frames.slice(1).some((f) => f[0] === next!.frames[0].call && f[2] === next!.line)) next = ++n + 1 < t.length ? t.state(n + 1) : undefined;
    // What a last line did is a step of its own only when it did anything.
    if (what === "return" && (!next || next.line !== line || next.frames[0].call !== frames[0][0])) {
      if (last) compare(last, true);
      if (more) result(n);
      continue;
    }
    if (!next) { if (!t.paused) differ("steps end early", where, "", String(t.length), String(one.events.length)); break; }
    n++;
    last = next;
    if (next.line !== line || next.frames[0].call !== frames[0][0]) {
      differ("OTHER ORDER", where, "", `${next.frames[0].name} line ${next.line}`, `${frames[0][1]} line ${line}`);
      break;
    }
    compare(next, false);
    if (what === "return" && more) result(n);
    if (what === "back" && next.returned) { /* checked with the call that ended */ }

    function result(step: number) {
      const s = t.state(step);
      const [value] = more as [Ref];
      const said = s.frames[0].result;
      if (said === undefined) return differ("result missing", where, "", "", JSON.stringify(value));
      r.values++;
      if (typeof value === "string" && typeof again[3]?.[0] === "string" && value === again[3][0] && !alike(said, value) && !alike(said.replace(/^'|'$/g, ""), value)) differ("RESULT DIFFERS", where, frames[0][1], said, value);
    }
    function compare(s: State, still: boolean) {
      r.events++;
      // A call that an exception has left has no step after it.
      if (still) s = { ...s, frames: s.frames.slice(Math.max(0, s.frames.findIndex((f) => f.call === frames[0][0]))) };
      const now = new Map<number, string>();
      const back = new Map<string, number>();
      const queue: [Value, number, number | undefined, string][] = [];
      const kind = still ? "CHANGE NOT SEEN" : "VALUE DIFFERS";
      const same = (v: Value, there: Ref, other: Ref | undefined, path: string) => {
        r.values++;
        if (typeof there === "string") {
          if (typeof other === "string" && other !== there) return void r.varies++;
          if (v.to || !alike(v.text, there)) differ(kind, where, path, v.text, there);
          return;
        }
        if (!v.to?.id) return differ(v.kind === "opaque" ? "not looked into" : kind, where, path, v.text, objects[there[0]]?.[0]);
        const known = now.get(there[0]);
        const theirs = back.get(v.to.id);
        if (known === undefined && theirs === undefined) {
          now.set(there[0], v.to.id);
          back.set(v.to.id, there[0]);
          const before = ids.get(there[0]);
          if (before && before !== v.to.id) differ("another object than before", where, path, v.to.id, before);
          queue.push([v, there[0], typeof other === "object" ? other[0] : undefined, path]);
        } else if (known !== v.to.id || theirs !== there[0]) differ("IDENTITY DIFFERS", where, path, `${v.to.id} is ${theirs}`, `${there[0]} is ${known}`);
      };
      const shown = s.gap ? s.gap.after : s.frames.length;
      if (!s.gap && s.frames.length !== frames.length) differ("FRAMES DIFFER", where, "", s.frames.map((f) => f.name).join(" < "), frames.map((f) => f[1]).join(" < "));
      frames.slice(0, shown).forEach(([number, called, at, vars], i) => {
        const f = s.frames[i];
        if (!f || f.call !== number) return differ("FRAMES DIFFER", where, called, String(f?.name), called);
        if (f.name !== plainName(called)) differ("FRAMES DIFFER", where, "name", f.name, called);
        if (f.line !== at && !(still && !i)) differ("OTHER LINE", where, called, String(f.line), String(at));
        const mine = new Map(f.vars.map((v) => [v.name, v]));
        for (const [k, there] of Object.entries(vars)) {
          const v = mine.get(k);
          mine.delete(k);
          if (!v) differ("VARIABLE MISSING", where, `${called}: ${k}`, "", JSON.stringify(there));
          else same(v, there, again[1][i]?.[3][k], `${called}: ${k}`);
        }
        for (const [k, v] of mine) differ("NO SUCH VARIABLE", where, `${called}: ${k}`, v.text, "");
      });
      for (const [v, id, other, path] of queue) {
        const [type, how, there, shape] = objects[id];
        const o = s.objects.find((x) => x.id === v.to!.id)?.value;
        const varies = other === undefined ? undefined : again[2][other]?.[2];
        if (!o) { if (s.objects.length < 500) differ("OBJECT MISSING", where, path, v.text, type); continue; }
        const label = type.replace(/^generator |^coroutine /, "");
        if (!o.type.endsWith(label) && !o.text.includes(label)) differ("TYPE DIFFERS", where, path, o.type, type);
        if (o.kind === "opaque" || how === "other") { if (how !== "other") differ("not looked into", where, path, o.text, type); continue; }
        if (how === "cells") {
          if (JSON.stringify(o.shape) !== JSON.stringify(shape)) differ("SHAPE DIFFERS", where, path, `${o.shape}`, `${shape}`);
          else cells(o).forEach((x, i) => { r.values++; if (there[i] !== (varies?.[i] ?? there[i])) r.varies++; else if (!alike(x.text, there[i]) && `'${x.text}'` !== there[i]) differ(kind, where, `${path}[${i}]`, x.text, there[i]); });
          if (cells(o).length !== there.length) differ("LENGTH DIFFERS", where, path, String(cells(o).length), String(there.length));
          continue;
        }
        const mine = parts(o) as any[];
        const total = o.total ?? mine.length;
        if (total !== there.length && !(varies && varies.length !== there.length)) { differ("LENGTH DIFFERS", where, path, `${total}: ${o.text}`, String(there.length)); continue; }
        if (how === "set") { // the order in a set may depend on where its members lie
          const plain = (xs: (string | undefined)[]) => JSON.stringify(xs.filter(Boolean).sort());
          if (mine.length === there.length && !varies?.some((x: Ref, i: number) => typeof x === "string" && x !== there[i])) {
            r.values += mine.length;
            const [a, b] = [plain(mine.map((x) => (x.to ? "" : x.text))), plain(there.map((x: Ref) => (typeof x === "string" ? x : "")))];
            if (a !== b && !a.includes("…")) differ(kind, where, path, a, b);
          }
          continue;
        }
        mine.forEach((x, i) => {
          if (how === "list") same(x, there[i], varies?.[i], `${path}[${i}]`);
          else if (how === "dict") {
            same(x[0], there[i][0], varies?.[i]?.[0], `${path} key ${i}`);
            same(x[1], there[i][1], varies?.[i]?.[1], `${path}[${x[0].text}]`);
          } else {
            const k = there.findIndex((p: [string, Ref]) => p[0] === x.name || p[0].replace(/^_\w+?(?=__)/, "") === x.name);
            if (k < 0) differ("NO SUCH FIELD", where, `${path}.${x.name}`, x.text, there.map((p: [string]) => p[0]).join(" "));
            else same(x, there[k][1], varies?.[k]?.[1], `${path}.${x.name}`);
          }
        });
      }
      ids = now;
    }
  }
  if (!one.events.length) r.problem = "no events: " + one.err.slice(-300);
  r.differences = [...found.values()];
  r.ms = performance.now() - from;
  rmSync(dir, { recursive: true, force: true });
  return r;
}

if (import.meta.main) {
  const args = process.argv.slice(2);
  const option = (name: string, otherwise = "") => { const i = args.indexOf("--" + name); return i < 0 ? otherwise : args.splice(i, 2)[1]; };
  const limit = Number(option("limit", "1500"));
  const show = Number(option("show", "40"));
  const jobs = Number(option("jobs", "8"));
  const python = option("python", "python3");
  const lessons = option("lessons");
  type Job = { name: string; files: Record<string, string>; main?: string; args?: string[]; stdin?: string };
  const all: Job[] = lessons
    ? JSON.parse(readFileSync(lessons, "utf8")).map((l: any) => ({ name: l.name, files: { "main.py": l.source, ...l.files }, main: "main.py", args: l.args, stdin: l.stdin }))
    : args.flatMap((a) => (statSync(a).isDirectory() ? readdirSync(a).filter((f) => f.endsWith(".py")).map((f) => join(a, f)) : [a])).map((f) => ({ name: relative(process.cwd(), resolve(f)), files: { [basename(f)]: readFileSync(f, "utf8") } }));
  const reports: Report[] = [];
  let next = 0;
  await Promise.all(
    Array.from({ length: jobs }, async () => {
      while (next < all.length) {
        const j = all[next++];
        try { reports.push(await against(j.name, j.files, { ...j, limit, python })); } catch (e) { reports.push({ name: j.name, events: 0, values: 0, varies: 0, problem: String((e as Error).stack).slice(0, 600), differences: [], ms: 0 }); }
      }
    }),
  );
  const by = new Map<string, [number, number, Set<string>]>();
  let left = show;
  for (const r of reports.sort((a, b) => a.name.localeCompare(b.name)))
    for (const d of r.differences) {
      const b = by.get(d.kind) ?? [0, 0, new Set()];
      by.set(d.kind, [b[0] + 1, b[1] + d.times, b[2].add(r.name)]);
      if (left-- > 0) console.log(`${r.name}\n    ${d.kind}: ${d.where}: ${d.what}   here ${d.here}   there ${d.there}   ×${d.times}`);
    }
  for (const r of reports) if (r.problem) console.log(`${r.name}: ${r.problem}`);
  const sum = (f: (r: Report) => number) => reports.reduce((n, r) => n + f(r), 0);
  console.log(`\n${reports.filter((r) => r.events).length} of ${all.length} programs, ${sum((r) => r.events)} events, ${sum((r) => r.values)} values (${sum((r) => r.varies)} vary by themselves)`);
  for (const [kind, [places, times, names]] of [...by].sort()) console.log(`  ${kind}: ${places} places, ${times} times, in ${names.size} programs`);
}
