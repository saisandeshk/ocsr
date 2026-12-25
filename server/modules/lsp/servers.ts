// How each language server is started and set up, so that it understands a folder of loose files as well as a real project.
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { basename, dirname, extname, join, resolve } from "node:path";
import { cache, home } from "../../config.ts";
import { searchPath, which, type Tools } from "../../tools.ts";
import { fitting, seen } from "../cells/checks.ts";
import { certain, telling } from "./certain.ts";
import { clang, rust, shell, unended } from "./wording.ts";

/** Where a server works. `files` lists the workspace's files, `open` what is open, both as full paths. `memo` is the server's own. */
export type Place = {
  dir: string;
  tools: Tools;
  /** The Python that runs this folder's programs. */
  python: () => Promise<string>;
  files: () => string[];
  open: () => string[];
  memo: Record<string, any>;
};
export type Launch = { cmd: string; args: string[]; env?: Record<string, string>; init?: any };
export type Spec = {
  tool: string;
  launch: (p: Place) => Promise<Launch>;
  /** What the server may ask for. Asked again when files come and go, and sent on when the answer changed. */
  settings?: (p: Place) => any;
  /** Slow preparation that may finish after the server is up. The settings are asked again afterwards. */
  later?: (p: Place) => Promise<unknown>;
  /** It only reports problems when asked. */
  pull?: boolean;
  /** It learns of a file that changed or went while closed only by being shown it. */
  shown?: RegExp;
  /** It says when it begins to read all files and when it is done, even when it knew them already. */
  tells?: boolean;
  /** What it is given instead of a text, as many lines of the same length. */
  seen?: (text: string, path: string) => string;
  /** Which of the problems it reports are any. */
  fitting?: (list: any[], text: string, path: string) => any[];
  /** Changes a reported problem, one of `all` in its file, or drops it by returning nothing. A message it rewrites stays in `said`: servers look for fixes by it, and by `range`: where it is shown instead goes to `at`. */
  diagnose?: (d: any, all: any[], text: string) => any;
  /** Changes an answer on its way out. `text` is the document it is about, `asked` what was asked. */
  mend?: Record<string, (result: any, text: string, asked: any) => any>;
  /** Added below a document's text, for the server only. */
  tail?: (p: Place, text: string) => string;
  /** A check with the real compiler after a save, for what the server does not notice itself. */
  check?: (p: Place, path: string) => Promise<any[]>;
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
        : ["-Wall", "-Wextra"];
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

/** Comments written for Doxygen, as people would write them. */
const plainDoc = (s: string) =>
  s
    .replace(/^\s*@(ingroup|headerfile|since|brief\s*$).*\n?/gm, "")
    .replace(/@(brief|details|note|remarks?)\s+/g, "")
    .replace(/^\s*@t?param(?:\[\w+\])?\s+(\S+)\s*/gm, "\n- `$1` ")
    .replace(/^\s*@returns?\s+/gm, "\nReturns ")
    .replace(/[@\\][cp]\s+(\S+)/g, "`$1`")
    .replace(/\\?<a [^>]*>([\s\S]*?)\\?<\/a>/g, "$1")
    .replace(/%(?=\w)/g, "")
    .replace(/^ {1,3}/gm, "")
    .trim();
/** clangd's hover, arranged like the synopsis of a manual page: what to include, the declaration, then the words. */
export function cHover(r: any) {
  const v: string = r?.contents?.value || "";
  const code = /\n?```cpp\n([\s\S]*?)\n```\s*$/.exec(v);
  if (!code) return r;
  const from = /^provided by `(.+)`$/m.exec(v)?.[1];
  const text = v
    .slice(0, code.index)
    .replace(/^### .*\n/, "")
    .replace(/^provided by .*\n/m, "")
    .replace(/^→ .*\n/m, "")
    .replace(/^Parameters:\n\n(?:- .*\n)+/m, "")
    .replace(/^---$/gm, "")
    .replace(/^Type: .*$/m, "");
  const facts = [...text.matchAll(/^(?:Value = .+|Size: .+|Offset: .+)$/gm)].map((m) => m[0].trim());
  const words = plainDoc(text.replace(/^(?:Value = |Size: |Offset: ).*$/gm, ""));
  return {
    ...r,
    contents: {
      kind: "markdown",
      value: [
        "```cpp\n" + (from && !/^#define/.test(code[1]) ? `#include ${from}\n` : "") + code[1] + "\n```",
        facts.join(" · "),
        words,
      ]
        .filter(Boolean)
        .join("\n\n"),
    },
  };
}

/* ── Rust ────────────────────────────────────────────────────────────────── */

/** The files that are programs or libraries of their own: every .rs that no other file includes with `mod`. */
export function rustRoots(files: string[], text = read) {
  const rs = files.filter((f) => f.endsWith(".rs"));
  const parts = new Set<string>();
  for (const f of rs) {
    const at = /^(main|lib|mod)\.rs$/.test(basename(f)) ? dirname(f) : f.slice(0, -3);
    for (const m of text(f).matchAll(/^\s*(?:pub(?:\([^)]*\))?\s+)?mod\s+(\w+)\s*;/gm))
      for (const c of [
        join(at, m[1] + ".rs"),
        join(at, m[1], "mod.rs"),
        join(dirname(f), m[1] + ".rs"),
        join(dirname(f), m[1], "mod.rs"),
      ])
        if (c !== f) parts.add(c);
  }
  return rs.filter((f) => !parts.has(f));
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

export const specs: Record<string, Spec> = {
  clangd: {
    tool: "clangd",
    async launch(p) {
      const { path: cmd } = await p.tools.ensure("clangd");
      cStyle();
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
          "--completion-style=detailed",
          "--header-insertion=iwyu",
          "--header-insertion-decorators=0",
          "--limit-results=100",
          "--rename-file-limit=1000",
          "--use-dirty-headers",
          "--pch-storage=memory",
          "--log=error",
          ...(drivers.length ? ["--query-driver=" + drivers.join(",")] : []),
        ],
        env: { XDG_CACHE_HOME: cache },
        init: { compilationDatabaseChanges: compileCommands(p), fallbackFlags: ["-Wall", "-Wextra"] },
      };
    },
    settings: (p) => ({ compilationDatabaseChanges: compileCommands(p) }),
    tells: true,
    shown: /\.(c|h|cc|cpp|cxx|hpp|hh|hxx|cu)$/i,
    // A template of the C++ library that cannot be made is reported where it is used. What follows from that inside the
    // library is put on the #include, which is not to blame, and the way there fills a screen: both are left out.
    diagnose(d, all, text) {
      const inside = (n: any) => /\/c(\+\+|%2B%2B)\//i.test(n?.location.uri);
      const notes = d.relatedInformation as any[] | undefined;
      if (/^In included file: /.test(d.message) && inside(notes?.[0]))
        if (all.some((o) => /^In template: /.test(o.message))) return;
      return {
        ...d,
        said: d.message,
        at: unended(d, text),
        message: clang(d.message),
        relatedInformation: notes?.filter(
          (n) =>
            !/^(In instantiation|Candidate template ignored)/.test(n.message) ||
            !(inside(n) || n.location.range.start.line === d.range.start.line),
        ),
        // An include you have not used yet is not worth a warning; it only fades.
        ...(d.code === "unused-includes" ? { severity: 4, tags: [1] } : {}),
      };
    },
    mend: { "textDocument/hover": cHover },
  },

  basedpyright: {
    tool: "basedpyright",
    seen,
    fitting: (list, text, path) => certain(fitting(list, text, path), text),
    mend: {
      "textDocument/inlayHint": (r: any[]) => r.filter(telling),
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
    async later(p) {
      p.memo.python = await p.python();
    },
    settings: (p) => ({
      python: { pythonPath: p.memo.python || "python3" },
      basedpyright: {
        disableOrganizeImports: true,
        analysis: {
          typeCheckingMode: "standard",
          extraPaths: p.memo.path ?? [],
          autoImportCompletions: true,
          useLibraryCodeForTypes: true,
          autoSearchPaths: true,
          diagnosticMode: "openFilesOnly",
          inlayHints: { variableTypes: true, callArgumentNames: true, functionReturnTypes: true, genericTypes: false },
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
    fitting: rust,
    async launch(p) {
      const [{ path: cmd }, rustc] = await Promise.all([p.tools.ensure("rust-analyzer"), p.tools.ensure("rust")]);
      p.memo.edition = edition(rustc.version);
      p.memo.rustc = rustc.path;
      p.memo.sysroot = (await p.tools.run(rustc.path, ["--print", "sysroot"])).trim();
      p.memo.source = await p.tools.rustSource().catch(() => undefined); // offline: everything but the insides of std still works
      const bin = join(p.memo.sysroot, "bin");
      return { cmd, args: [], env: { PATH: path(bin) }, init: this.settings!(p)["rust-analyzer"] };
    },
    // The path and the declaration come as two blocks. One is enough.
    mend: {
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
      const cargo = existsSync(join(p.dir, "Cargo.toml")) || p.files().some((f) => basename(f) === "Cargo.toml");
      const roots = cargo ? [] : rustRoots(p.files());
      return {
        "rust-analyzer": {
          cargo: { targetDir: true, ...(p.memo.source ? { sysrootSrc: p.memo.source } : {}) },
          checkOnSave: true,
          completion: { postfix: { enable: true } },
          hover: { actions: { enable: false } },
          inlayHints: { closingBraceHints: { enable: false } },
          notifications: { cargoTomlNotFound: false },
          lens: { enable: false },
          // Without Cargo each loose file is a program of its own, and the compiler itself checks it after a save: that is where borrow errors come from.
          ...(cargo
            ? {}
            : {
                linkedProjects: [
                  {
                    sysroot: p.memo.sysroot,
                    sysroot_src: p.memo.source,
                    crates: roots.map((root_module) => ({
                      root_module,
                      edition: p.memo.edition,
                      deps: [],
                      is_workspace_member: true,
                      cfg: ["debug_assertions"],
                    })),
                  },
                ],
                check: {
                  overrideCommand: [
                    process.execPath,
                    join(import.meta.dirname, "rustcheck.ts"),
                    p.memo.rustc,
                    p.memo.edition,
                    p.dir,
                    "$saved_file",
                  ],
                },
              }),
        },
      };
    },
  },

  zls: {
    tool: "zls",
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
        enable_build_on_save: existsSync(join(p.dir, "build.zig")),
        inlay_hints_hide_redundant_param_names: true,
      },
    }),
    // zls checks grammar only. The compiler finds the rest, for a program it can start from.
    async check(p, file) {
      if (existsSync(join(p.dir, "build.zig")) || !/\bpub\s+fn\s+main\b/.test(read(file))) return [];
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
        .then(
          () => "",
          (e) => String(e.message),
        );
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
      return out;
    },
  },

  gopls: {
    tool: "gopls",
    // Pages it would open in a browser on this machine, where nobody sits.
    mend: { "textDocument/codeAction": (r: any[]) => r.filter((a) => !/^Browse /.test(a.title)) },
    async launch(p) {
      const go = (await p.tools.ensure("go")).path;
      p.memo.go = go;
      return {
        cmd: (await p.tools.ensure("gopls")).path,
        args: [],
        env: { PATH: path(dirname(go)) },
        init: this.settings!(p).gopls,
      };
    },
    // A folder of loose programs, each run on its own, is not one broken package.
    diagnose: (d) =>
      /^(main redeclared in this block|other declaration of main|C source files not allowed)/.test(d.message)
        ? undefined
        : d,
    settings: () => ({
      gopls: {
        semanticTokens: true,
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
    pull: true,
    // Files without an import or export share one global scope: two exercises that both declare `sum` would clash and take each
    // other's types. Here each file is a program of its own, unless a project or a web page says how they belong together.
    tail: (p, text) =>
      /^\s*(import|export)\b|\brequire\(|\bmodule\.exports\b/m.test(text) ||
      p.files().some((f) => /([jt]sconfig\.json|\.html)$/.test(f))
        ? ""
        : "\nexport {};\n",
    mend: Object.fromEntries(
      ["textDocument/formatting", "textDocument/rangeFormatting", "textDocument/onTypeFormatting"].map((m) => [
        m,
        (edits: any[], text: string) => {
          const last = text.split("\n").length - 1;
          return edits.filter((e) => e.range.end.line <= last);
        },
      ]),
    ),
    async launch(p) {
      return {
        cmd: (await p.tools.ensure("typescript")).path,
        args: ["--lsp", "--stdio"],
        env: { PATH: path(), XDG_CACHE_HOME: cache, npm_config_cache: join(cache, "npm") },
      };
    },
    settings: () => ({
      "js/ts": {
        preferences: { useAliasesForRenames: false, quoteStyle: "auto" },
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
    fitting: shell,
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
        return [...r.filter((a) => !quiet(a)), ...r.filter(quiet)].map((a) => {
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
