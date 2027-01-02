// Checks someone's work: the tests of a problem, the cases of an exercise, test files of their own.
// GET /api/check/:workspace?path=… says whether there is something to check a file with; POST does it.
import { execFile, spawn, type ChildProcess } from "node:child_process";
import { randomUUID } from "node:crypto";
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  statSync,
  writeFileSync,
} from "node:fs";
import type { IncomingMessage, ServerResponse } from "node:http";
import { tmpdir } from "node:os";
import { basename, dirname, isAbsolute, join, posix } from "node:path";
import type { Case, Doc } from "../../../shared/types.ts";
import type { Checkable, Checked, OwnCase, Result } from "../../../shared/practice.ts";
import type { App } from "../../app.ts";
import { home, root } from "../../config.ts";
import { Fail, inside } from "../../http.ts";
import { odd, wipe } from "../../plain.ts";
import { imports } from "../../../shared/python.ts";
import { importsOf, looking, type Pythons } from "../../python.ts";
import { ranHere } from "../../ran.ts";
import type { Content } from "../content/index.ts";
import { dataOf, referencesOf } from "../content/library.ts";
import type { Hunts } from "../hunts/index.ts";
import type { Ask } from "../../../shared/trace/protocol.ts";
import type { MadeLang } from "../../../shared/made.ts";
import type { Again } from "../learn/again.ts";
import { nameOf, placeOf as placeOfLab } from "../../../shared/labs.ts";
import type { LabAt } from "../content/labs.ts";
import type { Labs } from "../labs/index.ts";
import type { Maker } from "../made/index.ts";
import type { Progress } from "../progress.ts";
import { unbuilt } from "../run/build.ts";
import { Files, fromPython } from "../run/problems.ts";
import { CALM, EVERYBODY, held, launch, room, words } from "../run/guard.ts";
import type { Run } from "../run/index.ts";
import { gather } from "../run/shapes.ts";
import type { Workspaces } from "../workspaces.ts";
import { growth, judged, single } from "./judged.ts";
import { Results } from "./kept.ts";
import { layOut, opened, printOf, under } from "./lab.ts";
import { hasTests, langs } from "./langs.ts";
import { alone, ended, FULL, howItEnded, unit } from "./unit.ts";

/** Tests that could not even begin: the mistake that stopped them, in the reader's own file or in what the tests ask of it. */
function unloaded(broken: string, cause: string | undefined, tests: string[], own: Files): Partial<Checked> {
  const f = cause ? fromPython(cause, own) : null;
  if (!f?.crash.path) return { broken };
  const { what, why, path } = f.crash;
  const asked = /^module '([\w.]+)' has no attribute '(\w+)'|^cannot import name '(\w+)' from '([\w.]+)'/.exec(
    why ?? "",
  );
  if (asked && tests.includes(basename(path)))
    return {
      broken: `The tests ask for \`${asked[2] ?? asked[3]}\`, and \`${asked[1] ?? asked[4]}.py\` has no such name.`,
    };
  return {
    broken: `\`${basename(path)}\` cannot be loaded yet. ${what}${why ? `: ${why}` : ""}`,
    problems: f.problems,
  };
}

/** Why the tests of a lab could not begin, in its last words: a mistake of the compiler has said it all by itself. */
function cannot(said: string, at: string) {
  const lines = said
    .replaceAll(at + "/target/", "")
    .replaceAll(at + "/", "")
    .trim()
    .split("\n");
  const last = lines.at(-1)!.replace(/^(?:\w+\.)*DoesNotBuild: /, "");
  const missing = /^ModuleNotFoundError: No module named '([\w.]+)'/.exec(last)?.[1];
  const absent = /^ImportError: cannot import name '(\w+)' from '([\w.]+)'/.exec(last);
  return missing
    ? `The tests ask for \`${missing}\`, and there is no such module yet.`
    : absent
      ? `The tests ask for \`${absent[1]}\`, and \`${absent[2]}\` has no such name yet.`
      : last || said;
}

