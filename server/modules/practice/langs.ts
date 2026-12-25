// The tests people write beside their code in Rust, Go and Zig. These languages run them by themselves, and each has its own
// way to say how it went.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { basename, dirname, extname, join } from "node:path";
import type { Checked, Result } from "../../../shared/practice.ts";
import type { Entry } from "../../../shared/types.ts";
import { inside } from "../../http.ts";
import { names } from "../files.ts";
import type { Run } from "../run/index.ts";
import { Files, fromGo, fromPanic } from "../run/problems.ts";
import { FULL, means, run, SIGNALS, spoken } from "./unit.ts";

type Work = { workspace: string; dir: string; path: string; runs: Run; signal: AbortSignal };
type Place = { path: string; line: number };
/** Where a test begins, with its name. */
const starts: Record<string, RegExp> = {
  ".rs":
    /#\[(?:\w+::)*test\b[^\]]*\](?:\s*(?:#\[[^\]]*\]|\/\/[^\n]*))*\s*(?:pub\s+)?(?:async\s+)?fn\s+(\w+)|#\[cfg\(test\)\]/g,
  ".go": /^func (Test\w*)\(/gm,
  ".zig": /^[ \t]*test[ \t]*(?:"((?:[^"\\\n]|\\.)*)"|(\w+))?[ \t]*\{/gm,
};
const read = (file: string) => {
  try {
    return readFileSync(file, "utf8");
  } catch {
    return "";
  }
};
/** The files with this ending in a folder and below it, as far as anyone would look. */
const sources = (dir: string, ext: string) =>
  names(dir)
    .filter((f) => extname(f) === ext)
    .map((f) => join(dir, f));
const packageOf = (file: string, dir: string) => {
  for (let d = dirname(file); d.startsWith(dir); d = dirname(d)) if (existsSync(join(d, "Cargo.toml"))) return d;
};
/** The files whose tests belong to this one: a whole package in Rust, a folder in Go, the file itself in Zig. */
function around(file: string, dir: string): Iterable<string> {
  const ext = extname(file);
  if (ext === ".go")
    return readdirSync(dirname(file))
      .filter((f) => f.endsWith(ext))
      .map((f) => join(dirname(file), f));
  const project = ext === ".rs" && packageOf(file, dir);
  return project ? sources(project, ext) : [file];
}
export function hasTests(file: string, dir: string) {
  const start = starts[extname(file)];
  if (!start) return false;
  for (const f of around(file, dir))
    if (!(extname(f) === ".go" && !f.endsWith("_test.go")) && read(f).search(start) >= 0) return true;
  return false;
}

