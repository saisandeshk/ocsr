// Tests that call the reader's own functions, or talk to their program: content/tests/<exercise>/tests.c, tests.cpp, tests.rs or tests.py.
import { spawn, type ChildProcess } from "node:child_process";
import { cpSync, existsSync, mkdtempSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, extname, isAbsolute, join, relative } from "node:path";
import type { Checked, Result } from "../../../shared/practice.ts";
import type { Problem } from "../../../shared/types.ts";
import { root } from "../../config.ts";
import { inside } from "../../http.ts";
import { wipe } from "../../plain.ts";
import type { Pythons } from "../../python.ts";
import { program } from "../run/belong.ts";
import { unbuilt } from "../run/build.ts";
import { fromPanic, fromRust, fromText, Files } from "../run/problems.ts";
import { EVERYBODY, launch, type Report, steady, which } from "../run/guard.ts";
import type { Run } from "../run/index.ts";
import { signalName } from "../run/verdict.ts";

type Work = {
  workspace: string;
  dir: string;
  path: string;
  base: Partial<Checked>;
  /** It may read the system's libraries and nothing else of this machine. */ boxed?: boolean;
  runs: Run;
  pythons: Pythons;
  signal: AbortSignal;
  pytest: (dir: string, path: string, files: string[], env: Record<string, string>) => Promise<Checked>;
};
export const spoken = (s: string) => s.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
export const SIGNALS: Record<number, string> = {
  6: "SIGABRT",
  7: "SIGBUS",
  8: "SIGFPE",
  9: "SIGKILL",
  11: "SIGSEGV",
  4: "SIGILL",
  13: "SIGPIPE",
  15: "SIGTERM",
  31: "SIGSYS",
};
export const means: Record<string, string> = {
  SIGSEGV: "Your code read or wrote memory that is not its own.",
  SIGABRT: "Your code was stopped by abort: a failed assert, or a heap that was damaged.",
  SIGFPE: "Your code divided a whole number by zero.",
  SIGBUS: "Your code reached for an address that cannot be.",
  SIGSYS: EVERYBODY,
};
export const FULL = "It took more memory than there is, and was stopped. Look for something that grows without end.";
/** How a program ended that ran under the guard. */
export const howItEnded = (r: Report | null, code: number | null, by: string | null) => ({
  code: r ? (r.signal ? null : r.code) : code,
  by: r ? (r.signal ? signalName(r.signal) : null) : by,
  full: r?.why === "memory",
});
/** Ends a program that runs under the guard, with all that it has started. The guard does it when it is asked, and is no more either. */
export const ended = (p: ChildProcess) => {
  p.kill("SIGTERM");
  setTimeout(() => p.kill("SIGKILL"), 2000).unref();
};
export async function run(
  cmd: string,
  args: string[],
  o: { cwd: string; env?: Record<string, string>; signal: AbortSignal; ms: number },
) {
  const l = await launch(cmd, args, { dir: o.cwd, env: o.env });
  return new Promise<{ code: number | null; by: string | null; out: string; late: boolean; full?: boolean }>((done) => {
    const p = spawn(l.file, l.args, {
      cwd: o.cwd,
      detached: true,
      env: l.env,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let out = "";
    let late = false;
    const kill = () => ended(p);
    const t = setTimeout(() => {
      late = true;
      kill();
    }, o.ms);
    o.signal.addEventListener("abort", kill);
    for (const s of [p.stdout, p.stderr])
      s.on("data", (d) => {
        if (out.length < 200_000) out += d;
      });
    p.on("error", (e) => {
      clearTimeout(t);
      done({ code: 127, by: null, out: String(e.message), late });
    });
    p.on("close", (code, by) => {
      clearTimeout(t);
      done({ ...howItEnded(l.report(), code, by), out, late });
    });
  });
}

const compiling: typeof run = (cmd, args, o) =>
  steady(
    basename(cmd),
    () => run(cmd, args, o),
    (r) => r.out,
    o.signal,
  );
const FLAGS = ["-g", "-O0", "-Wall", "-Wextra", "-Wno-unused-function", "-fdiagnostics-color=never"];
/** Tests in C++ include the reader's file (YOURS), so that they can use its classes and types. Those in C are linked with it. */
async function buildCpp(
  at: string,
  w: Pick<Work, "dir" | "path" | "signal">,
): Promise<{ exe: string } | Partial<Checked>> {
  const cc = which("g++") || which("clang++");
  if (!cc) return { broken: "There is no C++ compiler here." };
  const entry = inside(w.dir, w.path);
  const folder = dirname(entry);
  const exe = join(at, "check");
  const flags = ["-std=gnu++23", ...FLAGS];
  const rest = program(entry, w.dir).files.slice(1);
  const [mine, all] = await Promise.all([
    compiling(cc, [...flags, "-fsyntax-only", basename(entry)], { cwd: folder, signal: w.signal, ms: 30_000 }),
    compiling(
      cc,
      [
        ...flags,
        "-w",
        "-fmax-errors=3",
        "-I" + join(root, "native/include"),
        "-I" + at,
        "-I" + folder,
        `-DYOURS="${entry}"`,
        "-o",
        exe,
        "tests.cpp",
        ...rest,
        "-pthread",
      ],
      { cwd: at, signal: w.signal, ms: 60_000 },
    ),
  ]);
  if (mine.code) return uncompiled(fromText(mine.out, new Files(w.dir, folder)), mine.out);
  if (all.code) {
    const why = /error: (.+)/.exec(all.out)?.[1] ?? /undefined reference to `(.+?)'/.exec(all.out)?.[0];
    return {
      broken: why
        ? `The tests cannot use your file yet: ${why.replace(/[‘’`']/g, "`")}.`
        : all.out.replaceAll(at + "/", "").slice(0, 2000),
    };
  }
  return { exe };
}
/** The compiler does not take the reader's file. */
const uncompiled = (problems: Problem[], text: string) => ({ problems, broken: unbuilt({ problems, text }) });
/** Tests in Rust are a module at the end of a copy of the reader's file, so that they see what is private and lines keep their
    numbers. The copy is a library, whose main nobody calls. */
async function buildRust(
  at: string,
  w: Pick<Work, "dir" | "path" | "signal">,
): Promise<{ exe: string } | Partial<Checked>> {
  const rustc = which("rustc");
  if (!rustc) return { broken: "There is no Rust compiler here." };
  const entry = inside(w.dir, w.path);
  const folder = dirname(entry);
  const compile = (cwd: string, ...args: string[]) =>
    compiling(rustc, ["--edition", "2024", "-g", "-A", "warnings", "--error-format=json", ...args], {
      cwd,
      signal: w.signal,
      ms: 30_000,
    });
  const ours = '#[macro_use]\n#[path = "check.rs"]\nmod __check;\n#[path = "tests.rs"]\npub mod __tests;\n';
  writeFileSync(join(at, "yours.rs"), `${readFileSync(entry, "utf8")}\n${ours}`);
  writeFileSync(join(at, "main.rs"), "fn main() {\n    yours::__tests::__run()\n}\n");
  cpSync(join(root, "native/include/check.rs"), join(at, "check.rs"));
  // Panics and debug information name the reader's file, not the copy.
  const both = await compile(at, "--crate-type=lib", `--remap-path-prefix=yours.rs=${entry}`, "yours.rs");
  if (both.code) {
    // By itself, the reader's file shows whether the mistake is in it or in what the tests find there.
    const mine = await compile(folder, "--crate-type=lib", "--emit=metadata", "--out-dir", at, basename(entry));
    if (mine.code) {
      const { problems, text } = fromRust(mine.out, new Files(w.dir, folder));
      return uncompiled(problems, text);
    }
    const { problems, text } = fromRust(both.out, new Files(at));
    return { broken: `The tests cannot use your file yet: ${problems[0]?.message ?? text.slice(0, 2000)}.` };
  }
  const exe = join(at, "check");
  const link = await compile(at, "-o", exe, "--extern", "yours=libyours.rlib", "main.rs");
  return link.code ? { broken: fromRust(link.out, new Files(at)).text.slice(0, 2000) } : { exe };
}
/** Runs each test in a process of its own, as check.h does for C. */
async function runRust(exe: string, at: string, w: Work): Promise<Result[]> {
  const results: Result[] = [];
  const names = (await run(exe, [], { cwd: at, signal: w.signal, ms: 5000 })).out.split("\n").filter(Boolean);
  let patience = 5000;
  for (const id of names) {
    const began = performance.now();
    const end = join(at, `${id}.ok`);
    const env = { CHECK_ONLY: id, CHECK_OUT: end, RUST_BACKTRACE: "0" };
    const r = await run(exe, [], { cwd: at, env, signal: w.signal, ms: patience });
    const res: Result = { name: spoken(id), id, ok: existsSync(end) && !r.code, ms: performance.now() - began };
    const [told, call, got, want] =
      /\u0001([^\u0001]*)\u0001(?:([^\u0001]*)\u0001([^\u0001]*)\u0001)?\n/.exec(r.out) ?? [];
    const panic = fromPanic(r.out, new Files(w.dir), "rust")?.crash;
    if (r.late) {
      res.ok = false;
      res.message = "It did not come to an end.";
      patience = 1000;
    } else if (r.full) res.message = FULL;
    else if (told) Object.assign(res, got === undefined ? { asserted: call } : { call, op: "==", got, want });
    else if (!res.ok && panic) {
      Object.assign(res, { error: panic.what, message: panic.why });
      if (panic.path) res.own = { path: panic.path, line: panic.line! };
    } else if (/has overflowed its stack/.test(r.out))
      Object.assign(res, {
        error: "Stack overflow",
        message: "Your functions called each other until the stack was full.",
      });
    else if (r.by) Object.assign(res, { error: r.by, message: means[r.by] ?? `Stopped by ${r.by}.` });
    else if (!res.ok) res.message = `Your code ended the program with status ${r.code}.`;
    const said = r.out.replace(told ?? "", "").replace(/\n?^thread '.*panicked at [\s\S]*?\nnote: .*\n/m, "");
    if (said.trim()) res.out = said;
    results.push(res);
  }
  return results;
}
/** Builds the tests of a C file together with it, in a folder of their own. */
async function build(
  file: string,
  at: string,
  w: Pick<Work, "dir" | "path" | "signal">,
): Promise<{ exe: string } | Partial<Checked>> {
  if (extname(file) === ".cpp") return buildCpp(at, w);
  if (extname(file) === ".rs") return buildRust(at, w);
  const cc = which("gcc") || which("clang");
  const flags = ["-std=gnu17", ...FLAGS];
  if (!cc) return { broken: "There is no C compiler here." };
  const entry = inside(w.dir, w.path);
  const folder = dirname(entry);
  const exe = join(at, "check");
  // The reader's main steps aside for the one of the tests. Their file is compiled first, so that its mistakes are theirs and the tests' are ours.
  // The files it needs come along, as they do when it runs.
  const parts = program(entry, w.dir).files.filter((f) => f.endsWith(".c"));
  const mine = await compiling(
    cc,
    [
      ...flags,
      "-Dmain=your_main",
      ...(parts.length > 1 ? ["-r", "-nostdlib"] : ["-c"]),
      "-o",
      join(at, "yours.o"),
      ...parts.map((f) => relative(folder, f)),
    ],
    { cwd: folder, signal: w.signal, ms: 30_000 },
  );
  const files = new Files(w.dir, folder);
  if (mine.code) return uncompiled(fromText(mine.out, files), mine.out);
  const more = readdirSync(at).filter((f) => f.endsWith(".c") && f !== "tests.c");
  const link = await compiling(
    cc,
    [
      ...flags,
      "-w",
      "-I" + join(root, "native/include"),
      "-I" + at,
      "-I" + folder,
      "-o",
      exe,
      "tests.c",
      ...more,
      "yours.o",
      "-lm",
      "-pthread",
    ],
    { cwd: at, signal: w.signal, ms: 30_000 },
  );
  if (link.code) {
    const need = [...new Set([...link.out.matchAll(/undefined reference to `(\w+)'/g)].map((m) => m[1]))];
    const twice = /multiple definition of `(\w+)'/.exec(link.out)?.[1];
    return {
      broken: need.length
        ? `The tests call ${need
            .slice(0, 6)
            .map((n) => "`" + n + "`")
            .join(", ")}, which ${need.length > 1 ? "are" : "is"} not in your file yet.`
        : twice
          ? `\`${twice}\` is defined twice.`
          : link.out.replaceAll(at + "/", "").slice(0, 2000),
    };
  }
  return { exe };
}
const folderOf = (file: string) => {
  const at = mkdtempSync(join(tmpdir(), "ocsr-check-"));
  cpSync(dirname(file), at, {
    recursive: true,
    filter: (p) =>
      !/^(reference|start\.\w+|about\.md|cases\.json|(starter|solution)\.\w+|exercise\.md|material\.txt)$/.test(
        basename(p),
      ),
  });
  // What several tests in Python share, such as connections to the reader's server.
  if (extname(file) === ".py") cpSync(join(root, "content/tests/lib"), at, { recursive: true });
  return at;
};
/** One C test, ready to run by itself under a recorder. */
export async function alone(file: string, id: string, w: Pick<Work, "dir" | "path" | "signal">) {
  const at = folderOf(file);
  const b = await build(file, at, w);
  const end = () => wipe(at);
  if (!("exe" in b)) {
    end();
    return { broken: (b as Partial<Checked>).broken!, end };
  }
  return { exe: b.exe, cwd: at, env: { CHECK_ONLY: id }, end };
}

export async function unit(file: string, w: Work): Promise<Checked> {
  const t0 = performance.now();
  const out: Checked = { kind: "tests", path: w.path, ...w.base, results: [], passed: 0, total: 0, ms: 0 };
  const entry = inside(w.dir, w.path);
  const at = folderOf(file);
  try {
    if (extname(file) === ".py") {
      // black box: the program is built the usual way, and the tests start it
      const b = await w.runs.build(w.workspace, { path: w.path }, w.signal);
      if (!b.ok)
        return {
          ...out,
          problems: b.problems,
          broken: unbuilt(b),
        };
      const args = b.args.map((a) => (!isAbsolute(a) && existsSync(join(b.cwd, a)) ? join(b.cwd, a) : a));
      return await w.pytest(at, "tests.py", ["tests.py"], {
        PROGRAM: JSON.stringify([b.file, ...args]),
        SOURCE: entry,
      });
    }
    const b = await build(file, at, w);
    if (!("exe" in b)) return { ...out, ...b };
    const exe = b.exe as string;
    if (extname(file) === ".rs") {
      const results = await runRust(exe, at, w);
      const passed = results.filter((x) => x.ok).length;
      return { ...out, results, passed, total: results.length, ms: performance.now() - t0 };
    }
    const results = join(at, "results.jsonl");
    const python = w.boxed ? which("python3") : "";
    if (w.boxed && !python) return { ...out, broken: "It takes Python 3 on this machine to run this safely." };
    const [file_, args] = w.boxed ? [python, ["-I", join(import.meta.dirname, "box.py"), "--run", at, exe]] : [exe, []];
    const r = await run(file_, args, { cwd: at, env: { CHECK_OUT: results }, signal: w.signal, ms: 120_000 });
    const said = existsSync(results)
      ? readFileSync(results, "utf8")
          .split("\n")
          .filter(Boolean)
          .flatMap((l) => {
            try {
              return [JSON.parse(l)];
            } catch {
              return [];
            }
          })
      : [];
    out.total = said[0]?.count ?? 0;
    for (const t of said.slice(1)) {
      const s = SIGNALS[t.signal] ?? (t.signal ? `signal ${t.signal}` : "");
      const res: Result = { name: spoken(t.test), id: t.test, ok: t.ok, ms: t.ms, out: t.out || undefined };
      if (!t.ok)
        Object.assign(
          res,
          t.late
            ? { message: "It did not come to an end." }
            : s
              ? { error: s, message: means[s] ?? `Stopped by ${s}.` }
              : t.why
                ? {
                    asserted: t.why.op ? undefined : t.why.asserted,
                    call: t.why.op ? t.why.asserted : undefined,
                    op: t.why.op,
                    got: t.why.got,
                    want: t.why.want,
                  }
                : { message: `Your code ended the program with status ${t.exit}.` },
        );
      out.results.push(res);
    }
    // They end together when there is no more memory for them.
    if (r.full) out.results.push({ name: "The next test", id: "end", ok: false, message: FULL });
    out.passed = out.results.filter((x) => x.ok).length;
    out.total ||= out.results.length;
    out.ms = performance.now() - t0;
    return out;
  } finally {
    wipe(at);
  }
}
