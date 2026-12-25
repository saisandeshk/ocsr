// Turns a file into something to debug: compiled without optimization and with everything the debugger needs to know.
import { execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { accessSync, constants, existsSync, mkdirSync, readdirSync, readFileSync, statSync, utimesSync } from "node:fs";
import { homedir } from "node:os";
import { basename, delimiter, dirname, extname, join, relative } from "node:path";
import { langOf } from "../../../shared/syntax.ts";
import type { RunRequest } from "../../../shared/types.ts";
import { cache } from "../../config.ts";
import { Fail } from "../../http.ts";
import { bins } from "../../libs.ts";
import { keepNewest } from "../../newest.ts";
import { bringsMain } from "../run/belong.ts";
import { steady } from "../run/guard.ts";

/** `program` is a binary for gdb, or a script for Python and Node. `files` are the reader's own sources in it. */
export type Built = {
  kind: "native" | "python" | "node";
  lang: string;
  program: string;
  module?: string;
  args: string;
  cwd: string;
  files: string[];
  env: Record<string, string>;
  pretty?: string;
};
export class NotBuilt extends Error {
  output: string;
  constructor(message: string, output: string) {
    super(message);
    this.output = output;
  }
}

const PATH = [
  ...new Set([
    ...(process.env.PATH || "").split(delimiter),
    join(homedir(), ".cargo/bin"),
    join(homedir(), ".local/bin"),
    "/usr/local/bin",
    "/usr/bin",
    ...bins,
  ]),
].filter(Boolean);
export const which = (name: string) =>
  PATH.map((d) => join(d, name)).find((p) => {
    try {
      accessSync(p, constants.X_OK);
      return statSync(p).isFile();
    } catch {
      return false;
    }
  });
const need = (name: string, how: string) =>
  which(name) ??
  (() => {
    throw new Fail(400, how);
  })();
/** Runs a tool to its end. Never throws: a compiler that says no is an answer. */
export const tool = (file: string, args: string[], cwd: string, env: Record<string, string> = {}, ms = 180_000) =>
  steady(
    basename(file),
    () =>
      new Promise<{ code: number; out: string; err: string }>((done) =>
        execFile(
          file,
          args,
          { cwd, env: { ...process.env, ...env }, maxBuffer: 64 << 20, timeout: ms, killSignal: "SIGKILL" },
          (e, out, err) =>
            done({
              code: e ? (typeof (e as any).code === "number" ? (e as any).code : 1) : 0,
              out,
              err: err || (e && !out ? e.message : ""),
            }),
        ),
      ),
    (r) => r.err,
  );

const text = (f: string) => {
  try {
    return readFileSync(f, "utf8");
  } catch {
    return "";
  }
};
const skip = new Set(["node_modules", "target", "__pycache__", "build", "zig-out"]);
const walk = (dir: string, ext: RegExp, out: string[] = []): string[] => {
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    if (e.name.startsWith(".") || skip.has(e.name) || out.length > 2000) continue;
    const p = join(dir, e.name);
    if (e.isDirectory()) walk(p, ext, out);
    else if (ext.test(e.name)) out.push(p);
  }
  return out;
};
const code = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\/|\/\/[^\n]*|"(?:[^"\\\n]|\\.)*"/g, (m) => (m[0] === '"' ? '""' : " "));
const hasMain = (f: string) =>
  /(^|[\s*])main\s*\([^;{)]*(\([^)]*\)[^;{)]*)*\)\s*(\{|$)/m.test(code(text(f))) || bringsMain(text(f));
const SOURCES = /\.(c|cc|cpp|cxx|C)$/;
const HEADERS = /\.(h|hh|hpp|hxx)$/;

/** A C program is its file and, for every header it includes, the source next to that header, and so on. */
function belonging(entry: string, dir: string) {
  const headers = walk(dir, HEADERS);
  const sources = walk(dir, SOURCES).filter((f) => f !== entry && !hasMain(f));
  const take = new Set([entry]);
  const seen = new Set<string>();
  const include = new Set<string>();
  /** Headers that are not the reader's own. */
  const systems = new Set<string>();
  const visit = (f: string) => {
    if (seen.has(f)) return;
    seen.add(f);
    for (const m of text(f).matchAll(/^\s*#\s*include\s*["<]([^">]+)[">]/gm)) {
      const h = [join(dirname(f), m[1]), ...headers.filter((h) => h.endsWith("/" + m[1]))].find((x) => existsSync(x));
      if (!h) {
        systems.add(m[1]);
        continue;
      }
      include.add(h.slice(0, -m[1].length - 1) || "/");
      visit(h);
      const stem = basename(h).replace(/\.\w+$/, "");
      for (const s of sources)
        if (basename(s).replace(/\.\w+$/, "") === stem) {
          take.add(s);
          visit(s);
        }
    }
  };
  visit(entry);
  return {
    take,
    include,
    headers: [...seen].filter((f) => HEADERS.test(f)),
    systems,
    others: sources.filter((s) => !take.has(s)),
  };
}
const stamp = (files: string[], ...more: string[]) => {
  const h = createHash("sha256").update(more.join("\0"));
  for (const f of files) h.update(f).update("\0").update(readFileSync(f));
  return h.digest("hex").slice(0, 16);
};
/** One folder per program and content, so an unchanged program is not built again. The last few are kept. */
function place(workspace: string, name: string, key: string) {
  const base = join(cache, "debug", workspace);
  const mine = join(base, `${name}-${key}`);
  mkdirSync(mine, { recursive: true });
  utimesSync(mine, new Date(), new Date()); // one that is used again is not among the oldest
  keepNewest(base, 12);
  return join(mine, name);
}

const KIN: [RegExp, RegExp][] = [
  [/^python$/, /\.py$/],
  [/^(javascript|typescript)$/, /\.[cm]?[jt]s$/],
  [/^rust$/, /\.rs$/],
  [/^zig$/, /\.zig$/],
];
/** The reader's files that a program can get to: its own, and those they name, one through another. */
export function reached(b: Built, dir: string) {
  const own =
    b.lang === "c" || b.lang === "cpp" || b.lang === "asm" ? b.files : [b.kind === "native" ? b.files[0] : b.program];
  const kin = KIN.find(([lang]) => lang.test(b.lang))?.[1];
  const out = new Set(own);
  if (!kin) return out;
  const byName = new Map<string, string[]>();
  for (const f of walk(dir, kin)) {
    const n = basename(f).replace(/\.\w+$/, "");
    const key = /^(__init__|index|mod)$/.test(n) ? basename(dirname(f)) : n;
    byName.set(key, [...(byName.get(key) ?? []), f]);
  }
  for (const f of out)
    for (const w of new Set(text(f).match(/[\w-]+/g) ?? [])) for (const g of byName.get(w) ?? []) out.add(g); // a Set may grow while it is walked
  return out;
}

export async function build(
  workspace: string,
  dir: string,
  r: RunRequest,
  tools: {
    zig(): Promise<string>;
    /** The flags for programs that include these headers of the system. */ linked?(
      systems: Iterable<string>,
    ): string[];
  },
): Promise<Built> {
  const file = join(dir, r.path);
  const lang = langOf(r.path);
  const o = (r.options ?? {}) as Record<string, any>;
  const name =
    basename(r.path)
      .replace(/\.\w+$/, "")
      .replace(/[^\w.-]/g, "_") || "program";
  const args = r.args ?? "";
  const flags = String(o.flags ?? "")
    .split(/\s+/)
    .filter(Boolean);
  if (!existsSync(file)) throw new Fail(404, `${r.path} no longer exists.`);
  const made = (program: string, files: string[], more: Partial<Built> = {}): Built => ({
    kind: "native",
    lang,
    program,
    args,
    cwd: dirname(file),
    files,
    env: {},
    ...more,
  }); // where Run starts it too
  const failed = (what: { out: string; err: string }) => new NotBuilt("Did not build", what.err || what.out);

  if (lang === "c" || lang === "cpp" || lang === "asm") {
    const cpp = lang === "cpp";
    const cc = need(
      cpp ? "g++" : "gcc",
      `${cpp ? "g++" : "gcc"} is not installed on this machine. Install it with: sudo apt install build-essential`,
    );
    if (lang === "asm") {
      const bare = /^\s*\.glob\w*\s+_start\b/m.test(text(file)) && !/^\s*main:/m.test(text(file));
      const out = place(workspace, name, stamp([file], ...flags));
      if (existsSync(out)) return made(out, [file]);
      const b = await tool(
        cc,
        ["-g", ...(bare ? ["-nostdlib", "-static"] : ["-no-pie", "-z", "noexecstack"]), file, "-o", out, ...flags],
        dir,
      );
      if (b.code) throw failed(b);
      return made(out, [file]);
    }
    let entry = file;
    if (!hasMain(file)) {
      const from = walk(dir, SOURCES)
        .filter(hasMain)
        .find((m) => {
          const b = belonging(m, dir);
          return b.take.has(file) || b.headers.includes(file);
        });
      if (!from) throw new Fail(400, `${r.path} has no main function. Open the file that has one, and debug that.`);
      entry = from;
    }
    const { take, include, headers, others, systems } = belonging(entry, dir);
    const sanitize =
      o.sanitize === true || o.sanitize === "address"
        ? ["-fsanitize=address,undefined", "-fno-sanitize-recover=undefined"]
        : o.sanitize === "thread"
          ? ["-fsanitize=thread"]
          : [];
    for (let round = 0; ; round++) {
      const files = [...take];
      const all = [
        "-O0",
        "-g3",
        "-fno-omit-frame-pointer",
        "-Wall",
        "-Wextra",
        "-fdiagnostics-color=always",
        `-std=${o.std || (files.some((f) => !f.endsWith(".c")) ? "gnu++23" : "gnu17")}`,
        ...sanitize,
        ...[...include].filter((d) => d !== dirname(entry)).map((d) => "-I" + d),
      ];
      const use = files.some((f) => !f.endsWith(".c"))
        ? need("g++", "g++ is not installed on this machine. Install it with: sudo apt install build-essential")
        : cc;
      const out = place(workspace, name, stamp([...files, ...headers], ...all, ...flags));
      const env: Record<string, string> = sanitize.length
        ? { ASAN_OPTIONS: "detect_leaks=0:abort_on_error=1", UBSAN_OPTIONS: "abort_on_error=1:print_stacktrace=0" }
        : {};
      if (existsSync(out)) return made(out, [...files, ...headers], { env });
      const b = await tool(
        use,
        [...all, ...files, "-o", out, ...flags, ...(tools.linked?.(systems) ?? []), "-lm", "-pthread"],
        dir,
        { LC_ALL: "C.UTF-8" },
      );
      if (!b.code) return made(out, [...files, ...headers], { env });
      // A function that lives in a file nobody includes a header of: find that file and try again.
      const lost = [...b.err.matchAll(/undefined reference to [`']([\w:~]+)/g)].map((m) => m[1].split("::").pop()!);
      const more = others.filter(
        (f) => !take.has(f) && lost.some((s) => new RegExp(`\\b${s}\\s*(\\(|=|;|\\[)`).test(code(text(f)))),
      );
      if (round > 6 || !more.length) throw failed(b);
      more.forEach((f) => take.add(f));
    }
  }
  if (lang === "rust") {
    const rustc = need("rustc", "Rust is not installed on this machine. Get it from https://rustup.rs");
    const pretty = join((await tool(rustc, ["--print", "sysroot"], dir)).out.trim(), "lib/rustlib/etc");
    const flag = "-C force-frame-pointers=yes";
    let cargo = "";
    for (let d = dirname(file); d.startsWith(dir); d = dirname(d)) {
      if (existsSync(join(d, "Cargo.toml"))) {
        cargo = d;
        break;
      }
      if (d === dir) break;
    }
    const own = text(file);
    const test = !!o.test || (/#\[test\]/.test(own) && !/\bfn\s+main\s*\(/.test(own));
    if (cargo) {
      const target = join(cache, "debug", workspace, "cargo");
      const b = await tool(
        need("cargo", "cargo is not installed on this machine. Get it from https://rustup.rs"),
        [
          test ? "test" : "build",
          ...(test ? ["--no-run"] : []),
          "--message-format=json-diagnostic-rendered-ansi",
          "--target-dir",
          target,
        ],
        cargo,
        { RUSTFLAGS: flag },
      );
      const said = b.out.split("\n").flatMap((l) => {
        try {
          return [JSON.parse(l)];
        } catch {
          return [];
        }
      });
      if (b.code)
        throw new NotBuilt(
          "Did not build",
          said
            .map((m) => m.message?.rendered)
            .filter(Boolean)
            .join("") || b.err,
        );
      const bins = said.filter((m) => m.executable);
      const hit = bins.find((m) => m.target?.src_path === file) ?? bins[0];
      if (!hit)
        throw new Fail(
          400,
          "This package builds a library, so there is nothing to start. Debug one of its tests or examples.",
        );
      return made(
        hit.executable,
        [hit.target?.src_path ?? file, ...walk(cargo, /\.rs$/).filter((f) => f !== hit.target?.src_path)],
        { pretty, args: test && typeof o.test === "string" ? `${o.test} ${args}` : args, cwd: cargo },
      );
    }
    const out = place(
      workspace,
      name,
      stamp([file, ...walk(dirname(file), /\.rs$/).filter((f) => f !== file)], String(test), ...flags),
    );
    if (existsSync(out))
      return made(out, [file, ...walk(dirname(file), /\.rs$/).filter((f) => f !== file)], { pretty });
    const b = await tool(
      rustc,
      [
        "--edition",
        String(o.std || "2024"),
        "-g",
        "-C",
        "opt-level=0",
        ...flag.split(" "),
        "--color",
        "always",
        ...(test ? ["--test"] : []),
        file,
        "-o",
        out,
        ...flags,
      ],
      dir,
    );
    if (b.code) throw failed(b);
    return made(out, [file, ...walk(dirname(file), /\.rs$/).filter((f) => f !== file)], { pretty });
  }
  if (lang === "zig") {
    const zig = await tools.zig();
    const own = text(file);
    const test = !!o.test || (/^\s*test\b/m.test(own) && !/\bfn\s+main\s*\(/.test(own));
    const out = place(workspace, name, stamp(walk(dir, /\.zig$/), r.path, String(test), ...flags));
    if (existsSync(out)) return made(out, [file, ...walk(dir, /\.zig$/).filter((f) => f !== file)]);
    const b = await tool(
      zig,
      [
        test ? "test" : "build-exe",
        ...(test ? ["--test-no-exec"] : []),
        file,
        "-ODebug",
        "-fno-omit-frame-pointer",
        "-femit-bin=" + out,
        "--cache-dir",
        join(cache, "debug", workspace, "zig"),
        ...flags,
      ],
      dir,
    );
    if (b.code) throw failed(b);
    return made(out, [file, ...walk(dir, /\.zig$/).filter((f) => f !== file)]);
  }
  if (lang === "python") {
    const test = !!o.test || (/(^|\/)(test_[^/]*|[^/]*_test)\.py$/.test(r.path) && !/__name__\s*==/.test(text(file)));
    return made(file, [file], {
      kind: "python",
      ...(test
        ? {
            module: "pytest",
            args: `-q -p no:cacheprovider ${JSON.stringify(basename(file) + (typeof o.test === "string" ? "::" + o.test : ""))} ${args}`,
          }
        : {}),
    });
  }
  if (lang === "javascript" || lang === "typescript") {
    if (/\.[jt]sx$/.test(file)) throw new Fail(400, "Files with JSX run in a browser. Debug them there.");
    return made(file, [file], { kind: "node" });
  }
  throw new Fail(
    400,
    `There is no debugger for ${extname(r.path) || basename(r.path)} files. It works for C, C++, Rust, Zig, assembly, Python, JavaScript and TypeScript.`,
  );
}
