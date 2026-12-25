// From a file to something that can be started. Compiled programs are kept by the hash of everything that went into them
// (sources, headers, flags, compiler), so an unchanged program is never built twice and two builds never collide.
import { createHash } from "node:crypto";
import {
  existsSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  renameSync,
  rmSync,
  statSync,
  utimesSync,
  writeFileSync,
} from "node:fs";
import { basename, dirname, extname, join, relative } from "node:path";
import { langName, langOf } from "../../../shared/syntax.ts";
import type { Problem, RunOptions, RunRequest } from "../../../shared/types.ts";
import type { App } from "../../app.ts";
import { cache } from "../../config.ts";
import { Fail, inside } from "../../http.ts";
import type { Pythons, Start } from "../../python.ts";
import type { Workspaces } from "../workspaces.ts";
import { hasMain, isAsm, isCpp, program, starter } from "./belong.ts";
import type { Libs } from "../../libs.ts";
import { goSum, goWork, type Packages } from "../../packages.ts";
import { tool, which, words, type Out } from "./guard.ts";
import { Files, fromGo, fromRust, fromSarif, fromTemplates, fromText, plain as bare } from "./problems.ts";

export type Build = {
  ok: boolean;
  lang: string;
  ms: number;
  cached: boolean;
  problems: Problem[];
  /** What the tools said, in their own words and colors. Empty when all went well. */
  text: string;
  /** How to start it: `file args…` in `cwd`. The program's own arguments follow. */
  file: string;
  args: string[];
  cwd: string;
  env?: Record<string, string>;
  /** The compiled program, when there is one, and the workspace files it was built from. */
  exe?: string;
  files: string[];
  message?: string;
  /** The package of a tool that is not on this machine. */ wants?: string;
  /** The tests of a package in Rust: a program for each part that has some. */
  exes?: string[];
};
/** Why a program could not be built, in a sentence. What has no place in a file, such as a linker's complaint, is said here. */
export function unbuilt(b: Pick<Build, "message" | "problems" | "text">) {
  if (b.message) return b.message;
  if (b.problems.length) return "It does not build yet. The Problems panel says why.";
  const said = bare(b.text).trim().split("\n").slice(-3).join("\n");
  return "It does not build yet" + (said ? `: ${said}` : ".");
}
type Job = {
  dir: string;
  id: string;
  entry: string;
  path: string;
  lang: string;
  o: RunOptions;
  cwd: string;
  out: string;
  files: Files;
  signal?: AbortSignal;
  /** Not the program, but the tests it has in it (Rust, Zig, Go). */
  test?: boolean;
};

