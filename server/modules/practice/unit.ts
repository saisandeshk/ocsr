// Tests that call the reader's own functions, or talk to their program: content/tests/<exercise>/tests.c, tests.cpp or tests.py.
import { spawn } from "node:child_process";
import { cpSync, existsSync, mkdtempSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, extname, isAbsolute, join, relative } from "node:path";
import type { Checked, Result } from "../../../shared/practice.ts";
import { root } from "../../config.ts";
import { inside } from "../../http.ts";
import type { Pythons } from "../../python.ts";
import { program } from "../run/belong.ts";
import { fromText, Files } from "../run/problems.ts";
import { which } from "../run/guard.ts";
import type { Run } from "../run/index.ts";

type Work = {
  workspace: string;
  dir: string;
  path: string;
  base: Partial<Checked>;
  runs: Run;
  pythons: Pythons;
  signal: AbortSignal;
  pytest: (dir: string, path: string, files: string[], env: Record<string, string>) => Promise<Checked>;
};
const spoken = (s: string) => s.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
const SIGNALS: Record<number, string> = {
  6: "SIGABRT",
  7: "SIGBUS",
  8: "SIGFPE",
  9: "SIGKILL",
  11: "SIGSEGV",
  4: "SIGILL",
  13: "SIGPIPE",
  15: "SIGTERM",
};
const means: Record<string, string> = {
  SIGSEGV: "Your code read or wrote memory that is not its own.",
  SIGABRT: "Your code was stopped by abort: a failed assert, or a heap that was damaged.",
  SIGFPE: "Your code divided a whole number by zero.",
  SIGBUS: "Your code reached for an address that cannot be.",
};
const run = (
  cmd: string,
  args: string[],
  o: { cwd: string; env?: Record<string, string>; signal: AbortSignal; ms: number },
) =>
  new Promise<{ code: number | null; out: string; late: boolean }>((done) => {
    const p = spawn(cmd, args, {
      cwd: o.cwd,
      detached: true,
      env: { ...process.env, ...o.env },
      stdio: ["ignore", "pipe", "pipe"],
    });
    let out = "";
    let late = false;
    const kill = () => {
      try {
        process.kill(-p.pid!, "SIGKILL");
      } catch {}
    };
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
      done({ code: 127, out: String(e.message), late });
    });
    p.on("close", (code) => {
      clearTimeout(t);
      done({ code, out, late });
    });
  });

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
    run(cc, [...flags, "-fsyntax-only", basename(entry)], { cwd: folder, signal: w.signal, ms: 30_000 }),
    run(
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
  if (mine.code)
    return {
      problems: fromText(mine.out, new Files(w.dir, folder)),
      broken: "It does not compile yet. The Problems panel says where.",
    };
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
/** Builds the tests of a C file together with it, in a folder of their own. */
async function build(
  file: string,
  at: string,
  w: Pick<Work, "dir" | "path" | "signal">,
): Promise<{ exe: string } | Partial<Checked>> {
  if (extname(file) === ".cpp") return buildCpp(at, w);
  const cc = which("gcc") || which("clang");
  const flags = ["-std=gnu17", ...FLAGS];
  if (!cc) return { broken: "There is no C compiler here." };
  const entry = inside(w.dir, w.path);
  const folder = dirname(entry);
  const exe = join(at, "check");
  // The reader's main steps aside for the one of the tests. Their file is compiled first, so that its mistakes are theirs and the tests' are ours.
  // The files it needs come along, as they do when it runs.
  const parts = program(entry, w.dir).files.filter((f) => f.endsWith(".c"));
  const mine = await run(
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
  if (mine.code)
    return { problems: fromText(mine.out, files), broken: "It does not compile yet. The Problems panel says where." };
  const more = readdirSync(at).filter((f) => f.endsWith(".c") && f !== "tests.c");
  const link = await run(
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
    filter: (p) => !/^(reference|start\.\w+|about\.md|cases\.json)$/.test(basename(p)),
  });
  // What several tests in Python share, such as connections to the reader's server.
  if (extname(file) === ".py") cpSync(join(root, "content/tests/lib"), at, { recursive: true });
  return at;
};
/** One C test, ready to run by itself under a recorder. */
export async function alone(file: string, id: string, w: Pick<Work, "dir" | "path" | "signal">) {
  const at = folderOf(file);
  const b = await build(file, at, w);
  const end = () => rmSync(at, { recursive: true, force: true });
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
          broken: b.message || "It does not build yet. The Problems panel says why.",
        };
      const args = b.args.map((a) => (!isAbsolute(a) && existsSync(join(b.cwd, a)) ? join(b.cwd, a) : a));
      return await w.pytest(at, "tests.py", ["tests.py"], {
        PROGRAM: JSON.stringify([b.file, ...args]),
        SOURCE: entry,
      });
    }
    const b = await build(file, at, w);
    if (!("exe" in b)) return { ...out, ...b };
    const results = join(at, "results.jsonl");
    const exe = b.exe as string;
    const r = await run(exe, [], { cwd: at, env: { CHECK_OUT: results }, signal: w.signal, ms: 120_000 });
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
    void r;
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
    out.passed = out.results.filter((x) => x.ok).length;
    out.total ||= out.results.length;
    out.ms = performance.now() - t0;
    return out;
  } finally {
    rmSync(at, { recursive: true, force: true });
  }
}
