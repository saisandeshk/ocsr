// How each language server is started and set up, so that it understands a folder of loose files as well as a real project.
import { randomUUID } from "node:crypto";
import { existsSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { basename, dirname, extname, join, resolve } from "node:path";
import { cache, home } from "../../config.ts";
import type { Libs } from "../../libs.ts";
import { above, goWork, type Packages } from "../../packages.ts";
import { ran } from "../../ran.ts";
import { imports } from "../../../shared/python.ts";
import { searchPath, which, type Tools } from "../../tools.ts";
import { fitting, seen } from "../cells/checks.ts";
import { certain, telling } from "./certain.ts";
import { cHover, complaint } from "./clang.ts";
import * as crates from "./crates.ts";
import * as golang from "./golang.ts";
import * as headers from "./headers.ts";
import * as node from "./node.ts";
import { absent } from "./python/absent.ts";
import python_, { modules, warm } from "./python/index.ts";
import { clear, lent } from "./python/lent.ts";
import { spell } from "./python/spelled.ts";
import { types } from "./python/types.ts";
import { wanted, type Wanted } from "./python/wanted.ts";
import { fromRustc } from "./rustc.ts";
import type { Message, Session } from "./session.ts";
import * as shell from "./shell.ts";
import * as slips from "./slips.ts";
import { python, rust, wayOut } from "./wording.ts";
import * as ziglang from "./zig.ts";

/** Where a server works. `files` lists the workspace's files, `open` what is open, both as full paths. `memo` is the server's own. */
export type Place = {
  dir: string;
  tools: Tools;
  packages: Packages;
  libs: Libs;
  /** The Python that has what the programs want. `now`: the one in use, which stays while no other has more of it. */
  python: (w: Wanted, now?: string) => Promise<string>;
  /** Whether the desk gets a module for Python with one click, and what one types to get any other. */
  offers: (module: string) => boolean;
  byHand: (module: string, path: string) => string;
  files: () => string[];
  open: () => string[];
  /** What is written in the files that are open, and in the one that was opened or written in last. */
  texts: () => string[];
  front: () => string;
  memo: Record<string, any>;
  /** The settings have changed: the server gets them again. */
  follow: () => void;
  /** The problems that the server found are looked at again: more is known of what is around. */
  again: () => void;
  /** What is being prepared, for the line at the bottom of the window. Nothing when it is done. */
  tell: (what: string) => void;
};
export type Launch = { cmd: string; args: string[]; env?: Record<string, string>; init?: any };
/** A question on its way: `ask` passes it on to the server. */
export type Around = {
  place: Place;
  session: Session;
  path: string;
  text: string;
  params: any;
  ask: () => Promise<Message>;
};
export type Spec = {
  tool: string;
  launch: (p: Place) => Promise<Launch>;
  /** What the server may ask for. Asked again when files come and go, and sent on when the answer changed. */
  settings?: (p: Place) => any;
  /** Slow preparation that may finish after the server is up. The settings are asked again afterwards. `more`: only because a text
   *  wants something new. */
  later?: (p: Place, more?: boolean) => Promise<unknown>;
  /** What a text wants of its surroundings. When there is something new, they are prepared again. */
  wants?: (text: string) => string[];
  /** A problem that may be none once they are. */
  doubtful?: (d: any) => boolean;
  /** It only reports problems when asked. This asks for those of one file. */
  pull?: (x: Omit<Around, "params" | "ask">) => Promise<any[] | undefined>;
  /** Which other files have changed when these have: packages that came with the file that lists them. */
  along?: (paths: string[]) => string[];
  /** It learns of a file that changed or went while closed only by being shown it. */
  shown?: RegExp;
  /** It says when it begins to read all files and when it is done, even when it knew them already. */
  tells?: boolean;
  /** What it is given instead of a text, as many lines of the same length. */
  seen?: (text: string, path: string) => string;
  /** Which of the problems it reports are any. */
  fitting?: (list: any[], text: string, path: string, p: Place) => any[];
  /** Changes a reported problem, one of `all` in its file, or drops it by returning nothing. A message it rewrites stays in `said`: servers look for fixes by it, and by `range`: where it is shown instead goes to `at`. */
  diagnose?: (d: any, all: any[], text: string) => any;
  /** Changes an answer on its way out. `text` is the document it is about, `asked` what was asked. */
  mend?: Record<string, (result: any, text: string, asked: any) => any>;
  /** Takes a question on its way, to add to what the server says or to answer it from elsewhere. */
  around?: Record<string, (x: Around) => Promise<Message>>;
  /** Files of libraries that it is given in another form than they have on disk, for what the texts want. */
  lent?: (p: Place, wanted: string[]) => Map<string, string>;
  /** The first question of this kind takes it much longer than all others, so the desk asks one when the first text has been read. */
  first?: "textDocument/completion";
  /** Asks ahead of the reader what a text will make them ask. */
  warm?: (p: Place, session: Session, text: string) => Promise<unknown>;
  /** Files came, went or changed. */
  files?: (p: Place) => void;
  /** Changes something small in what `settings` gives. Asked for once new files have been read, by a server that needs to be woken then. */
  nudge?: (p: Place) => void;
  /** Added below a document's text, for the server only. */
  tail?: (p: Place, text: string) => string;
  /** A check with the real compiler after a save, for what the server does not notice itself: of the program that the file belongs to.
   *  `partly`: the compiler was not asked, and what the server says of the grammar stays. */
  check?: (p: Place, path: string) => Promise<{ program: string; found: any[]; partly?: boolean } | undefined>;
};

const path = (...first: string[]) => [...first, dirname(process.execPath), ...searchPath].join(":");
const read = (f: string) => {
  try {
    return readFileSync(f, "utf8");
  } catch {
    return "";
  }
};

/* ── C and C++ ───────────────────────────────────────────────────────────── */

const cpp = /\.(cc|cpp|cxx|hpp|hh|hxx|cu)$/i;
const header = /\.(h|hpp|hh|hxx)$/i;
/** What gcc says under Run with -Wall -Wextra. Clang leaves out the case that has no break. */
const checks = ["-Wall", "-Wextra", "-Wimplicit-fallthrough"];
/** GNU's own dialect, which is also gcc's default: with plain -std=c17 the C library hides fork, pid_t and most of POSIX. */
export const standard = { c: "-std=gnu17", cpp: "-std=gnu++23" };
/** Flags a Makefile gives the compiler. It is read, never run: opening a file must not execute anything. */
export function makeFlags(text: string) {
  const vars = new Map<string, string>();
  const lines = text.replace(/\\\n/g, " ").split("\n");
  for (const l of lines) {
    const m = /^\s*(?:export\s+|override\s+)*([\w.]+)\s*(\+|:|::|\?)?=\s*([^#]*)/.exec(l);
    if (m)
      vars.set(
        m[1],
        m[2] === "+"
          ? `${vars.get(m[1]) || ""} ${m[3]}`
          : m[2] === "?" && vars.has(m[1])
            ? vars.get(m[1])!
            : m[3].trim(),
      );
  }
  const expand = (s: string, depth = 0): string =>
    depth > 8 ? "" : s.replace(/\$[({]([\w.]+)[)}]/g, (_, n) => expand(vars.get(n) || "", depth + 1));
  const flags = lines
    .flatMap((l) => expand(l).split(/\s+/))
    .map((t) => t.replace(/^\w+[:+?]?=(?=-)/, "").replace(/^(-[ID]\S*)["'](.*)["']$/, "$1$2"));
  return [
    ...new Set(
      flags.flatMap((f, i) =>
        /^-(I|D|U).+|^-(std=|W[a-z]|pthread$|fopenmp$|m(arch|avx|sse|fma)|ansi$|include$)/.test(f) &&
        !/^-W[lap],/.test(f) &&
        !/\$/.test(f)
          ? [f]
          : f === "-I" && flags[i + 1]
            ? ["-I" + flags[i + 1]]
            : [],
      ),
    ),
  ];
}
const MANY = 4000;
function compileCommands(p: Place) {
  const files = p.files();
  const sources = files.filter((f) => /\.(c|h)$/i.test(f) || cpp.test(f));
  const project = ["compile_commands.json", "build/compile_commands.json", "compile_flags.txt"].some((f) =>
    existsSync(join(p.dir, f)),
  );
  const make = ["GNUmakefile", "makefile", "Makefile"].map((f) => join(p.dir, f)).find((f) => existsSync(f));
  const theirs = make ? makeFlags(read(make)) : [];
  const onlyCpp = !files.some((f) => /\.c$/.test(f)) && files.some((f) => cpp.test(f));
  const gcc = which("gcc") || which("clang") || "gcc";
  const gxx = which("g++") || which("clang++") || "g++";
  const out: Record<string, { workingDirectory: string; compilationCommand: string[] }> = {};
  // More than a few thousand would keep the machine busy for an hour. Then only what stands beside the open files is read.
  const near = new Set(p.open().map((f) => dirname(f)));
  const own = sources.length > MANY ? sources.filter((f) => near.has(dirname(f))) : sources;
  for (const f of new Set([...(project ? [] : own), ...p.open().filter((f) => !f.startsWith(p.dir + "/"))])) {
    const inside = f.startsWith(p.dir + "/");
    const stem = f.replace(/\.[^.]+$/, "");
    const isHeader = header.test(f) || !inside;
    // A .h says nothing about its language. Its neighbours do, and outside the workspace its folder does.
    const plus =
      cpp.test(f) ||
      (isHeader &&
        (inside
          ? onlyCpp || files.some((o) => cpp.test(o) && o.startsWith(stem + "."))
          : !extname(f) || f.includes("/c++/")));
    const std = plus ? standard.cpp : standard.c;
    const flags =
      inside && theirs.length
        ? theirs
            .filter((t) => !t.startsWith("-std=") || t.includes("++") === plus)
            .map((t) => (t.startsWith("-I") ? "-I" + resolve(p.dir, t.slice(2)) : t))
        : checks;
    out[f] = {
      workingDirectory: p.dir,
      compilationCommand: [
        plus ? gxx : gcc,
        ...(isHeader ? [plus ? "-xc++-header" : "-xc-header"] : []),
        ...(flags.some((t) => t.startsWith("-std=")) ? [] : [std]),
        ...flags,
        "-c",
        f,
      ],
    };
  }
  for (const f of p.memo.readers ?? [])
    out[f] = { workingDirectory: dirname(f), compilationCommand: [gcc, standard.c, "-c", f] };
  // Read anew each time it is asked for in another way (`nudge`).
  if (p.memo.turn) {
    const f = headers.nothing();
    out[f] = { workingDirectory: dirname(f), compilationCommand: [gcc, standard.c, `-DTURN=${p.memo.turn}`, "-c", f] };
  }
  return out;
}
/** Four spaces and braces like the starters. clangd looks for this file in the folders above a source file. */
function cStyle() {
  const f = join(home, ".clang-format");
  if (!existsSync(f) && !existsSync(join(homedir(), ".clang-format")))
    writeFileSync(
      f,
      "# How C and C++ are formatted. Yours to change. A .clang-format inside a workspace wins over this one.\nBasedOnStyle: LLVM\nIndentWidth: 4\nColumnLimit: 100\nBreakBeforeBraces: Linux\nAllowShortFunctionsOnASingleLine: Inline\nSortIncludes: Never\n",
    );
}

/* ── Rust ────────────────────────────────────────────────────────────────── */

/** The compiler's word on a program without Cargo. */
async function rustCheck(p: Place, file: string) {
  if (above(file, p.dir, "Cargo.toml")) return { program: file, found: crates.unasked(file, p), partly: true };
  // One that has only now been made is not in the list yet.
  const program = crates.programOf(file, crates.rustRoots([...new Set([...p.files(), file])]));
  const kind = /\bfn\s+main\b/.test(read(program)) ? "bin" : "lib";
  const out = join(cache, `check-${randomUUID()}.rmeta`);
  const lent = await p.packages.externsOf(program).catch(() => []); // without them it says which are missing
  const args = ["--edition", p.memo.edition, "--crate-type", kind, "--error-format=json", "--emit=metadata", ...lent];
  const said = await p.tools
    .run(p.memo.rustc, [...args, "-o", out, program], { cwd: p.dir, ms: 30_000, all: true })
    .catch((e) => String(e.message));
  rmSync(out, { force: true });
  const texts = new Map<string, string[] | undefined>();
  const lines = (f: string) => {
    if (!texts.has(f)) texts.set(f, f.startsWith(p.dir + "/") ? read(f).split("\n") : undefined);
    return texts.get(f);
  };
  const found = said.split("\n").flatMap((l) => {
    try {
      return fromRustc(JSON.parse(l), lines) ?? [];
    } catch {
      return [];
    }
  });
  const files = Map.groupBy(rust(found), (d) => d.path);
  return {
    program,
    found: [...files].flatMap(([path, l]) => crates.told(l, read(path), path, p).map((d) => ({ ...d, path }))),
  };
}
const edition = (version: string) =>
  /^1\.(\d+)/.test(version) && Number(version.split(".")[1]) >= 85 ? "2024" : "2021";

/* ── Zig ─────────────────────────────────────────────────────────────────── */

const zigLine = /^(.+?):(\d+):(\d+): (error|note): (.+)$/;

/** While you type a call, the start of its description is enough. numpy sends a hundred kilobytes, once for every overload. */
export const signatures = (r: any) => {
  for (const s of r?.signatures || []) {
    const v = s.documentation?.value;
    if (v?.length > 400) s.documentation.value = v.slice(0, v.indexOf("\n\n", 160) >>> 0).slice(0, 600);
  }
  return r;
};

/** What a call takes is shown as soon as the call stands there. Some servers ask for that, others leave it to the editor. */
export const calls = (r: any) => {
  for (const i of r?.items ?? r ?? [])
    if (!i.command && i.insertTextFormat === 2 && /[\w>!]\(\$/.test(i.textEdit?.newText ?? i.insertText ?? ""))
      i.command = { command: "editor.action.triggerParameterHints", title: "" };
  return r;
};

export const specs: Record<string, Spec> = {
  clangd: {
    tool: "clangd",
    async launch(p) {
      const { path: cmd } = await p.tools.ensure("clangd");
      cStyle();
      p.memo.readers = headers.readers(p);
      p.memo.declared = headers.declarations(p);
      const drivers = ["gcc", "g++", "cc", "c++", "clang", "clang++"]
        .map(which)
        .filter(Boolean)
        .flatMap((d) => [d!, d + "-*"]);
      return {
        cmd,
        args: [
          "--background-index",
          "--background-index-priority=normal", // somebody may be waiting for a new name
          "-j=4",
          "--completion-style=bundled",
          "--header-insertion=iwyu",
          "--header-insertion-decorators=0",
          "--limit-results=400", // after one letter printf is not among the first hundred
          "--rename-file-limit=1000",
          "--use-dirty-headers",
          "--pch-storage=memory",
          "--log=error",
          "--debug-origin", // where it has a name from: whether that is at hand (headers.ts)
          ...(drivers.length ? ["--query-driver=" + drivers.join(",")] : []),
        ],
        env: { XDG_CACHE_HOME: cache },
        init: { compilationDatabaseChanges: compileCommands(p), fallbackFlags: checks },
      };
    },
    settings: (p) => ({ compilationDatabaseChanges: compileCommands(p) }),
    // It makes its index anew when it has nothing left to read. A file that it reads while it does so is in none until something else
    // changes: its names cannot be found, and are left as they are when they are renamed elsewhere. One more thing to read ends that.
    nudge: (p) => void (p.memo.turn = (p.memo.turn ?? 0) + 1),
    tells: true,
    shown: /\.(c|h|cc|cpp|cxx|hpp|hh|hxx|cu)$/i,
    fitting: (list, text, path, p) => headers.told(slips.c(list, text, path), text, path, p),
    around: headers.around,
    diagnose: complaint,
    mend: {
      "textDocument/hover": cHover,
      // In front of the numbers of a list `[0]=` says nothing.
      "textDocument/inlayHint": (r: any[]) =>
        r.filter((h) => !/^\[\d+\]=/.test(typeof h.label === "string" ? h.label : (h.label[0]?.value ?? ""))),
      "textDocument/codeAction": (r: any[], _, asked) => {
        const ours = asked.context.diagnostics.some((d: any) =>
          d.fixes?.some((f: any) => /^Add #include/.test(f.title)),
        );
        return r
          .filter((a) => !(ours && /^Include <.+> for symbol /.test(a.title)))
          .map((a) => ({
            ...a,
            title: a.title
              .replace(/^'(.+)' declared here$/, "Change to $1")
              .replace(/^Change '(.+)' to '(.+)'$/, "Change to $2")
              .replace(/^Include (<.+>) for symbol .+$/, "Add #include $1")
              .replace(/^Remove #include directive$/, "Remove this #include")
              .replace(/^Remove all unused includes$/, "Remove every #include that is not used"),
          }));
      },
    },
  },

  basedpyright: {
    tool: "basedpyright",
    seen,
    fitting: (list, text, path, p) =>
      slips
        .python(absent(certain(fitting(list, text, path), text), text, path, p), text)
        .filter((d) => !(d.code === "reportReturnType" && slips.unwritten(text, d.range.start.line))),
    diagnose: (d) => ({ ...d, said: d.said ?? d.message, message: clear(python(d.message)) }),
    mend: {
      "textDocument/inlayHint": (r: any[]) =>
        r
          .map((h) => ({
            ...h,
            label:
              typeof h.label === "string" ? clear(h.label) : h.label.map((p: any) => ({ ...p, value: clear(p.value) })),
          }))
          .filter(telling),
      // To be quiet about a complaint is offered last, and only for those that one sees.
      "textDocument/codeAction": (r: any[], _, asked) => {
        const quiet = (a: any) => /^Add `# pyright: ignore\[(\w+)\]`/.exec(a.title)?.[1];
        const seen = new Set(asked.context.diagnostics.map((d: any) => d.code));
        return [
          ...r.filter((a) => !quiet(a)),
          ...r.filter((a) => seen.has(quiet(a))).map((a) => ({ ...a, title: `Ignore ${quiet(a)} here` })),
        ];
      },
    },
    async launch(p) {
      const { path: script } = await p.tools.ensure("basedpyright");
      p.memo.python = p.tools.quickPython(p.dir);
      return { cmd: process.execPath, args: ["--max-old-space-size=3072", script, "--stdio"] };
    },
    async later(p, more) {
      const now = p.memo.python;
      p.memo.python = await p.python(wanted(p), more ? now : undefined);
      if (more && p.memo.python === now) return;
      p.memo.lists?.clear();
      const { names } = modules(p.memo.python);
      const spelled = () => (p.memo.spelled = spell(names.folder, p.memo.site, names));
      void names.learn(p.tell).then(() => {
        if (modules(p.memo.python).names !== names) return; // it is another one by now
        p.memo.lists?.clear(); // what is new has been read now
        if (!p.memo.spelled?.length && spelled().length) p.follow();
        p.again();
      });
      p.memo.site = await names.where;
      await names.first;
      spelled();
      names.files(p.files());
      types(p.tools).then(
        (dirs) => {
          p.memo.types = dirs;
          p.follow();
        },
        () => {}, // without them it knows less of pandas and sklearn, and nothing else is missing
      );
    },
    wants: imports,
    doubtful: (d) => d.code === "reportMissingImports" || d.code === "reportAttributeAccessIssue",
    lent: (p, wanted) => lent(wanted, p.memo.site ?? []),
    around: python_,
    files: (p) => p.memo.python && modules(p.memo.python).names.files(p.files()),
    first: "textDocument/completion", // 400 ms, and 40 from then on
    warm,
    settings: (p) => ({
      python: { pythonPath: p.memo.python || "python3" },
      basedpyright: {
        disableOrganizeImports: true,
        analysis: {
          typeCheckingMode: "standard",
          extraPaths: [...(p.memo.path ?? []), ...(p.memo.types ?? []), ...(p.memo.spelled ?? [])],
          autoImportCompletions: false, // python/names.ts has them from every package, and knows which are likely
          useLibraryCodeForTypes: true,
          autoSearchPaths: true,
          diagnosticMode: "openFilesOnly",
          inlayHints: { variableTypes: true, callArgumentNames: false, functionReturnTypes: true, genericTypes: false },
          // Red is for what will not run. Python runs happily when only the types disagree, so those are amber.
          diagnosticSeverityOverrides: {
            reportMissingModuleSource: "none",
            reportMissingTypeStubs: "none",
            reportUnusedExpression: "none",
            reportUnusedCoroutine: "warning",
            ...Object.fromEntries(
              [
                "MissingImports",
                "ArgumentType",
                "AssignmentType",
                "AttributeAccessIssue",
                "CallIssue",
                "IndexIssue",
                "OperatorIssue",
                "ReturnType",
                "GeneralTypeIssues",
                "OptionalMemberAccess",
                "OptionalSubscript",
                "OptionalIterable",
                "OptionalCall",
                "OptionalOperand",
                "PossiblyUnbound",
                "PossiblyUnboundVariable",
                "RedeclaredClass",
                "TypedDictNotRequiredAccess",
                "PrivateImportUsage",
                "FunctionMemberAccess",
                "IncompatibleMethodOverride",
                "IncompatibleVariableOverride",
              ].map((r) => ["report" + r, "warning"]),
            ),
          },
        },
      },
    }),
  },
  // Formatting, imports, and the few checks that catch real mistakes rather than taste.
  ruff: {
    tool: "ruff",
    seen,
    fitting,
    async launch(p) {
      return {
        cmd: (await p.tools.ensure("ruff")).path,
        args: ["server"],
        init: {
          settings: {
            configurationPreference: "filesystemFirst",
            showSyntaxErrors: false,
            lint: { select: ["F5", "F63", "F70", "F811", "B006", "B023", "PLE"] },
          },
        },
      };
    },
  },

  "rust-analyzer": {
    tool: "rust-analyzer",
    fitting: (list, text, path, p) => crates.told(rust(list), text, path, p),
    around: crates.around,
    async launch(p) {
      const [{ path: cmd }, rustc] = await Promise.all([p.tools.ensure("rust-analyzer"), p.tools.ensure("rust")]);
      p.memo.edition = edition(rustc.version);
      p.memo.rustc = rustc.path;
      p.memo.sysroot = (await p.tools.run(rustc.path, ["--print", "sysroot"])).trim();
      p.memo.source = await p.tools.rustSource().catch(() => undefined); // offline: everything but the insides of std still works
      const bin = join(p.memo.sysroot, "bin");
      return { cmd, args: [], env: { PATH: path(bin) }, init: this.settings!(p)["rust-analyzer"] };
    },
    mend: {
      "textDocument/codeAction": (r: any[]) => r.map((a) => ({ ...a, title: wayOut(a.title) })),
      // The path and the declaration come as two blocks. One is enough.
      "textDocument/hover": (r) => {
        const v = r.contents?.value;
        return v
          ? {
              ...r,
              contents: {
                kind: "markdown",
                value: v.replace(/^\s*```rust\n(\S+)\n```\n+```rust\n/, "```rust\n// $1\n"),
              },
            }
          : r;
      },
    },
    settings(p) {
      const { cargo, linkedProjects } = crates.projects(p);
      // To understand a project it builds it, and that runs its build scripts and macros: a stranger's programs, until the
      // reader has run something here. Even to ask cargo what is in it starts the compiler, or what .cargo/config.toml calls so.
      const reading = cargo && !ran(p.dir);
      const own = join(p.memo.sysroot ?? "", "bin/rustc");
      return {
        "rust-analyzer": {
          cargo: {
            targetDir: true,
            ...(p.memo.source ? { sysrootSrc: p.memo.source } : {}),
            ...(reading
              ? {
                  buildScripts: { enable: false },
                  extraEnv: {
                    RUSTC_WRAPPER: "",
                    RUSTC_WORKSPACE_WRAPPER: "",
                    RUSTC: existsSync(own) ? own : p.memo.rustc,
                  },
                }
              : {}),
          },
          ...(reading ? { procMacro: { enable: false } } : {}),
          checkOnSave: cargo && !reading,
          completion: { postfix: { enable: true } },
          hover: { actions: { enable: false } },
          inlayHints: { closingBraceHints: { enable: false } },
          notifications: { cargoTomlNotFound: false },
          lens: { enable: false },
          linkedProjects,
        },
      };
    },
    check: rustCheck,
    along: (paths) => paths.filter((f) => basename(f) === "Cargo.toml"),
  },

  zls: {
    tool: "zls",
    mend: {
      // For any place it offers every fix in the file.
      "textDocument/codeAction": (r: any[], _, asked) =>
        r.filter((a) => {
          const edits: any[] = Object.values(a.edit?.changes ?? {}).flat();
          const { start, end } = asked.range;
          return (
            a.kind !== "quickfix" || edits.some((e) => e.range.end.line >= start.line && e.range.start.line <= end.line)
          );
        }),
    },
    fitting: (list, text, path, p) =>
      ziglang.told(
        slips.zig(list).map((d) => ({ ...d, path })),
        p,
        () => text,
      ),
    around: ziglang.around,
    async launch(p) {
      const zig = (await p.tools.ensure("zig")).path;
      p.memo.zig = zig;
      return {
        cmd: (await p.tools.ensure("zls")).path,
        args: [],
        env: { PATH: path(dirname(zig)), XDG_CACHE_HOME: cache },
        init: this.settings!(p).zls,
      };
    },
    settings: (p) => ({
      zls: {
        zig_exe_path: p.memo.zig,
        enable_snippets: true,
        enable_argument_placeholders: true,
        // It runs the project's build.zig, which is a program too.
        enable_build_on_save: existsSync(join(p.dir, "build.zig")) && ran(p.dir),
        inlay_hints_hide_redundant_param_names: true,
      },
    }),
    // zls checks grammar only. The compiler finds the rest, for a program it can start from.
    async check(p, file) {
      if (existsSync(join(p.dir, "build.zig")) || !/\bpub\s+fn\s+main\b/.test(read(file))) return;
      const said = await p.tools
        .run(
          p.memo.zig,
          [
            "build-exe",
            "-fno-emit-bin",
            "--color",
            "off",
            "--cache-dir",
            join(cache, "zig"),
            "--global-cache-dir",
            join(cache, "zig"),
            file,
          ],
          { cwd: p.dir, ms: 30_000, all: true },
        )
        .catch((e) => String(e.message));
      const out: any[] = [];
      for (const l of said.split("\n")) {
        const m = zigLine.exec(l);
        if (!m) continue;
        const at = resolve(p.dir, m[1]);
        const line = Number(m[2]) - 1;
        const character = Number(m[3]) - 1;
        const word = /^[\w.]*/.exec((read(at).split("\n")[line] || "").slice(character))![0].length || 1;
        const range = { start: { line, character }, end: { line, character: character + word } };
        if (m[4] === "error")
          out.push({ path: at, range, severity: 1, source: "zig", message: m[5], relatedInformation: [] });
        else out.at(-1)?.relatedInformation.push({ location: { uri: "file://" + at, range }, message: m[5] });
      }
      return { program: file, found: ziglang.told(slips.zig(out), p) };
    },
  },

  gopls: {
    tool: "gopls",
    around: golang.around,
    async launch(p) {
      const go = (await p.tools.ensure("go")).path;
      p.memo.goroot = (await p.tools.run(go, ["env", "GOROOT"])).trim();
      return {
        cmd: (await p.tools.ensure("gopls")).path,
        args: [],
        env: { PATH: path(dirname(go)) },
        init: this.settings!(p).gopls,
      };
    },
    fitting: (list, text, path, p) => golang.told(slips.go(list, text), text, path, p),
    // A folder of loose programs, each run on its own, is not one broken package.
    diagnose: (d) =>
      /^(main redeclared in this block|other declaration of main|C source files not allowed)/.test(d.message)
        ? undefined
        : d,
    settings: (p) => ({
      gopls: {
        // Files that are in no module find what the desk keeps for them, as they do when they run.
        env: p.files().some((f) => /^go\.(mod|work)$/.test(basename(f))) ? {} : goWork(join(p.dir, "a.go"), p.dir),
        semanticTokens: true,
        diagnosticsDelay: "300ms", // of itself it waits a second
        usePlaceholders: true,
        completeUnimported: true,
        hints: {
          parameterNames: true,
          assignVariableTypes: true,
          rangeVariableTypes: true,
          constantValues: true,
          compositeLiteralFields: true,
        },
      },
    }),
  },

  // The native compiler is its own language server: it starts in milliseconds and fetches typings (Node's, a library's) by itself, into our cache.
  typescript: {
    tool: "typescript",
    pull: node.problems,
    along: node.along,
    fitting: node.told,
    around: node.around,
    // Files without an import or export share one global scope: two exercises that both declare `sum` would clash and take each
    // other's types. Here each file is a program of its own, unless a project or a web page says how they belong together.
    tail: (p, text) =>
      /^\s*(import|export)\b|\brequire\(|\bmodule\.exports\b/m.test(text) ||
      p.files().some((f) => /([jt]sconfig\.json|\.html)$/.test(f))
        ? ""
        : "\nexport {};\n",
    mend: {
      ...Object.fromEntries(
        ["formatting", "rangeFormatting", "onTypeFormatting"].map((m) => [
          "textDocument/" + m,
          (edits: any[], text: string) => {
            const last = text.split("\n").length - 1;
            return edits.filter((e) => e.range.end.line <= last);
          },
        ]),
      ),
    },
    async launch(p) {
      return {
        cmd: (await p.tools.ensure("typescript")).path,
        args: ["--lsp", "--stdio"],
        env: { PATH: path(), XDG_CACHE_HOME: cache, npm_config_cache: join(cache, "npm") },
      };
    },
    settings: () => ({
      "js/ts": {
        preferences: { useAliasesForRenames: false, quoteStyle: "auto", jsxAttributeCompletionStyle: "auto" },
        suggest: { completeFunctionCalls: false, autoImports: true },
        inlayHints: {
          parameterNames: { enabled: "literals" },
          variableTypes: { enabled: true },
          functionLikeReturnTypes: { enabled: true },
          enumMemberValues: { enabled: true },
        },
      },
    }),
  },

  "bash-language-server": {
    tool: "bash-language-server",
    fitting: shell.told,
    around: shell.around,
    async launch(p) {
      const script = (await p.tools.ensure("bash-language-server")).path;
      p.memo.shellcheck = (await p.tools.ensure("shellcheck")).path;
      p.memo.shfmt = (await p.tools.ensure("shfmt")).path;
      return { cmd: process.execPath, args: [script, "start"] };
    },
    settings: (p) => ({
      bashIde: {
        shellcheckPath: p.memo.shellcheck,
        shfmt: { path: p.memo.shfmt, caseIndent: true, spaceRedirects: true },
        globPattern: "**/*@(.sh|.bash)",
        logLevel: "error",
      },
    }),
    mend: {
      // What mends the code first, in words; then the ways to have ShellCheck be quiet about it.
      "textDocument/codeAction": (r: any[]) => {
        const quiet = (a: any) => /^Disable ShellCheck rule (\w+) for (\w+)/.exec(a.title);
        const says = (a: any) => /^Apply fix/.test(a.title) && a.diagnostics?.[0]?.message.replace(/\.$/, "");
        // What the shell cannot read is not to be ignored.
        const broken = (a: any) => /^SC10(?!9)/.test(quiet(a)?.[1] ?? "");
        return [...r.filter((a) => !quiet(a)), ...r.filter((a) => quiet(a) && !broken(a))].map((a) => {
          const [, rule, where] = quiet(a) ?? [];
          return {
            ...a,
            title: rule ? `Ignore ${rule} ${where === "this" ? "here" : "in this file"}` : says(a) || a.title,
          };
        });
      },
      // It answers with the whole manual. What it is and how it is called fits in a hover; the rest is one click away.
      "textDocument/hover": (r) => {
        const v = r?.contents?.value;
        if (!v?.startsWith("``` man")) return r;
        const [, name = "", use = ""] = /NAME\n([\s\S]*?)\n\n(?:SYNOPSIS\n([\s\S]*?)\n\n(?=\S))?/.exec(v) || [];
        const trim = (s: string) => s.replace(/^ {7}/gm, "").trim();
        return {
          ...r,
          contents: {
            kind: "markdown",
            value:
              [trim(name), use && "```bash\n" + trim(use).split("\n").slice(0, 8).join("\n") + "\n```"]
                .filter(Boolean)
                .join("\n\n") || v.slice(0, 1200),
          },
        };
      },
    },
  },
};