/** Where each test stands, and from which line on a file is only tests. */
function places(file: string, dir: string) {
  const at = new Map<string, Place>();
  const from = new Map<string, number>();
  for (const f of around(file, dir)) {
    const text = read(f);
    const path = f.slice(dir.length + 1);
    if (f.endsWith("_test.go") || /\/tests\//.test(f)) from.set(path, 1);
    for (const m of text.matchAll(starts[extname(f)])) {
      const line = text.slice(0, m.index).split("\n").length + (m[1] ? m[0].split("\n").length - 1 : 0);
      const name = m[1] ?? m[2];
      if (!name) from.set(path, Math.min(from.get(path) ?? Infinity, line));
      else if (!at.has(name)) at.set(name, { path, line });
    }
  }
  return { at, from };
}

export async function langs(w: Work): Promise<Checked> {
  const t0 = performance.now();
  const out: Checked = { kind: "tests", path: w.path, results: [], passed: 0, total: 0, ms: 0 };
  const file = inside(w.dir, w.path);
  const b = await w.runs.build(w.workspace, { path: w.path }, w.signal, true);
  if (!b.ok)
    return {
      ...out,
      problems: b.problems,
      broken: b.message || "It does not compile yet. The Problems panel says where.",
    };
  const files = new Files(w.dir, b.cwd);
  const { at, from } = places(file, w.dir);
  /** What went wrong at a line is in the test, or in the code it calls. */
  const put = (r: Result, p?: { path?: string; line?: number }) => {
    if (!p?.path || !p.line) return;
    const where = { path: p.path, line: p.line };
    if (p.line >= (from.get(p.path) ?? Infinity) || extname(p.path) === ".zig") r.at = where;
    else r.own = where;
  };
  const go = (args: string[], ms = 60_000, cmd = b.file) =>
    run(cmd, args, { cwd: b.cwd, env: { ...b.env, RUST_BACKTRACE: "0", GOFLAGS: "" }, signal: w.signal, ms });
  const late = "It did not come to an end.";
  const ended = (r: Result, x: { by: string | null; late: boolean; code: number | null; full?: boolean }) => {
    r.ok = false;
    if (x.late) r.message = late;
    else if (x.full) r.message = FULL;
    else {
      const by = x.by ?? SIGNALS[(x.code ?? 0) - 128];
      if (by) Object.assign(r, { error: by, message: means[by] ?? `Stopped by ${by}.` });
      else r.message = `Your code ended the program with status ${x.code}.`;
    }
  };

  /* ── Rust ─────────────────────────────────────────────────────────────── */
  const rust = async (exe: string) => {
    const names = (await go(["--list", "--format", "terse"], 10_000, exe)).out
      .split("\n")
      .flatMap((l) => (l.endsWith(": test") ? [l.slice(0, -6)] : []));
    const look = (said: string) => {
      const how = new Map(
        [...said.matchAll(/^test (\S+)(?: - .*)? \.\.\. (ok|FAILED|ignored)/gm)].map((m) => [m[1], m[2]]),
      );
      const told = new Map(
        said
          .split(/^---- (?=\S+ stdout ----$)/m)
          .slice(1)
          .map((s) => [s.slice(0, s.indexOf(" ")), s.slice(s.indexOf("\n") + 1).split(/^failures:$/m)[0]]),
      );
      return { how, told };
    };
    const all = await go(["--color", "never"], 60_000, exe);
    const { how, told } = look(all.out);
    let patience = 10_000;
    for (const id of names) {
      const r: Result = { name: spoken(id.split("::").at(-1)!), id, ok: null };
      let said = told.get(id);
      let done = how.get(id);
      // One that brings the whole program down, or never ends, is found by running those without an answer by themselves. Those
      // that had failed before it have lost their reasons with it: Rust tells them at the end.
      if ((!done || (done === "FAILED" && said === undefined)) && !w.signal.aborted && patience > 100) {
        const x = await go([id, "--exact", "--color", "never"], patience, exe);
        const again = look(x.out);
        done = again.how.get(id);
        said = again.told.get(id);
        if (!done) {
          ended(r, x);
          if (/has overflowed its stack/.test(x.out))
            Object.assign(r, {
              error: "Stack overflow",
              message: "Functions called each other until the stack was full.",
            });
          if (x.late) patience /= 4;
        }
      }
      if (done) r.ok = done === "ok" || (done === "ignored" ? null : false);
      if (done === "FAILED") {
        const crash = fromPanic(said ?? "", files, "rust")?.crash;
        const why = crash?.why ?? "";
        const two =
          /^assertion `left (==|!=) right` failed(?:: ([\s\S]*?))?\n +left: ([\s\S]*?)\n +right: ([\s\S]*)$/.exec(why);
        const held = /^assertion failed: ([\s\S]+)$/.exec(why);
        if (two?.[1] === "==") Object.assign(r, { op: "==", message: two[2], got: two[3], want: two[4] });
        else if (two) r.message = `Both sides are ${two[3]}, and should differ.`;
        else if (held) r.asserted = held[1];
        else if (crash) Object.assign(r, { error: crash.what, message: why });
        else r.message = (said ?? "").replace(/^note: /, "").trim() || "It failed.";
        put(r, crash);
        const own = (said ?? "").replace(/\n?^thread '.*panicked at [\s\S]*$/m, "").trim();
        if (own && own !== r.message) r.out = own;
      }
      r.at ??= at.get(id.split("::").at(-1)!);
      out.results.push(r);
    }
    // Two modules may both have a test called `works`.
    const count = new Map<string, number>();
    for (const r of out.results) count.set(r.name, (count.get(r.name) ?? 0) + 1);
    for (const r of out.results) {
      const module = r.id
        .split("::")
        .filter((x) => !/^tests?$/.test(x))
        .slice(0, -1)
        .join("::");
      if (count.get(r.name)! > 1 && module) r.name = `${module}: ${r.name}`;
    }
  };

  /* ── Go ───────────────────────────────────────────────────────────────── */
  const golang = async () => {
    const x = await go(b.args);
    const tests = new Map<string, Result>();
    const said = new Map<string, string>();
    const over = new Set<string>();
    let rest = "";
    for (const l of x.out.split("\n")) {
      let e: any;
      try {
        e = JSON.parse(l);
      } catch {
        rest += l + "\n";
        continue;
      }
      if (!e.Test) {
        rest += e.Output ?? "";
        continue;
      }
      if (e.Action === "run") tests.set(e.Test, { name: names(e.Test), id: e.Test, ok: null });
      const r = tests.get(e.Test);
      if (e.Output && !/^\s*(=== |--- )/.test(e.Output)) said.set(e.Test, (said.get(e.Test) ?? "") + e.Output);
      if (r && ["pass", "fail", "skip"].includes(e.Action)) {
        r.ok = e.Action === "skip" ? null : e.Action === "pass";
        r.ms = e.Elapsed * 1000;
        over.add(e.Test);
      }
    }
    if (!tests.size) {
      const problems = fromGo(rest.replace(/^# .*\n/gm, ""), files);
      if (x.code)
        return void Object.assign(out, {
          problems,
          broken: problems.length
            ? "It does not compile yet. The Problems panel says where."
            : rest.trim().slice(0, 2000),
        });
    }
    for (const [id, r] of tests) {
      const text = said.get(id) ?? "";
      const inner = [...tests.keys()].some((k) => k.startsWith(id + "/"));
      const crash = fromPanic(text, files, "go")?.crash;
      if (!over.has(id)) ended(r, x);
      // Of a test made of others, only those are listed, unless it failed by itself.
      if (inner && !(r.ok === false && (crash || /^ {4}\S+\.go:\d+: /m.test(text)))) continue;
      const says = [...text.matchAll(/^ +(\S+\.go):(\d+): ((?:.*)(?:\n {8}.*)*)$/gm)];
      if (r.ok === false && crash) {
        Object.assign(r, { error: crash.what, message: crash.why });
        put(r, crash);
      } else if (r.ok === false && says.length) {
        const message = says.at(-1)![3].replace(/\n {8}/g, "\n");
        const two = /^(.*?)\s*(?:=|:|got)\s*(\S.*?)[;,]? (?:want|wanted|expected) (.+)$/.exec(message);
        if (two && !message.includes("\n"))
          Object.assign(r, { call: two[1].replace(/\s*got$/, "") || undefined, op: "==", got: two[2], want: two[3] });
        else r.message = message;
        put(r, { path: files.path(says.at(-1)![1]) ?? undefined, line: +says.at(-1)![2] });
      } else if (r.ok !== false && text.trim()) r.out = text.replace(/^ {4}/gm, "").trim();
      r.at ??= at.get(id.split("/")[0]);
      out.results.push(r);
    }
  };
  const names = (id: string) =>
    id
      .split("/")
      .map((s, i) => (i ? s.replaceAll("_", " ") : s.replace(/^Test_?/, "").replace(/([a-z\d])([A-Z])/g, "$1 $2")))
      .map((s, i) => (i ? s : s.replace(/ [A-Z](?=[a-z])/g, (c) => c.toLowerCase())))
      .join(": ");

  /* ── Zig ──────────────────────────────────────────────────────────────── */
  const zig = async () => {
    const x = await go(b.args);
    const parts = x.out.split(/^(?=\d+\/\d+ \S.*?\.\.\.)/m).filter((s) => /^\d+\/\d+ /.test(s));
    out.total = +(/^\d+\/(\d+) /.exec(parts[0] ?? "")?.[1] ?? 0);
    for (const s of parts) {
      const [, id, rest] = /^\d+\/\d+ (.*?)\.\.\.([\s\S]*)$/.exec(s)!;
      const name = id.replace(/^.*?\.(?:decl)?test\./, "");
      const end = /^(.*?)(OK|SKIP|FAIL \((\w+)\))$([\s\S]*)/ms.exec(rest);
      const r: Result = {
        name: spoken(name),
        id,
        ok: end ? (end[2] === "OK" ? true : end[2] === "SKIP" ? null : false) : false,
      };
      const text = end ? end[1] : rest;
      const panic = !end && fromPanic(text, files, "zig")?.crash;
      if (end?.[3]) {
        const two = /^expected (.+), found (.+)$/m.exec(text);
        const long = /=+ expected this output: =+\n([\s\S]*?)␃\n\n=+ instead found this: =+\n([\s\S]*?)␃\n/.exec(text);
        if (two) Object.assign(r, { op: "==", want: two[1], got: two[2] });
        else if (long) Object.assign(r, { op: "==", want: long[1], got: long[2] });
        else
          Object.assign(
            r,
            end[3] === "TestUnexpectedResult" ? { message: "What it expects is not so." } : { error: end[3] },
          );
        // The frames of the standard library come first. The last of ours is the line in the test.
        const own = [...end[4].matchAll(/^(.+?):(\d+):\d+: 0x[0-9a-f]+ in/gm)].filter((m) => files.path(m[1])).at(-1);
        if (own) r.at = { path: files.path(own[1])!, line: +own[2] };
      } else if (panic) {
        Object.assign(r, { error: panic.what, message: panic.why });
        put(r, panic);
      } else if (!end) ended(r, x);
      const said = panic
        ? ""
        : text
            .replace(/^expected .+, found .+$/m, "")
            .replace(/=+ expected this output[\s\S]*$/, "")
            .trim();
      if (said) r.out = said;
      r.at ??= at.get(name);
      out.results.push(r);
    }
    if (parts.length < out.total)
      out.results.push({
        name: `${out.total - parts.length} more`,
        id: "end",
        ok: null,
        message: "They have not run: the one before them ended the program.",
      });
  };

  if (b.lang === "rust") for (const exe of b.exes ?? [b.file]) await rust(exe);
  else if (b.lang === "go") await golang();
  else await zig();
  out.passed = out.results.filter((r) => r.ok).length;
  // What someone has set aside counts neither way.
  out.total =
    Math.max(out.total, out.results.length) - out.results.filter((r) => r.ok === null && r.id !== "end").length;
  out.ms = performance.now() - t0;
  if (!out.total && !out.broken) out.broken = `${basename(w.path)} has no tests.`;
  return out;
}