/** A Python that has pytest and numpy in its head and answers in a fork of itself. One for each interpreter, gone after ten quiet minutes. */
class Warm {
  private p: ChildProcess | null = null;
  private jobs = new Map<string, (m: any) => void>();
  private rest = "";
  private python: string;
  missing = false;
  constructor(python: string) {
    this.python = python;
  }
  private start() {
    if (this.p) return this.p;
    const p = (this.p = spawn(...held(this.python, ["-u", join(import.meta.dirname, "pytester.py")]), {
      stdio: ["pipe", "pipe", "ignore"],
      detached: true,
      env: {
        ...process.env,
        PYTHONDONTWRITEBYTECODE: "1",
        MPLBACKEND: "Agg",
        OMP_NUM_THREADS: "2",
        ...CALM,
      },
    }));
    p.stdout!.on("data", (d) => {
      const l = (this.rest + d).split("\n");
      this.rest = l.pop()!;
      for (const x of l) {
        let m: any;
        try {
          m = JSON.parse(x);
        } catch {
          continue;
        }
        if (m.missing) {
          this.missing = true;
          continue;
        }
        this.jobs.get(m.id)?.(m);
      }
    });
    p.on("exit", () => {
      if (this.p === p) this.p = null;
      for (const f of this.jobs.values()) f({ done: -1, gone: true });
      this.jobs.clear();
    });
    p.on("error", () => {});
    p.stdin!.on("error", () => {});
    return p;
  }
  warm() {
    this.start();
  }
  run(
    o: {
      dir: string;
      files: string[];
      own: string[];
      /** Files that are not the reader's, among those that the tests are about. */ given?: string[];
      limit?: number;
      env?: Record<string, string>;
      /** They may read Python and its libraries, and nothing else of this machine. */ boxed?: boolean;
      /** More folders with modules of the project, and the outermost that belongs to it. */ above: string[];
      top: string;
      /** Where they are started, when that is not the folder of the tests. */ cwd?: string;
      /** How many kilobytes it may take, with all that it starts. */ most: number;
    },
    on: (m: any) => void,
    signal?: AbortSignal,
  ): Promise<any> {
    const id = randomUUID().slice(0, 8);
    const p = this.start();
    return new Promise((done) => {
      this.jobs.set(id, (m) => {
        if (m.done !== undefined) {
          this.jobs.delete(id);
          done(m);
        } else on(m);
      });
      p.stdin!.write(JSON.stringify({ id, ...o }) + "\n");
      signal?.addEventListener("abort", () => p.stdin!.write(JSON.stringify({ stop: id }) + "\n"));
    });
  }
  /** With nobody to ask it anything it ends by itself, and first what it has running. */
  end() {
    this.p?.stdin!.end();
    this.p = null;
  }
}

const box = join(import.meta.dirname, "box.py");
/** The files that an answer can be written in. */
const CODE = /\.(c|cpp|rs|py|zig|go|js|ts|java|sh|sql)$/;
const absent = (missing: string[]) =>
  `${new Intl.ListFormat("en-GB").format(missing)} ${missing.length > 1 ? "are" : "is"} not installed here.`;
/** One test or case, ready to be run again on its own, so that it can be watched. `end` clears up after it. */
type Watched = (Ask & { do: "record" })["test"];
export type Trial = { end: () => void } & (
  | { kind: "program"; args?: string; stdin: string; cwd?: string }
  | { kind: "pytest"; python: string; env: Record<string, string>; folder: string; id: string }
  | { kind: "built"; exe: string; cwd: string; env: Record<string, string> }
);

/** What a program has left where a file was asked for. There may be anything, or something that nobody may read. */
function left(p: string): { text?: string; what?: string; why?: string } {
  const s = statSync(p, { throwIfNoEntry: false });
  if (!s) return { what: "(no such file)" };
  if (s.isDirectory()) return { what: "(a folder)" };
  if (!s.isFile()) return { what: `(${odd(p)})` };
  if (s.size > 8 << 20) return { what: `(${s.size.toLocaleString("en")} bytes)` };
  try {
    return { text: readFileSync(p, "utf8") };
  } catch {
    const mode = (s.mode & 0o7777).toString(8).padStart(4, "0");
    return {
      what: `(nobody may read it: its permissions are ${mode})`,
      why: "Not even you may read this file. When open makes one, its permissions are the third argument, such as 0644.",
    };
  }
}

/** Ends when whoever asked does not wait any more. */
function gone({ req, res }: { req: IncomingMessage; res: ServerResponse }) {
  const stop = new AbortController();
  for (const x of [req, res]) x.on("close", () => !res.writableEnded && stop.abort());
  return stop.signal;
}