const hash = (...parts: (string | Buffer)[]) => {
  const h = createHash("sha256");
  for (const p of parts) h.update(p).update("\0");
  return h.digest("hex").slice(0, 20);
};
const need: Record<string, string> = {
  gcc: "sudo apt install build-essential",
  "g++": "sudo apt install build-essential",
  go: "sudo apt install golang-go",
  rustc: "curl https://sh.rustup.rs -sSf | sh",
  cargo: "curl https://sh.rustup.rs -sSf | sh",
  java: "sudo apt install default-jdk-headless",
  python3: "sudo apt install python3",
  zig: "sudo snap install zig --classic --beta",
  make: "sudo apt install make",
};
/** What programs are linked with when they include these. */
const libraries: [RegExp, string[]][] = [
  [/^(ncurses|curses|panel|menu|form)\b/, ["-lncurses"]],
  [/^readline\//, ["-lreadline"]],
  [/^zlib\.h/, ["-lz"]],
  [/^gmp/, ["-lgmp"]],
  [/^sqlite3\.h/, ["-lsqlite3"]],
  [/^openssl\//, ["-lssl", "-lcrypto"]],
  [/^curl\//, ["-lcurl"]],
  [/^gtest\//, ["-lgtest_main", "-lgtest"]],
  [/^gmock\//, ["-lgmock_main", "-lgmock", "-lgtest"]],
  [/^catch2\//, ["-lCatch2Main", "-lCatch2"]],
  [/^cmocka\.h/, ["-lcmocka"]],
  [/^SDL2\//, ["-lSDL2"]],
  [/^liburing/, ["-luring"]],
  [/^uv\.h/, ["-luv"]],
  [/^pcap/, ["-lpcap"]],
  [/^png\.h/, ["-lpng"]],
  [/^GL\/gl/, ["-lGL"]],
  [/^GLFW\//, ["-lglfw"]],
  [/^X11\//, ["-lX11"]],
];
/** The flags for a program that includes these headers of the system, from the list above or from what the desk has fetched. */
export const linked = (app: App, systems: Iterable<string>) => [
  ...new Set([...systems].flatMap((s) => libraries.find(([r]) => r.test(s))?.[1] ?? app.use<Libs>("libs").links(s))),
];
/** GNU's own dialect, as in the editor, the debugger and a plain Makefile: strict C17 hides strdup, fork and most of POSIX. */
export const defaults: Record<string, RunOptions> = {
  c: { std: "gnu17", opt: "-O0" },
  cpp: { std: "gnu++23", opt: "-O0" },
  rust: { std: "2024", opt: "-O0" },
  zig: { opt: "-O0" },
  asm: { opt: "-O0" },
};
/** What the lessons were recorded with. */
const plain: Record<string, string> = { c: "c17", cpp: "c++23" };
export const sanitizers = {
  address: ["-fsanitize=address,undefined", "-fno-omit-frame-pointer"],
  thread: ["-fsanitize=thread", "-fno-omit-frame-pointer"],
};
/** Whether a program checks itself, by the options or by its extra flags. */
export const checked = (o: RunOptions = {}) =>
  o.sanitize ||
  (/-fsanitize=\S*thread/.test(o.flags || "") ? "thread" : /-fsanitize=/.test(o.flags || "") ? "address" : "");
/** gcc writes its messages as SARIF, with exact ranges and fixes, since version 15. */
const modern = (version: string) => +(/ (\d+)\.\d+\.\d+/.exec(version)?.[1] ?? 0) >= 15 && !/clang/.test(version);

export class Builder {
  private app: App;
  private running = new Map<string, Promise<Build>>();
  private versions = new Map<string, Promise<string>>();
  private last = new Map<string, string>();
  constructor(app: App) {
    this.app = app;
  }
  private get spaces() {
    return this.app.use<Workspaces>("workspaces");
  }

  /** A tool by name: from this machine, or fetched by the tools module when that is there. */
  async find(name: string, lang = name): Promise<string> {
    const here = which(name);
    if (here) return here;
    let tools: any;
    try {
      tools = this.app.use("tools");
    } catch {}
    try {
      // Rust comes as a whole, under the name of the language.
      const rust = lang === "rust";
      const t = await tools?.ensure(rust ? lang : name);
      if (t?.path) return rust ? join(dirname(t.path), name) : t.path;
    } catch {}
    throw new Missing(langName[lang] || name, need[name]);
  }
  /** The Python of the course a lesson belongs to, or the first that has what the file imports. */
  async python(lesson?: string, file?: string, dir = ""): Promise<Start> {
    const own = lesson && this.course(lesson)?.python;
    if (own) return { python: own, env: {} };
    if (file)
      try {
        return await this.app.use<Pythons>("pythons").start(file, dir);
      } catch {}
    try {
      const p = await this.app.use("tools").python?.();
      if (p) return { python: p, env: {} };
    } catch {}
    return { python: await this.find("python3", "python"), env: {} };
  }
  course(
    id: string,
  ): { python: string; path: string[]; env: Record<string, string>; masks: [string, string][] } | null {
    try {
      return this.app.use("content").runner(id);
    } catch {
      return null;
    }
  }
  version(path: string, arg = "--version") {
    if (!this.versions.has(path))
      this.versions.set(
        path,
        tool(path, [arg]).then(
          (r) => (r.out || r.err).trim(),
          () => "",
        ),
      );
    return this.versions.get(path)!;
  }

  /** Builds what `request` asks for. The same build asked for twice at once is done once. */
  async build(id: string, request: RunRequest, signal?: AbortSignal, test?: boolean): Promise<Build> {
    const dir = this.spaces.dir(id);
    const path = request.path;
    const entry = inside(dir, path);
    if (!existsSync(entry)) throw new Fail(404, `${path} no longer exists.`);
    const lang = langOf(path);
    const out = join(cache, "build", id);
    mkdirSync(out, { recursive: true });
    const o: RunOptions = {
      ...defaults[lang],
      ...(request.options?.lesson && plain[lang] ? { std: plain[lang] } : {}),
      ...Object.fromEntries(Object.entries(request.options || {}).filter(([, v]) => v)),
    };
    const j: Job = {
      dir,
      id,
      entry,
      path,
      lang,
      o,
      cwd: dirname(entry),
      out,
      files: new Files(dir, dirname(entry)),
      signal,
      test,
    };
    const t = performance.now();
    try {
      const b = await this.make(j);
      return { ...b, ms: performance.now() - t };
    } catch (e) {
      if (!(e instanceof Missing)) throw e;
      return {
        ...this.empty(j),
        message: e.message,
        wants: /^sudo apt install ([\w.+-]+)$/.exec(e.how ?? "")?.[1],
        text: `${e.message}\r\n${e.how ? `\r\nTo get it, run this in a terminal:\r\n\r\n  \x1b[1m${e.how}\x1b[0m\r\n` : ""}`,
      };
    }
  }
  private empty(j: Job): Build {
    return {
      ok: false,
      lang: j.lang,
      ms: 0,
      cached: false,
      problems: [],
      text: "",
      file: "",
      args: [],
      cwd: j.cwd,
      files: [j.path],
    };
  }
  private make(j: Job): Promise<Build> | Build {
    switch (j.lang) {
      case "c":
      case "cpp":
      case "asm":
        return this.native(j);
      case "rust":
        return this.rust(j);
      case "zig":
        return this.zig(j);
      case "go":
        return this.go(j);
      default:
        return this.script(j);
    }
  }
  private name(j: Job, full: string) {
    return relative(j.dir, full);
  }
  private once(key: string, f: () => Promise<Build>) {
    const old = this.running.get(key);
    if (old) return old;
    const p = f().finally(() => this.running.delete(key));
    this.running.set(key, p);
    return p;
  }

  /** Runs `work` unless its result is already here. `work` writes the program to the path it is given. */
  private async kept(
    j: Job,
    key: string,
    files: string[],
    work: (exe: string) => Promise<{ ok: boolean; problems: Problem[]; text: string }>,
    start: Partial<Build> = {},
  ): Promise<Build> {
    const exe = join(j.out, key);
    const note = exe + ".json";
    const base = { ...this.empty(j), files: files.map((f) => this.name(j, f)), file: exe, exe, ...start };
    if (existsSync(exe) && existsSync(note)) {
      const now = new Date();
      utimesSync(exe, now, now);
      return { ...base, ...JSON.parse(readFileSync(note, "utf8")), ok: true, cached: true };
    }
    return this.once(exe, async () => {
      const part = `${exe}.${process.pid}.part`;
      const r = await work(part);
      if (r.ok) {
        renameSync(part, exe);
        writeFileSync(note, JSON.stringify({ problems: r.problems, text: r.text }));
        this.prune(j.out);
      } else rmSync(part, { force: true });
      return { ...base, ...r };
    });
  }
  // A folder of old programs is of no use to anyone. The newest stay, and all that was used just now: a large program has more
  // parts than that, and they are still to be put together.
  private prune(dir: string) {
    const all = readdirSync(dir).filter((f) => /^[0-9a-f]{20}(\.o)?$/.test(f));
    if (all.length < 120) return;
    for (const f of all
      .map((f) => ({ f, at: statSync(join(dir, f), { throwIfNoEntry: false })?.mtimeMs ?? 0 }))
      .sort((a, b) => b.at - a.at)
      .slice(60)
      .filter((f) => Date.now() - f.at > 600_000))
      for (const x of [f.f, f.f + ".json"]) rmSync(join(dir, x), { force: true });
  }

  /** The file to start for a file that cannot start by itself, remembering what ran last. */
  main(id: string, dir: string, entry: string) {
    const m = starter(entry, dir, this.last.get(id));
    if (m) this.last.set(id, m);
    return m;
  }

  /** The compiler's command for one file, without its output: also what the assembly view asks. */
  async compiler(
    j: { entry: string; dir: string; o: RunOptions; cwd: string },
    file: string,
    p: ReturnType<typeof program>,
  ) {
    const cpp = isCpp(file);
    const gcc = await this.find(cpp ? "g++" : "gcc", cpp ? "cpp" : "c");
    const std = j.o.std && /\+\+/.test(j.o.std) === cpp ? j.o.std : defaults[cpp ? "cpp" : "c"].std!;
    return {
      gcc,
      args: [
        ...(isAsm(file) ? [] : [`-std=${std}`, "-Wall", "-Wextra"]),
        "-g",
        ...(isAsm(file) ? [] : [j.o.opt || "-O0", ...(j.o.sanitize ? sanitizers[j.o.sanitize] : [])]),
        ...p.include.map((d) => "-I" + d),
        ...words(j.o.flags).filter((f) => !/^-[lL]|^-Wl,/.test(f)),
      ],
    };
  }
  /** The one command the lessons were recorded with: this file, whatever else lies in the folder. */
  private async recorded(j: Job): Promise<Build> {
    const cpp = isCpp(j.entry);
    const cc = await this.find(cpp ? "g++" : "gcc", cpp ? "cpp" : "c");
    const name = basename(j.entry);
    const args = [
      `-std=${j.o.std}`,
      j.o.opt || "-O0",
      "-g",
      "-Wall",
      "-Wextra",
      ...words(j.o.flags),
      "-fdiagnostics-color=always",
      "-fdiagnostics-urls=never",
    ];
    const around = this.near(j, ".h").concat(
      this.near(j, ".c"),
      this.near(j, ".o"),
      this.near(j, ".a"),
      this.near(j, ".so"),
    );
    return this.kept(
      j,
      hash(
        await this.version(cc),
        args.join("\n"),
        readFileSync(j.entry),
        ...around.map((f) => {
          const s = statSync(f, { throwIfNoEntry: false });
          return `${f}${s?.mtimeMs}${s?.size}`;
        }),
      ),
      [j.entry],
      async (exe) => {
        const r = await tool(cc, [...args, `-ffile-prefix-map=${j.cwd}=.`, "-o", exe, name, "-lm"], {
          cwd: j.cwd,
          signal: j.signal,
        });
        return { ok: !r.code, problems: fromText(r.err, j.files), text: r.err };
      },
    );
  }
  private async native(j: Job): Promise<Build> {
    if (j.o.lesson && !isAsm(j.entry)) return this.recorded(j);
    const main = this.main(j.id, j.dir, j.entry);
    if (!main) return this.part(j);
    j = { ...j, entry: main, cwd: dirname(main), files: new Files(j.dir, dirname(main)) };
    const p = program(main, j.dir);
    const checks = checked(j.o);
    const cc = await this.find(p.cpp ? "g++" : "gcc", p.cpp ? "cpp" : "c");
    const version = await this.version(cc);
    const sarif = modern(version);
    const shared = [...p.headers, ...p.include].map((h) =>
      statSync(h).isFile() ? h + "\n" + readFileSync(h, "utf8") : h,
    );
    // "-o.c" would be an option.
    const read = (f: string) => (relative(j.cwd, f) || basename(f)).replace(/^-/, "./-");
    const parts = await Promise.all(
      p.files.map(async (f) => {
        const { gcc, args } = await this.compiler(j, f, p);
        return { f, gcc, args, key: hash(version, f, args.join("\n"), readFileSync(f), ...shared) };
      }),
    );
    const bare = !hasMain(main) || (isAsm(main) && !/^\s*\.glob(?:a)?l\s+.*\bmain\b/m.test(readFileSync(main, "utf8")));
    const flags = words(j.o.flags);
    const link = [
      ...(j.o.sanitize ? sanitizers[j.o.sanitize] : []),
      ...flags.filter((f) => f.startsWith("-fsanitize")),
      ...(bare ? ["-nostdlib", "-static"] : ["-pthread"]),
      ...flags.filter((f) => /^-(?:Wl,|L|pie|no-pie|static|shared|f(?:no-)?pi[ce])/.test(f)),
      "--",
      ...flags.filter((f) => f.startsWith("-l")),
      ...linked(this.app, p.systems),
      ...(bare ? [] : ["-lm"]),
    ];
    const cut = link.indexOf("--");
    return this.kept(
      j,
      hash("link", cc, link.join("\n"), ...parts.map((x) => x.key)),
      p.files,
      async (exe) => {
        const done = await Promise.all(parts.map((x) => this.object(j, x, sarif, read(x.f))));
        const problems = done.flatMap((d) => d.problems);
        const text = done.map((d) => d.text).join("");
        if (done.some((d) => !d.ok)) return { ok: false, problems, text };
        const l = await tool(
          cc,
          [...link.slice(0, cut), "-o", exe, ...done.map((d) => d.path), ...new Set(link.slice(cut + 1))],
          { cwd: j.cwd, signal: j.signal },
        );
        if (!l.code) return { ok: true, problems, text };
        // The linker speaks of object files with our names for them. Say it with the reader's.
        let said = l.err
          .replace(/^\/\S*ld\S*: /gm, "")
          .replace(/^collect2: .*\n/gm, "")
          .replaceAll(j.cwd + "/", "");
        parts.forEach((x, i) => (said = said.replaceAll(done[i].path, read(x.f))));
        return { ok: false, problems: [...problems, ...fromText(l.err, j.files)], text: text + said };
      },
      {
        env: checks
          ? {
              ASAN_OPTIONS: `color=always:detect_stack_use_after_return=1:strip_path_prefix=${j.cwd}/`,
              UBSAN_OPTIONS: `color=always:print_stacktrace=0:strip_path_prefix=${j.cwd}/`,
              LSAN_OPTIONS: "color=always",
              TSAN_OPTIONS: `color=always:strip_path_prefix=${j.cwd}/`,
            }
          : undefined,
        cwd: j.cwd,
      },
    );
  }
  /** A file that belongs to no program is still compiled, for what the compiler has to say about it. */
  private async part(j: Job): Promise<Build> {
    const p = program(j.entry, j.dir);
    const { gcc, args } = await this.compiler(j, j.entry, p);
    const version = await this.version(gcc);
    const r = /\.h(h|pp|xx)?$/.test(j.path)
      ? { ok: true, problems: [], text: "" }
      : await this.object(
          j,
          {
            f: j.entry,
            gcc,
            args,
            key: hash(
              version,
              j.entry,
              args.join("\n"),
              readFileSync(j.entry),
              ...p.headers.map((h) => h + readFileSync(h, "utf8")),
            ),
          },
          modern(version),
          basename(j.path),
        );
    return {
      ...this.empty(j),
      problems: r.problems,
      ...(r.ok
        ? {
            message: "Nothing here starts a program",
            text: `${basename(j.path)} has no main function, and no program in this folder uses it.\r\nAdd main, or run the file that has it.\r\n`,
          }
        : { text: r.text }),
    };
  }
  private async object(
    j: Job,
    x: { f: string; gcc: string; args: string[]; key: string },
    sarif: boolean,
    name: string,
  ): Promise<{ ok: boolean; path: string; problems: Problem[]; text: string }> {
    const path = join(j.out, x.key + ".o");
    const note = path + ".json";
    const report = path + ".sarif";
    if (existsSync(path) && existsSync(note)) {
      const now = new Date();
      utimesSync(path, now, now);
      return { ok: true, path, ...JSON.parse(readFileSync(note, "utf8")) };
    }
    const part = `${path}.${process.hrtime.bigint()}`;
    const r = await tool(
      x.gcc,
      [
        ...x.args,
        "-fdiagnostics-color=always",
        "-fdiagnostics-urls=never",
        ...(sarif && !isAsm(x.f) ? [`-fdiagnostics-add-output=sarif:file=${report}`] : []),
        "-c",
        "-o",
        part,
        name,
      ],
      { cwd: j.cwd, signal: j.signal },
    );
    const said = r.err;
    const found = existsSync(report) ? fromSarif(readFileSync(report, "utf8"), j.files) : [];
    const inside = fromTemplates(said, j.files);
    const problems = [
      ...(found.length ? found : fromText(said, j.files, isAsm(x.f) ? "as" : "gcc")).filter(
        (p) => !inside.some((i) => i.message === p.message),
      ),
      ...inside,
    ];
    rmSync(report, { force: true });
    if (r.code) {
      rmSync(part, { force: true });
      return { ok: false, path, problems, text: said };
    }
    renameSync(part, path);
    writeFileSync(note, JSON.stringify({ problems, text: said }));
    return { ok: true, path, problems, text: said };
  }

  private near(j: Job, ext: string) {
    const out: string[] = [];
    const walk = (d: string, depth: number) => {
      for (const e of readdirSync(d, { withFileTypes: true }))
        if (out.length < 400) {
          if (e.isDirectory()) {
            if (depth < 5 && !/^\.|^(target|node_modules|zig-out)$/.test(e.name)) walk(join(d, e.name), depth + 1);
          } else if (extname(e.name) === ext) out.push(join(d, e.name));
        }
    };
    walk(j.cwd, 0);
    return out.sort();
  }
  private above(j: Job, name: string) {
    for (let d = j.cwd; d.startsWith(j.dir); d = dirname(d)) if (existsSync(join(d, name))) return d;
    return "";
  }
  private level(o: RunOptions) {
    return (
      ({ "-O0": "0", "-Og": "1", "-O1": "1", "-O2": "2", "-O3": "3", "-Os": "s" } as Record<string, string>)[
        o.opt || "-O0"
      ] ?? "0"
    );
  }
  private async rust(j: Job): Promise<Build> {
    const project = this.above(j, "Cargo.toml");
    const flags = words(j.o.flags);
    if (project) {
      const cargo = await this.find("cargo", "rust");
      const r = await tool(
        cargo,
        [
          ...(j.test ? ["test", "--no-run"] : ["build"]),
          "--message-format=json-diagnostic-rendered-ansi",
          "--color=always",
          ...(this.level(j.o) === "0" ? [] : ["--release"]),
          ...flags,
        ],
        { cwd: project, env: { CARGO_TARGET_DIR: join(j.out, "cargo") }, signal: j.signal },
      );
      const files = new Files(j.dir, project);
      const said = fromRust(r.out, files);
      const made = r.out.split("\n").flatMap((l) => {
        try {
          const d = JSON.parse(l);
          return d.executable && !!d.profile.test === !!j.test
            ? [{ exe: d.executable as string, src: d.target.src_path as string }]
            : [];
        } catch {
          return [];
        }
      });
      const exe = (made.find((m) => m.src === j.entry) ?? made[0])?.exe;
      const fresh = !/^\s*.*Compiling/m.test(r.err);
      if (r.code) return { ...this.empty(j), problems: said.problems, text: said.text || r.err };
      if (!exe)
        return {
          ...this.empty(j),
          problems: said.problems,
          message: "This is a library",
          text: "This package has no program to start. Add src/main.rs, or run its tests with Alt+T.\r\n",
        };
      return {
        ...this.empty(j),
        ok: true,
        cached: fresh,
        problems: said.problems,
        text: said.text,
        exe,
        exes: made.map((m) => m.exe),
        file: exe,
        cwd: project,
      };
    }
    const rustc = await this.find("rustc", "rust");
    const text = readFileSync(j.entry, "utf8");
    let entry = j.entry;
    let test = !!j.test;
    if (test) {
      // A module by itself does not know its neighbors. The file that has it does.
      const has = new RegExp(`^\\s*(pub\\S*\\s+)?mod\\s+${basename(entry, ".rs")}\\s*;`, "m");
      entry =
        ["main.rs", "lib.rs"]
          .map((f) => join(j.cwd, f))
          .find((f) => existsSync(f) && has.test(readFileSync(f, "utf8"))) ?? entry;
    } else if (!/\bfn\s+main\s*\(/.test(text)) {
      if (/#\[test\]/.test(text)) test = true;
      else {
        const m = join(j.cwd, "main.rs");
        if (!existsSync(m))
          return {
            ...this.empty(j),
            message: "Nothing here starts a program",
            text: `${basename(j.path)} has no main function.\r\n`,
          };
        entry = m;
      }
    }
    const all = this.near(j, ".rs");
    const lent = await this.app.use<Packages>("packages").externsOf(entry, +this.level(j.o) > 1, j.signal);
    const args = [
      "--edition",
      j.o.std || "2024",
      "-g",
      "-C",
      `opt-level=${this.level(j.o)}`,
      "--error-format=json",
      "--json=diagnostic-rendered-ansi",
      "--crate-name",
      basename(entry, ".rs").replace(/\W/g, "_") || "main",
      ...(test ? ["--test"] : []),
      ...lent,
      ...flags,
    ];
    return this.kept(
      j,
      hash(await this.version(rustc), entry, args.join("\n"), ...all.map((f) => f + readFileSync(f, "utf8"))),
      [entry],
      async (exe) => {
        const r = await tool(
          rustc,
          [...args, "-C", `incremental=${join(j.out, "rust")}`, "-o", exe, relative(j.cwd, entry)],
          { cwd: j.cwd, signal: j.signal },
        );
        const said = fromRust(r.err, j.files);
        return { ok: !r.code, ...said };
      },
      { env: { RUST_BACKTRACE: "0" } },
    );
  }
  private async zig(j: Job): Promise<Build> {
    const zig = await this.find("zig");
    const test = j.test || !/\bpub\s+fn\s+main\s*\(/.test(readFileSync(j.entry, "utf8"));
    const mode =
      { 0: "Debug", s: "ReleaseSmall" }[this.level(j.o)] ?? (this.level(j.o) === "3" ? "ReleaseFast" : "ReleaseSafe");
    const args = [
      test ? "test" : "build-exe",
      basename(j.entry),
      "-O",
      mode,
      "--cache-dir",
      join(j.out, "zig"),
      ...words(j.o.flags),
    ];
    return this.kept(
      j,
      hash(
        await this.version(zig, "version"),
        j.entry,
        args.join("\n"),
        ...this.near(j, ".zig").map((f) => f + readFileSync(f, "utf8")),
      ),
      [j.entry],
      async (exe) => {
        const r = await tool(
          zig,
          [...args, ...(test ? ["--test-no-exec"] : []), `-femit-bin=${exe}`, "--color", "on"],
          { cwd: j.cwd, signal: j.signal },
        );
        return { ok: !r.code, problems: fromText(r.err, j.files, "zig", "bytes"), text: r.err };
      },
    );
  }
  private async go(j: Job): Promise<Build> {
    const go = await this.find("go");
    const project = this.above(j, "go.mod");
    const env = goWork(j.entry, j.dir);
    const here = readdirSync(j.cwd)
      .filter((f) => f.endsWith(".go") && !f.endsWith("_test.go"))
      .map((f) => join(j.cwd, f));
    const main = (f: string) => /^func main\(/m.test(readFileSync(f, "utf8"));
    const tests = /_test\.go$/.test(j.entry)
      ? [j.entry]
      : j.test
        ? readdirSync(j.cwd).filter((f) => f.endsWith("_test.go"))
        : [];
    if (tests.length) {
      // Loose files may be several programs. The one tested is named like its test, or is the only one.
      const mains = here.filter(main);
      const of = new Set(tests.map((f) => basename(f).replace("_test", "")));
      const with_ = here.filter((f) => mains.length < 2 || !mains.includes(f) || of.has(basename(f)));
      return {
        ...this.empty(j),
        ok: true,
        cached: true,
        file: go,
        args: ["test", j.test ? "-json" : "-v", ...(project ? ["."] : [...tests, ...with_].map((f) => basename(f)))],
        env,
      };
    }
    const set = [
      j.entry,
      ...here.filter((f) => f !== j.entry && !main(f) && /^package main\b/m.test(readFileSync(f, "utf8"))),
    ];
    const entry = main(j.entry) ? set : [...here.filter(main).slice(0, 1), ...set];
    const args = ["build", ...words(j.o.flags)];
    const all = this.near(j, ".go");
    return this.kept(
      j,
      hash(
        await this.version(go, "version"),
        project ? "." : entry.join("\n"),
        args.join("\n"),
        goSum(j.entry, j.dir),
        ...all.map((f) => f + readFileSync(f, "utf8")),
      ),
      entry,
      async (exe) => {
        const r = await tool(go, [...args, "-o", exe, ...(project ? ["."] : entry.map((f) => "./" + basename(f)))], {
          cwd: j.cwd,
          signal: j.signal,
          env: { ...env, GOFLAGS: "" },
        });
        const text = r.err.replace(/^# .*\n/gm, "");
        return { ok: !r.code, problems: fromGo(text, j.files), text };
      },
    );
  }
  /** Languages that start from their source. */
  private async script(j: Job): Promise<Build> {
    const f = basename(j.entry);
    const flags = words(j.o.flags);
    const go = (file: string, args: string[], env?: Record<string, string>): Build => ({
      ...this.empty(j),
      ok: true,
      cached: true,
      file,
      args,
      env,
    });
    if (j.lang === "python") {
      const p = await this.python(j.o.lesson, j.entry, j.dir);
      const what = p.package ? ["-m", p.package + "." + f.replace(/\.py$/, "")] : [f];
      return go(p.python, [...flags, ...what], { ...p.env, PYTHONPYCACHEPREFIX: join(j.out, "python") });
    }
    // A package.json that only lists packages does not say how its files are to be read. Node finds out, and need not tell.
    const quiet = "--disable-warning=MODULE_TYPELESS_PACKAGE_JSON";
    if (j.lang === "javascript") {
      const node = await this.find("node", "javascript").catch(() => process.execPath);
      const knows = +(/^v(\d+)/.exec(await this.version(node))?.[1] ?? 0) >= 22;
      return go(node, [...(knows ? [quiet] : []), ...flags, f]);
    }
    if (j.lang === "typescript")
      return go(process.execPath, [
        quiet,
        "--disable-warning=ExperimentalWarning",
        "--enable-source-maps",
        "--import",
        new URL("./typescript.ts", import.meta.url).href,
        ...flags,
        f,
      ]);
    if (j.lang === "java") return go(await this.find("java"), [...flags, f]);
    if (j.lang === "bash") {
      const asked =
        /^#!\s*(?:\/usr\/bin\/env\s+(?:-S\s+)?)?\S*?\b(bash|sh|zsh|dash|ksh|fish)\b/.exec(
          readFileSync(j.entry, "utf8").slice(0, 200),
        )?.[1] || "bash";
      return go(await this.find(asked, "bash"), [...flags, f]);
    }
    if (j.lang === "make")
      return go(await this.find("make"), [
        "-f",
        f,
        ...flags,
        ...(/^run\s*:/m.test(readFileSync(j.entry, "utf8")) ? ["run"] : []),
      ]);
    throw new Fail(400, `${basename(j.path)} is not something that runs.`);
  }
  /** TypeScript runs without its types being checked. This checks them, beside the run. */
  async types(id: string, path: string, signal?: AbortSignal): Promise<Out | null> {
    const dir = this.spaces.dir(id);
    const entry = inside(dir, path);
    const tsc = join(import.meta.dirname, "../../../node_modules/typescript/bin/tsc");
    return existsSync(tsc)
      ? tool(
          process.execPath,
          [
            tsc,
            "--noEmit",
            "--strict",
            "--pretty",
            "false",
            "--skipLibCheck",
            "--allowImportingTsExtensions",
            "--target",
            "esnext",
            "--module",
            "nodenext",
            "--moduleResolution",
            "nodenext",
            "--types",
            "",
            basename(entry),
          ],
          { cwd: dirname(entry), signal },
        )
      : null;
  }
}
class Missing extends Error {
  how?: string;
  constructor(name: string, how?: string) {
    super(`${name} is not installed on this machine`);
    this.how = how;
  }
}