export default function (app: App) {
  // A program that crashes would start the system's crash reporter, which takes a second each time. A core limit of one
  // byte is how the kernel is told not to, and all that we start inherits it.
  if (process.platform === "linux") execFile("prlimit", ["--core=1:", "--pid", String(process.pid)], () => {});
  const spaces = app.use<Workspaces>("workspaces");
  const lib = app.use<Content>("content");
  const runs = app.use<Run>("run");
  const pythons = app.use<Pythons>("pythons");
  const results = new Results(app.store);
  results.clean((id) => existsSync(join(home, "workspaces", id)));
  const warm = new Map<string, Warm>();
  const of = (python: string) => {
    let w = warm.get(python);
    if (!w) warm.set(python, (w = new Warm(python)));
    return w;
  };
  app.onClose(() => {
    for (const w of warm.values()) w.end();
  });

  const made = () => app.use<Maker>("made");
  /** Tests that nobody has read before they ran here, and the code they are for, stay in a box (box.py). */
  const boxed = (ref?: string | null) => !!ref?.startsWith("made/");
  /** The exercise or problem a file is the answer to, by the folder it was started in. */
  function refOf(path: string): string | null {
    const [top, name, file] = path.split("/");
    if (top === "practice" && name)
      return (
        ["", "problem-"].map((p) => `trentorch/${p}${name}`).find((r) => lib.index.trentorch?.problems[r]) ??
        (made().has("made/" + name) ? "made/" + name : null)
      );
    if (top !== "projects" || !file) return null;
    const step = file.replace(/\.\w+$/, "");
    const refs = Object.keys({ ...lib.index.oser?.refs, ...lib.index.own?.refs });
    return (
      refs.find((r) =>
        step === "main" ? /^\w+\/[^/]+$/.test(r) && r.endsWith(`/${name}`) : r.endsWith(`/${name}/${step}`),
      ) ?? null
    );
  }
  /** The other way round: the folder of an answer in any workspace, and what its file is called there. */
  const placeOf = (ref: string) => {
    const [from, name, step = "main"] = ref.split("/");
    const at = ["trentorch", "made"].includes(from)
      ? ["practice", name.replace(/^problem-/, ""), "solution"]
      : ["projects", name, step];
    return { folder: at.slice(0, 2).join("/"), file: (f: string) => f.replace(CODE, "") === at[2] && CODE.test(f) };
  };
  /** Tests we wrote for exercises that came without: content/tests/<exercise>/. */
  const ours = (ref: string) => {
    if (boxed(ref)) return made().tests(ref);
    const d = join(root, "content/tests", ref);
    return existsSync(d) ? d : null;
  };
  const python = (f: string) => /\.py$/.test(f);
  const isTest = (f: string) => /^test_.*\.py$|_test\.py$/.test(f);

  async function what(
    dir: string,
    path: string,
  ): Promise<(NonNullable<Checkable> & { doc?: Doc; files?: string[]; unit?: string[]; at?: LabAt }) | null> {
    const folder = dirname(inside(dir, path));
    const name = basename(path);
    // Tests that the reader has written for a lab are run by themselves, as anywhere.
    const lab = app.use<Labs>("labs").at(basename(dir), path);
    if (lab && (!isTest(name) || opened(lab, path)))
      return {
        kind: "tests",
        ref: lab.ref,
        title: `${nameOf(lab.id)}, ${lab.title}`,
        lab: {
          ref: lab.ref,
          tests: !!lab.visible && !lab.gpu,
          under: under(lab),
          file: app.use<Labs>("labs").opens(basename(dir), lab)[0],
        },
        at: lab,
      };
    // A program with a mistake is held to the tests of the exercise it was made from, but it is not the reader's answer to that.
    const hunt = app.use<Hunts>("hunts").at(path);
    const ref = hunt?.ref ?? refOf(path);
    const doc = ref ? await lib.doc(ref).catch(() => null) : null;
    const about = hunt
      ? { hunt: hunt.id, title: hunt.title }
      : doc
        ? { ref: ref!, title: doc.title, solution: doc.kind === "problem" || referencesOf(ref!).length > 0 }
        : {};
    if (existsSync(join(folder, "tests.py")) && (name === "tests.py" || /^solution\./.test(name)))
      return { kind: "tests", ...about, files: ["tests.py"] };
    if (isTest(name)) return { kind: "tests", files: [name] };
    const own = ref && ours(ref);
    if (own) {
      const files = readdirSync(own)
        .filter((f) => /^tests\.\w+$/.test(f))
        .sort()
        .map((f) => join(own, f));
      const more = existsSync(join(own, "cases.json"))
        ? { doc: { ...doc!, cases: JSON.parse(readFileSync(join(own, "cases.json"), "utf8")) as Case[] } }
        : {};
      if (files.length) return { kind: "tests", ...about, unit: files, ...more };
      if (more.doc) return { kind: "cases", ...about, ...more };
    }
    if (doc?.cases?.length) return { kind: "cases", ...about, doc };
    if (python(name) && existsSync(folder)) {
      const stem = name.slice(0, -3);
      const files = readdirSync(folder).filter(
        (f) => isTest(f) && imports(readFileSync(join(folder, f), "utf8")).includes(stem),
      );
      if (files.length) return { kind: "tests", files };
    }
    if (hasTests(inside(dir, path), dir)) return { kind: "tests", langs: true };
    return null;
  }

  /** The answer to a problem with cases, for all that can be said about it beside its tests. In a hunt the reader is to find that out. */
  async function answer(dir: string, path: string, w: { ref?: string; hunt?: string }) {
    const judging = w.ref && !w.hunt ? lib.judging(w.ref) : null;
    const at = posix.join(posix.dirname(path), "solution.py");
    const file = inside(dir, at);
    if (!judging || !existsSync(file)) return null;
    const { python, missing, above } = await pythons.pick(dirname(file), importsOf(file), dir);
    return missing.length ? null : { python, above, file, path: at, judging };
  }

  async function pytest(
    dir: string,
    path: string,
    files: string[],
    base: Partial<Checked>,
    signal: AbortSignal,
    env?: Record<string, string>,
    closed = false,
    seen: (t?: Result) => void = () => {},
  ): Promise<Checked> {
    const folder = dirname(inside(dir, path));
    const here = readdirSync(folder);
    // The checks of an exercise load the solution by its place, without naming it.
    const loaded = here.includes("_load.py") ? here.filter((f) => python(f) && !isTest(f)) : [basename(path)];
    const mods = [...files, "conftest.py", ...loaded].flatMap((f) => importsOf(join(folder, f)));
    const { python: py, missing, above } = await pythons.pick(folder, [...new Set(["pytest", ...mods])], dir);
    const out: Checked = { kind: "tests", path, ...base, results: [], passed: 0, total: 0, ms: 0 };
    const unknown = missing.filter((m) => !pythons.offers(m));
    if (missing.length)
      return {
        ...out,
        missing,
        broken: absent(missing),
        ...(unknown.length ? { unknown: { names: unknown, command: pythons.command(missing, folder, dir) } } : {}),
      };
    const place = (p?: { path: string; line: number }) =>
      p && { path: posix.join(posix.dirname(path), p.path), line: p.line };
    const end = await of(py).run(
      {
        dir: folder,
        files,
        own: here.filter(
          (f) => python(f) && !files.includes(f) && !/^(_load|conftest|cases_runtime|sql_runtime)\.py$/.test(f),
        ),
        limit: 60,
        env,
        // In the box there is only this folder.
        above: closed ? [] : above,
        top: closed ? folder : dir,
        most: room(),
        boxed: closed,
      },
      (m) => {
        if (m.count !== undefined) {
          out.total = m.count;
          seen();
        }
        if (m.test) {
          out.results.push({ ...m.test, at: place(m.test.at), own: place(m.test.own), from: place(m.test.from) });
          seen(out.results.at(-1)!);
        }
        if (m.broken) Object.assign(out, unloaded(m.broken, m.cause, files, new Files(dir, folder)));
        if (m.shapes?.length) out.shapes = gather(m.shapes, new Files(dir, folder));
      },
      signal,
    );
    out.ms = end.ms ?? 0;
    out.passed = out.results.filter((r) => r.ok).length;
    out.total = Math.max(out.total, out.results.length);
    if (end.done === -1 && !signal.aborted) {
      const n = out.results.length;
      out.results.push({
        name: n < out.total ? "The next test" : "Your code",
        id: "end",
        ok: false,
        message: end.full
          ? FULL
          : end.late
            ? "It did not come to an end within a minute."
            : end.signal
              ? `Python itself was stopped by signal ${end.signal}.`
              : "Python stopped before the tests were done.",
      });
    }
    return out;
  }

  /** The open tests of a lab, on a copy of what the reader has written for it. */
  async function lab(dir: string, x: LabAt, base: Partial<Checked>, signal: AbortSignal): Promise<Checked> {
    const labs = app.use<Labs>("labs");
    const path = placeOfLab(x.id);
    const out: Checked = { kind: "tests", path, ...base, results: [], passed: 0, total: 0, ms: 0 };
    const { python: py, env } = await labs.setting(x.course);
    const l = layOut(dir, x, labs.folder(x));
    try {
      const place = (p?: { path: string; line: number }) => {
        const file = p && l.home(p.path);
        return file ? { path: file, line: p.line } : undefined;
      };
      const end = await of(py).run(
        {
          dir: l.tests,
          files: l.files,
          own: [],
          given: l.given,
          limit: x.limit,
          env: { ...env, ...l.env },
          above: [join(l.at, "target"), l.at, env.PYTHONPATH],
          top: l.at,
          cwd: l.at,
          most: room(),
        },
        (m) => {
          if (m.count !== undefined) out.total = m.count;
          if (m.test)
            out.results.push({ ...m.test, at: place(m.test.at), own: place(m.test.own), from: place(m.test.from) });
          if (m.broken) out.broken = cannot(m.cause ?? m.broken, l.at);
        },
        signal,
      );
      out.ms = end.ms ?? 0;
      out.passed = out.results.filter((r) => r.ok).length;
      out.total = Math.max(out.total, out.results.length);
      if (end.done === -1 && !signal.aborted && !out.broken)
        out.results.push({
          name: out.results.length < out.total ? "The next test" : "Your code",
          id: "end",
          ok: false,
          message: end.full
            ? FULL
            : end.late
              ? `The tests did not come to an end within ${x.limit} seconds.`
              : "The tests were stopped.",
        });
      return out;
    } finally {
      wipe(l.at);
    }
  }

  /** Programs that read and print: built once, run for every case in a folder of its own. */
  async function cases(
    workspace: string,
    dir: string,
    path: string,
    list: (Case | OwnCase)[],
    base: Partial<Checked>,
    signal: AbortSignal,
  ): Promise<Checked> {
    const t0 = performance.now();
    const b = await runs.build(workspace, { path }, signal);
    const out: Checked = {
      kind: "cases",
      path,
      ...base,
      results: [],
      passed: 0,
      total: list.length,
      ms: 0,
      problems: b.problems,
    };
    if (!b.ok) return { ...out, broken: unbuilt(b) };
    const args = b.args.map((a) => (!isAbsolute(a) && existsSync(join(b.cwd, a)) ? join(b.cwd, a) : a));
    const one = async (c: Case & OwnCase, i: number): Promise<Result> => {
      const at = mkdtempSync(join(tmpdir(), "ocsr-case-"));
      try {
        for (const [f, text] of Object.entries(c.files ?? {}))
          if (text !== null) {
            const p = inside(at, f);
            mkdirSync(dirname(p), { recursive: true });
            writeFileSync(p, text);
          }
        const l = await launch(b.file, [...args, ...words(c.args)], {
          dir: at,
          name: b.exe ? "./" + basename(path).replace(/\.\w+$/, "") : undefined,
          env: { ...b.env, PYTHONDONTWRITEBYTECODE: "1", NO_COLOR: "1" },
        });
        const t = performance.now();
        const r = await new Promise<{
          code: number | null;
          signal: string | null;
          out: Buffer;
          err: Buffer;
          late?: boolean;
          full?: boolean;
        }>((done) => {
          const p = spawn(l.file, l.args, { cwd: at, detached: true, env: l.env, stdio: ["pipe", "pipe", "pipe"] });
          const o: Buffer[] = [];
          const e: Buffer[] = [];
          let size = 0;
          let late = false;
          const kill = () => ended(p);
          const timer = setTimeout(() => {
            late = true;
            kill();
          }, 10_000);
          const stop = () => kill();
          signal.addEventListener("abort", stop);
          for (const [s, l] of [
            [p.stdout, o],
            [p.stderr, e],
          ] as const)
            s!.on("data", (d) => {
              l.push(d);
              size += d.length;
              if (size > 8 << 20) kill();
            });
          p.stdin!.on("error", () => {});
          p.stdin!.end(c.stdin ?? "");
          p.on("error", () => done({ code: 127, signal: null, out: Buffer.concat(o), err: Buffer.concat(e) }));
          p.on("close", (code, sig) => {
            clearTimeout(timer);
            signal.removeEventListener("abort", stop);
            const how = howItEnded(l.report(), code, sig);
            done({
              code: how.code,
              signal: how.by,
              out: Buffer.concat(o),
              err: Buffer.concat(e),
              late,
              full: how.full,
            });
          });
        });
        const said = r.out.toString();
        const res: Result = {
          name: c.name || `Case ${i + 1}`,
          id: String(i),
          ok: true,
          ms: performance.now() - t,
          args: c.args,
          stdin: c.stdin,
          out: r.err.toString().slice(-3000) || undefined,
        };
        const bad = (o: Partial<Result>) => Object.assign(res, { ok: false }, o);
        if (r.late)
          return bad({ message: "It did not come to an end within ten seconds.", got: said.slice(0, 4000) }) as Result;
        if (r.full) return bad({ message: FULL, got: said.slice(0, 4000) }) as Result;
        if (r.signal && (c.code === undefined || r.signal === "SIGSYS"))
          return bad({
            error: r.signal,
            message: r.signal === "SIGSYS" ? EVERYBODY : `Stopped by ${r.signal}.`,
            got: said.slice(0, 4000),
            want: c.stdout,
          }) as Result;
        if (c.stdout !== undefined && said !== c.stdout)
          return bad({
            op: "prints",
            got: said.slice(0, 20_000),
            want: c.stdout,
            message:
              said.trimEnd() === c.stdout.trimEnd()
                ? said.length < c.stdout.length
                  ? "Only the line break at the end is missing."
                  : "Only the end of the output differs, in blanks or line breaks."
                : undefined,
          }) as Result;
        if (c.lines) {
          const sorted = (l: string[]) => [...l].sort().join("\n");
          const got = said.replace(/\n$/, "").split("\n");
          if (sorted(got) !== sorted(c.lines))
            return bad({
              op: "prints, in any order",
              got: said.slice(0, 20_000),
              want: c.lines.join("\n") + "\n",
            }) as Result;
        }
        if (c.stderr !== undefined && r.err.toString() !== c.stderr)
          return bad({
            op: "says on standard error",
            got: r.err.toString().slice(0, 8000),
            want: c.stderr,
            out: undefined,
          }) as Result;
        if (c.code !== undefined && r.code !== c.code)
          return bad({ op: "ends with status", got: String(r.code ?? r.signal), want: String(c.code) }) as Result;
        for (const [f, text] of Object.entries(c.expect ?? {})) {
          const now = left(inside(at, f));
          if (now.text !== text)
            return bad({
              op: `leaves in ${f}`,
              got: now.text?.slice(0, 8000) ?? now.what,
              want: text,
              message: now.why,
            }) as Result;
        }
        return res;
      } finally {
        wipe(at);
      }
    };
    const queue = list.map((c, i) => [c, i] as const);
    const results: Result[] = [];
    await Promise.all(
      Array.from({ length: Math.min(6, queue.length) }, async () => {
        for (let x = queue.shift(); x && !signal.aborted; x = queue.shift())
          results[x[1]] = await one(x[0] as Case, x[1]);
      }),
    );
    out.results = results.filter(Boolean);
    out.passed = out.results.filter((r) => r.ok).length;
    out.ms = performance.now() - t0;
    return out;
  }

  async function check(workspace: string, path: string, own: OwnCase[] = [], signal: AbortSignal): Promise<Checked> {
    const dir = spaces.dir(workspace);
    const w = await what(dir, path);
    // What is checked, as it is now. It may be written on while the tests run.
    const code = w?.at
      ? printOf(dir, w.at)
      : w && existsSync(inside(dir, path))
        ? readFileSync(inside(dir, path), "utf8")
        : null;
    const base = w ? { ref: w.ref, hunt: w.hunt, title: w.title } : {};
    let r: Checked;
    if (w?.at) {
      if (!w.lab!.tests) throw new Fail(400, "This lab is judged by its own program.");
      r = await lab(dir, w.at, base, signal);
    } else if (w?.unit) {
      // Functions are tested first (tests.c), then the program they make (tests.py, cases.json). A case's id is its number, so that it can be watched like any other.
      const parts = [
        ...w.unit.map(
          (file) => () =>
            unit(file, {
              workspace,
              dir,
              path,
              base,
              boxed: boxed(w.ref),
              runs,
              pythons,
              pytest: (d, p, files, env) =>
                pytest(d, p, files, base, signal, env).then((x) => ({
                  ...x,
                  path,
                  results: x.results.map(({ at: _, own: __, ...t }) => t),
                })),
              signal,
            }),
        ),
        ...(w.doc?.cases?.length ? [() => cases(workspace, dir, path, w.doc!.cases!, base, signal)] : []),
      ];
      r = await parts[0]();
      for (const part of parts.slice(1)) {
        if (r.broken) break;
        const x = await part();
        r = {
          ...r,
          results: [...r.results, ...x.results],
          passed: r.passed + x.passed,
          total: r.total + x.total,
          ms: r.ms + x.ms,
          broken: x.broken && `The functions were tested, but not the whole program. ${x.broken}`,
          problems: x.problems,
          missing: x.missing,
        };
      }
    } else if (w?.langs) r = await langs({ workspace, dir, path, runs, signal });
    else if (w?.kind === "tests") {
      const tests = (signal: AbortSignal, seen?: (t?: Result) => void) =>
        pytest(dir, path, w.files!, base, signal, undefined, boxed(w.ref), seen);
      const a = await answer(dir, path, w);
      r = a ? await judged({ ...a, signal }, own, tests) : await tests(signal);
    } else {
      const list = [...(w?.doc?.cases ?? []), ...own];
      if (!list.length) throw new Fail(400, "There is nothing to check this file with yet. Add a case of your own.");
      r = await cases(workspace, dir, path, list, base, signal);
    }
    if (code !== null && !signal.aborted) results.keep(workspace, w?.at ? r.path : path, r, code);
    const good = !r.broken && r.passed === r.total && r.total > 0;
    if (good && r.hunt) app.use<Hunts>("hunts").passed(r.hunt, workspace);
    // A lab is passed with its hidden tests.
    if (good && r.ref && !w?.at) {
      app.use<Progress>("progress").mark(r.ref, "passed");
      r.again = app.use<Again>("again").passed(r.ref, workspace, path);
    }
    return r;
  }
  /** Tries the tests of an exercise that has just been made on some code for it, in an empty folder. */
  async function rehearse(dir: string, lang: MadeLang, code: string, tests: string, signal: AbortSignal) {
    if (lang === "python") {
      writeFileSync(join(dir, "solution.py"), code);
      writeFileSync(join(dir, "tests.py"), tests);
      const { python: py } = await pythons.pick(dir, ["pytest"]);
      // What would be refused is said before anything of it runs.
      for (const [f, text] of [
        ["solution", code],
        ["tests", tests],
      ]) {
        const why = await new Promise<string>((done) => {
          const p = execFile(py, ["-I", box, "--look"], (e, _, err) =>
            done(e ? err.trim() || "it cannot be read" : ""),
          );
          p.stdin!.on("error", () => {});
          p.stdin!.end(text);
        });
        if (why)
          return { broken: `Nothing was run, because of the ${f}: ${why}. That is not allowed here.` } as Checked;
      }
      return pytest(dir, "solution.py", ["tests.py"], {}, signal, undefined, true);
    }
    writeFileSync(join(dir, "solution.c"), code);
    mkdirSync(join(dir, "tests"));
    writeFileSync(join(dir, "tests/tests.c"), tests);
    return unit(join(dir, "tests/tests.c"), {
      workspace: "",
      dir,
      path: "solution.c",
      base: {},
      boxed: true,
      runs,
      pythons,
      pytest: () => Promise.reject(new Error("There is no Python in it.")),
      signal,
    });
  }
  async function trial(workspace: string, path: string, m: NonNullable<Watched>): Promise<Trial> {
    const { id, cases: own = [], input } = m;
    const dir = spaces.dir(workspace);
    const w = await what(dir, path);
    const a = input && w && (await answer(dir, path, w));
    if (a) return { kind: "pytest", python: a.python, env: looking(a.above), ...single(a.judging, a.file, input) };
    const folder = dirname(inside(dir, path));
    if (w?.unit && !/^\d+$/.test(id)) {
      const file = w.unit.find((f) => /\.(c|cpp|rs)$/.test(f));
      if (!file || id.includes("::"))
        throw new Fail(400, "This test starts your program by itself. Record the program instead.");
      const t = await alone(file, id, { dir, path, signal: new AbortController().signal });
      if ("broken" in t) throw new Fail(400, t.broken!);
      return { kind: "built", ...t };
    }
    if (w?.langs) throw new Fail(400, "Only the whole program can be recorded, not one of its tests.");
    if (w?.at) {
      // Its tests lie beside a copy of the lab. What is watched is the file that the reader has open.
      const labs = app.use<Labs>("labs");
      const { python: py, env } = await labs.setting(w.at.course);
      const l = layOut(dir, w.at, labs.folder(w.at));
      const mine = join(dir, w.at.target === "forge" ? "src" : `labs/${w.at.id}`);
      return {
        kind: "pytest",
        python: py,
        env: {
          ...env,
          ...looking([mine, l.at, env.PYTHONPATH]),
          LAB_TARGET: w.at.target === "forge" ? join(mine, "forge") : mine,
        },
        folder: l.tests,
        id,
        end: () => wipe(l.at),
      };
    }
    if (w?.kind === "tests" && !w.unit) {
      const mods = [...w.files!, basename(path)].flatMap((f) => importsOf(join(folder, f)));
      const { python: py, missing, above } = await pythons.pick(folder, [...new Set(["pytest", ...mods])], dir);
      if (missing.length) throw new Fail(400, absent(missing));
      return { kind: "pytest", python: py, env: looking(above), folder, id, end: () => {} };
    }
    const c = [...(w?.doc?.cases ?? []), ...own][Number(id)] as (Case & OwnCase) | undefined;
    if (!c) throw new Fail(404, "This case no longer exists.");
    if (!Object.keys(c.files ?? {}).length)
      return { kind: "program", args: c.args, stdin: c.stdin ?? "", end: () => {} };
    const at = mkdtempSync(join(tmpdir(), "ocsr-case-"));
    for (const [f, text] of Object.entries(c.files ?? {}))
      if (text !== null) {
        const p = inside(at, f);
        mkdirSync(dirname(p), { recursive: true });
        writeFileSync(p, text);
      }
    return {
      kind: "program",
      args: c.args,
      stdin: c.stdin ?? "",
      cwd: at,
      end: () => wipe(at),
    };
  }
  app.offer("practice", { check, what, trial, rehearse });
  // What the programs of an exercise read, put beside them. What is there already stays as it is.
  app.route("POST", "/api/given/:workspace", async (c) => {
    const { ref } = await c.json();
    const at = lib.index.own?.refs[String(ref)];
    const data = at && dataOf(at);
    if (!data) throw new Fail(404, "Nothing comes with this.");
    const to = inside(spaces.dir(c.params.workspace), placeOf(at.ref).folder);
    mkdirSync(to, { recursive: true });
    for (const f of data.files) if (!existsSync(join(to, f))) copyFileSync(join(data.dir, f), join(to, f));
    return { files: data.files };
  });
  // Every workspace in which an exercise or a problem was begun, the one where it was written in last first.
  app.route("GET", "/api/begun/*ref", (c) => {
    if (!/^(oser|desk|trentorch|made)(\/[\w-]+){1,2}$/.test(c.params.ref)) return [];
    const { folder, file } = placeOf(c.params.ref);
    return spaces
      .list()
      .flatMap((w) => {
        const dir = inside(spaces.dir(w.id), folder);
        return (existsSync(dir) ? readdirSync(dir) : []).filter(file).map((f) => ({
          workspace: w.id,
          name: w.name,
          path: `${folder}/${f}`,
          at: statSync(join(dir, f)).mtimeMs,
        }));
      })
      .sort((a, b) => b.at - a.at);
  });
  app.route("GET", "/api/check/:workspace", async (c) => {
    const p = c.query("path");
    if (!p) return null;
    const w = await what(spaces.dir(c.params.workspace), p).catch(() => null);
    if (w?.files)
      void pythons
        .pick(dirname(inside(spaces.dir(c.params.workspace), p)), ["pytest"])
        .then((x) => !x.missing.length && of(x.python).warm())
        .catch(() => {});
    if (!w) return null;
    const { kind, ref, hunt, title, solution, langs, lab } = w;
    const takes = ref && !hunt && !lab ? lib.judging(ref)?.problem.function.params.map((x) => x.name) : undefined;
    if (w.at)
      void app
        .use<Labs>("labs")
        .setting(w.at.course)
        .then((x) => of(x.python).warm())
        .catch(() => {});
    const last = results.last(c.params.workspace, w.at ? placeOfLab(w.at.id) : p, w);
    if (w.at && last) last.old = printOf(spaces.dir(c.params.workspace), w.at) !== last.code;
    return { kind, ref, hunt, title, solution, langs, lab, takes, last };
  });
  // How the time grows is measured after the check, so that nobody waits for it. null: it cannot be told.
  app.route("POST", "/api/growth/:workspace", async (c) => {
    const { workspace } = c.params;
    const { path } = await c.json();
    const dir = spaces.dir(workspace);
    const w = await what(dir, String(path ?? ""));
    const last = w && results.last(workspace, path, w);
    const a = w && (await answer(dir, path, w));
    if (!last?.result.grows || !a || readFileSync(inside(dir, path), "utf8") !== last.code) return null;
    const g = await growth({ ...a, signal: gone(c) }, last.result, last.code);
    const now = results.last(workspace, path, w!);
    // Kept with the check, unless there was another meanwhile.
    if (now?.at === last.at)
      results.keep(workspace, path, { ...last.result, grows: g ?? undefined }, last.code, last.at);
    return g;
  });
  app.route("POST", "/api/check/:workspace", async (c) => {
    ranHere(spaces.dir(c.params.workspace));
    const { path, cases: own } = await c.json();
    return check(c.params.workspace, String(path ?? ""), Array.isArray(own) ? own.slice(0, 200) : [], gone(c));
  });
}
