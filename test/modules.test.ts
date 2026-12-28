// Imported modules in every language but Python: how they are named, which one is missing and how it comes, and what the editor
// knows of them, asked of the real language servers. Nothing is fetched: npm speaks to a registry of our own, cargo takes a crate
// from a folder, Go one from beside its project, and a library of C is laid where the desk would have unpacked it. A test skips
// when its server is not on this machine.
import assert from "node:assert/strict";
import { chmodSync, existsSync, readdirSync } from "node:fs";
import { delimiter, join } from "node:path";
import { after, before, describe, test } from "node:test";
import { headersOf, libraries, libraryOf, libraryWith, proper } from "../server/headers.ts";
import { pkg } from "../server/libs.ts";
import { declared, natural, plainDoc } from "../server/modules/lsp/clang.ts";
import { declarations, included, misnamed, placeholders, sibling } from "../server/modules/lsp/headers.ts";
import { bare } from "../server/modules/lsp/shell.ts";
import { byHand, imports, lacking, missing, unlisted } from "../server/packages.ts";
import { which } from "../server/tools.ts";
import type { RunState } from "../shared/types.ts";
import { startDesk, type Desk } from "./lib/desk.ts";
import { here, packaged, put } from "./lib/packages.ts";
import { scratch } from "./lib/scratch.ts";

test("which packages a program names, and which of them are not here", () => {
  const all = (text: string) => imports(text).map((i) => i.name);
  assert.deepEqual(all('import a from "lodash/fp";\nimport "@scope/pkg/deep";\nexport * from "zod";\n'), ["lodash", "@scope/pkg", "zod"]); // prettier-ignore
  assert.deepEqual(all('const a = require("ws");\nconst b = await import("d3");\n'), ["ws", "d3"]);
  // Files, folders of one's own, Node's, types, comments and strings are none.
  assert.deepEqual(all('import a from "./a.js";\nimport b from "@/b";\nimport c from "~/c";\nimport fs from "node:fs";\nimport "path";\nimport type { D } from "d";\n// import e from "e";\n/* require("f") */\n'), []); // prettier-ignore
  const [one] = imports('import x, {\n  y,\n} from "express";\n');
  assert.deepEqual([one.at, one.end], [25, 32], "the name, for the wavy line");

  assert.deepEqual(lacking("node", "Error: Cannot find module 'lodash/fp'\nRequire stack:\n- /a.js\n"), ["lodash"]);
  assert.deepEqual(lacking("node", "Error: Cannot find module './own.js'\nRequire stack:\n- /a.js\n"), []);
  assert.deepEqual(lacking("rust", "error[E0432]: unresolved import\n = help: you might be missing a crate named `x`\nerror[E0433]: cannot find module or crate `rand` in this scope\n"), ["rand"]); // prettier-ignore
  assert.deepEqual(lacking("go", "a.go:4:2: no required module provides package github.com/google/uuid: go.mod file not found\n"), ["github.com/google/uuid"]); // prettier-ignore

  const top = scratch("ocsr-missing");
  const file = join(top, "app/src/a.ts");
  put(join(top, "app/package.json"), '{ "name": "shop" }');
  put(join(top, "app/node_modules/zod/package.json"), "{}");
  const text = 'import { z } from "zod";\nimport b from "shop/b";\nimport c from "lodash";\n';
  assert.deepEqual(missing(text, file, top).map((i) => i.name), ["lodash"]); // prettier-ignore
  assert.equal(byHand("lodash", file, top), "(cd 'app' && npm install lodash)");
  put(join(top, "app/pnpm-lock.yaml"), "");
  assert.equal(byHand("lodash", file, top), "(cd 'app' && pnpm add lodash)");
  put(join(top, "app/tsconfig.json"), '{ "compilerOptions": { "paths": { "lodash": ["./own"] } } }');
  assert.deepEqual(missing(text, file, top), [], "names may mean something else there");
});

test("Rust: which crates a file names that its project does not list, without asking cargo", () => {
  const top = scratch("ocsr-unlisted");
  const file = join(top, "dice/src/main.rs");
  const all = (text: string) => unlisted(text, file, top).map((c) => c.name);
  assert.deepEqual(all("use rand::Rng;\n"), [], "a file without a project has the desk's own");
  put(join(top, "dice/Cargo.toml"), '[package]\nname = "dice"\n\n[dependencies]\nserde_json = "1"\n');
  assert.deepEqual(all("use rand::Rng;\nuse serde_json::json;\nfn main() { let r = regex::Regex::new(\"a\"); }\n").sort(), ["rand", "regex"]); // prettier-ignore
  assert.deepEqual(unlisted("// rand::\nuse rand::Rng;\n", file, top), [{ name: "rand", from: 14 }], "where it stands");
  // What stands in comments and strings is no name, and neither are a module of one's own and a part of another crate.
  assert.deepEqual(
    all('// use rand::Rng;\n/* use regex::Regex;\n*/\nfn main() { println!("rand::x \\" regex::y"); }\n'),
    [],
  );
  assert.deepEqual(all("mod rand;\nuse rand::own;\n"), []);
  put(join(top, "dice/src/log.rs"), "");
  assert.deepEqual(all("use super::*;\nfn a() { log::write(); }\n"), [], "there is a file for it");
  assert.deepEqual(all("use nom::{bytes::complete::tag, IResult};\n"), ["nom"]);
  assert.deepEqual(all("use tokio::time;\nfn a() { time::sleep(1); }\n"), ["tokio"]);
});

test("C and C++: whose a header is, and which one was meant", () => {
  assert.equal(libraryOf("curl/easy.h")?.name, "libcurl");
  assert.equal(proper("curl/easy.h"), "curl/curl.h", "it is only included whole");
  assert.equal(proper("cstring", true), "string.h");
  assert.equal(proper("cstring"), "cstring");
  assert.equal(libraryWith("sqlite3_open"), "sqlite3.h");
  assert.equal(libraryWith("open"), undefined);
  assert.equal(misnamed("stdoi.h", "a.c")?.right, "stdio.h");
  assert.match(misnamed("iostream", "a.c")!.message, /header of C\+\+, and this file is in C/);
  assert.match(misnamed("conio.h", "a.c")!.message, /^conio\.h belongs to /);
  assert.equal(misnamed("curl/curl.h", "a.c"), undefined);
  assert.equal(misnamed("something/else.h", "a.c"), undefined, "it may be a library that the desk does not know");
  // Each library is found by its own main header, and by no other before it.
  for (const l of libraries) assert.equal(libraryOf(l.main), l, l.main);

  assert.deepEqual(included('  # include  <a/b.h> // "x"'), { name: "a/b.h", own: false, from: 14, to: 19 });
  assert.deepEqual(included('#include "own.h"'), { name: "own.h", own: true, from: 10, to: 15 });
  assert.equal(included("#include <"), undefined);
});

test("C: types of the library by the names under which one writes them", () => {
  assert.equal(natural("void __gnuc_va_list"), "void va_list");
  assert.equal(natural("int setjmp(struct __jmp_buf_tag env[1])"), "int setjmp(jmp_buf env)");
  assert.equal(natural("void qsort(void *base, __compar_fn_t __compar)"), "void qsort(void *base, int (*compar)(const void *, const void *))"); // prettier-ignore
  assert.equal(natural("double _Complex z"), "double complex z");
  assert.equal(natural("__FILE *stream"), "FILE *stream");
});

test("C: what a function takes, as the compiler writes its header out", async (t) => {
  if (!which("gcc") && !which("clang")) return t.skip("no compiler is here");
  const dir = scratch("ocsr-headers");
  const [own, lib] = [join(dir, "c.c"), join(dir, "lib.c")];
  put(own, "");
  put(lib, "#include <some/lib.h>\n");
  const said: Record<string, string> = {
    [own]:
      "extern void *memcpy (void *__restrict __dest, const void *__restrict __src,\n   size_t __n) __attribute__ ((__nothrow__ , __leaf__)) __attribute__ ((__nonnull__ (1, 2)));\nextern int printf (const char *__restrict __format, ...);\nextern __pid_t fork (void) __attribute__ ((__nothrow__));\nstatic __inline int twice (int __x) { return memset (__x, 2); }\n",
    [lib]:
      "__attribute__((__warn_unused_result__)) int lib_open(const char *name, void (*done)(int, void *), int flags);\nint printf(int);\n",
  };
  const run = async (_: string, args: string[]) => said[args.at(-1)!];
  const all = await declarations({ memo: { readers: [own, lib] }, tools: { run } } as any);
  assert.deepEqual([...all.keys()], ["memcpy", "printf", "fork", "twice", "lib_open"], "what is only called is none");
  assert.deepEqual(all.get("memcpy")!.takes, ["void *__restrict dest", "const void *__restrict src", "size_t n"]);
  assert.deepEqual(all.get("printf"), { gives: "int", takes: ["const char *__restrict format, ..."], from: undefined });
  assert.deepEqual(all.get("fork"), { gives: "pid_t", takes: [], from: undefined });
  assert.deepEqual(all.get("lib_open"), { gives: "int", takes: ["const char *name", "void (*done)(int, void *)", "int flags"], from: "some/lib.h" }); // prettier-ignore
  const readline = libraryOf("readline/readline.h")!;
  assert.deepEqual(headersOf(readline), ["readline/readline.h", "readline/history.h"]);
});

test("C and C++: a library says how it is used", () => {
  const dir = scratch("ocsr-pc");
  put(join(dir, "a.pc"), "prefix=/usr\nincludedir=${prefix}/include\nName: a\nRequires: b >= 2.0, c\nCflags: -I${includedir}/a-1.0 -DX\nLibs: -L/usr/lib -la\n"); // prettier-ignore
  put(join(dir, "b.pc"), "Name: b\nRequires: a\nCflags: -I/usr/include/b\nLibs: -lb -la\n");
  assert.deepEqual(pkg("a", [dir]), { include: ["/usr/include/a-1.0", "/usr/include/b"], links: ["-la", "-lb"] });
  assert.deepEqual(pkg("none", [dir]), { include: [], links: [] });
});

test("C and C++: what a library's authors wrote for each other reads as text", () => {
  assert.equal(
    plainDoc("Copy no more than N characters of SRC to DEST.", "char *strncpy(char *__dest, const char *__src, size_t __n)"),
    "Copy no more than `n` characters of `src` to `dest`.",
  ); // prettier-ignore
  const doc = plainDoc("@brief  Add data to the end of the %vector.\n@param  __x  Data to be added.\n\nThis is a typical stack operation, of which nobody needs to say\nmore than this.\n"); // prettier-ignore
  assert.match(doc, /^Add data to the end of the vector\.\n\n- `x` Data to be added\./);
  assert.match(doc, /needs to say more than this\.$/, "a line that is full goes on");
  assert.equal(
    declared("extern int printf(const char *__restrict __format, ...)", "printf"),
    "int printf(const char *format, ...)",
  );
  assert.equal(declared("#define EXIT_FAILURE 1\n\n// Expands to\n1", "EXIT_FAILURE"), "#define EXIT_FAILURE 1");
  assert.equal(
    placeholders("memcpy(${1:void *__restrict dest}, ${2:const void *src}, ${3:size_t})"),
    "memcpy(${1:dest}, ${2:src}, ${3:size_t})",
  );
  const header = "/**\n *  @brief  Adds.\n */\nvoid\nadd(const T& __x);\n\nvoid\nadd(T&& __x)\n{ }\n";
  assert.equal(sibling(header, 7, "add").trim(), "@brief  Adds.");
  assert.equal(sibling(header, 7, "other"), "");
});

test("shell: only what is a command counts as one", () => {
  const text = "# tree\necho 'tree' \"a\n tree\"\ncat <<EOF\ntree\nEOF\ntree .\n";
  const left = bare(text);
  assert.equal(left.length, text.length);
  assert.deepEqual([...left.matchAll(/tree/g)].map((m) => m.index), [text.lastIndexOf("tree")]); // prettier-ignore
  assert.ok(!bare("cat <<EOF\ntree\n").includes("tree"), "nor in one that has no end yet");
});

/* ── The language servers ────────────────────────────────────────────────── */

/** A library that this machine does not have, whichever that is, and a program. */
const triple = process.arch === "arm64" ? "aarch64-linux-gnu" : "x86_64-linux-gnu";
const library = libraries.find(
  (l) =>
    !l.plus && l.main.includes("/") && !["", triple].some((d) => existsSync(join("/usr/include", d, l.main.split("/")[0]))),
); // prettier-ignore
const program = ["tree", "ncdu", "entr", "rlwrap", "pv"].find(
  (p) => !process.env.PATH!.split(delimiter).some((d) => existsSync(join(d, p))),
);

let d: Desk;
let world: Awaited<ReturnType<typeof packaged>>;
before(async () => {
  world = await packaged();
  d = await startDesk({ env: world.env });
});
after(async () => {
  await d.stop();
  world.stop();
});

const until = async <T>(ask: () => T | Promise<T>, ms = 20_000): Promise<T> => {
  for (const end = Date.now() + ms; ; await new Promise((r) => setTimeout(r, 40))) {
    const r = await ask();
    if (r || Date.now() > end) return r;
  }
};
/** A workspace with a file in it that is open in the editor. Nothing when its server is not on this machine. */
async function opened(server: string, path: string, languageId: string, text: string, more?: (dir: string) => void) {
  if (!here(server)) return null;
  const id: string = (await d.api("POST", "/workspaces", { name: server + path })).data.id;
  const dir: string = (await d.api("GET", "/workspaces/" + id)).data.dir;
  put(join(dir, path), text);
  more?.(dir);
  await d.api("GET", `/workspaces/${id}/tree`); // a window that shows the files: from now on changes are heard
  const uri = `file://${dir}/${path}`;
  const headers = { Authorization: "Bearer " + d.key };
  const ws = new WebSocket(`${d.base.replace("http", "ws")}/ws/lsp/${id}/${server}`, { headers } as any);
  const waiting = new Map<number, (r: any) => void>();
  let [phase, next, version] = ["", 1, 1];
  let marks: any[] | undefined;
  const send = (m: object) => ws.send(JSON.stringify({ jsonrpc: "2.0", ...m }));
  ws.onmessage = (e) => {
    const m = JSON.parse(String(e.data));
    if (m.method === "ocsr/state") phase = m.params.phase;
    else if (m.method === "textDocument/publishDiagnostics" && m.params.uri === uri) marks = m.params.diagnostics;
    else if (!m.method) waiting.get(m.id)?.(m.result);
    else if (m.id !== undefined) send({ id: m.id, result: null });
  };
  await new Promise((ok) => (ws.onopen = ok));
  if (!(await until(() => phase === "ready", 12_000))) return void ws.close();
  send({ method: "textDocument/didOpen", params: { textDocument: { uri, languageId, version, text } } });
  const raw = (method: string, params: object) =>
    new Promise<any>((ok) => {
      waiting.set(next, ok);
      send({ id: next++, method, params: { textDocument: { uri }, ...params } });
    });
  const s = {
    id,
    dir,
    ws,
    write(now: string) {
      text = now;
      marks = undefined;
      send({ method: "textDocument/didChange", params: { textDocument: { uri, version: ++version }, contentChanges: [{ text }] } }); // prettier-ignore
    },
    /** Asks at the place of ¦ in a text, which becomes that of the file. */
    at(method: string, marked: string, more = {}) {
      const lines = marked.split("¦")[0].split("\n");
      if (text !== marked.replace("¦", "")) s.write(marked.replace("¦", ""));
      const position = { line: lines.length - 1, character: lines.at(-1)!.length };
      return raw("textDocument/" + method, { position, ...more });
    },
    /** What is offered there, in the order in which it is shown, once `name` is among it. */
    async offered(marked: string, name: string) {
      const list = await until(async () => {
        const r = await s.at("completion", marked);
        const all: any[] = r?.items ?? r ?? [];
        return all.some((i) => i.label.trim().startsWith(name)) && all;
      });
      assert.ok(list, `${name} is not offered at ${marked}`);
      return list.sort((a, b) => ((a.sortText ?? a.label) < (b.sortText ?? b.label) ? -1 : 1));
    },
    /** The mark that says this, with its fixes. */
    async mark(what: RegExp) {
      const m = await until(() => marks?.find((x) => what.test(x.message)));
      assert.ok(m, `nobody says ${what}, but ${JSON.stringify(marks?.map((x) => x.message))}`);
      const fixes: any[] = await raw("textDocument/codeAction", { range: m.range, context: { diagnostics: [m] } });
      return { message: m.message as string, line: m.range.start.line, fixes, titles: fixes.map((f) => f.title) };
    },
    clean: async () => assert.ok(await until(() => marks && !marks.some((x) => x.severity < 3)), `${JSON.stringify(marks?.map((x) => x.message))} is still said`), // prettier-ignore
  };
  return s;
}
/** What Run says of a file. */
async function run(id: string, path: string) {
  const headers = { Authorization: "Bearer " + d.key };
  const ws = new WebSocket(`${d.base.replace("http", "ws")}/ws/run/${id}`, { headers } as any);
  ws.binaryType = "arraybuffer";
  let text = "";
  await new Promise((ok) => (ws.onopen = ok));
  const state = await new Promise<RunState>((ok) => {
    let began = false; // First it tells of the run before.
    ws.onmessage = (e) => {
      if (typeof e.data !== "string") {
        text += Buffer.from(e.data as ArrayBuffer);
        return ws.send(JSON.stringify({ drawn: (e.data as ArrayBuffer).byteLength }));
      }
      const { state } = JSON.parse(e.data);
      if (state && state.phase !== "done" && !began) [began, text] = [true, ""];
      if (began && state?.phase === "done") ok(state);
    };
    ws.send(JSON.stringify({ do: "run", request: { path }, cols: 90, rows: 20 }));
  });
  ws.close();
  return { ...state, text: text.replace(/\x1b\[[\d;]*m/g, "") };
}

describe("with the language servers", { concurrency: 3 }, () => {
  test("JavaScript: a package is missed, comes with a click, and is known at once", async (t) => {
    const code = 'const _ = require("lodash");\n\nconsole.log(_.chunk([1, 2, 3], 2).length);\n';
    const s = await opened("typescript", "a.js", "javascript", code);
    if (!s) return t.skip("the server for TypeScript is not here");
    const m = await s.mark(/lodash/);
    assert.equal(m.message, "lodash is not installed here.");
    assert.deepEqual(m.fixes[0].command, { ...m.fixes[0].command, command: "ocsr.install", arguments: [`file://${s.dir}/a.js`, ["lodash"]] }); // prettier-ignore
    assert.equal((await run(s.id, "a.js")).missing, "lodash", "Run says the same");

    const got = await d.api("POST", "/packages/add", { names: ["lodash"], workspace: s.id, path: "a.js" });
    assert.equal(got.status, 200, JSON.stringify(got.data));
    await s.clean();
    const after = await run(s.id, "a.js");
    assert.ok(after.ok && /^2\b/m.test(after.text), after.text);
    const [first] = await s.offered(code.replace("_.chunk", "_.¦chunk"), "chunk");
    assert.equal(first.label, "chunk");
    const pack = await s.at("hover", code.replace("lodash", "lod¦ash"));
    assert.equal(pack.contents.value, "**lodash** 1.0.0", "what it is, and no link that stands below it anyway");
    const context = { triggerKind: 2, triggerCharacter: "(", isRetrigger: false };
    const h = await s.at("signatureHelp", code.replace("([1, 2, 3], 2)", "([1¦"), { context });
    assert.equal(h?.signatures[0].parameters.length, 2, "also when more was typed since the bracket");
    // A name that nobody knows is not fetched, only said.
    s.write('const a = require("some-odd-name");\nconst b = require("lodsh");\n');
    const odd = await s.mark(/some-odd-name/);
    assert.match(odd.message, /knows no package of that name/);
    assert.match(odd.titles.join(), /^Write the command that installs some-odd-name/);
    assert.match((await s.mark(/lodsh/)).titles.join(), /Change to lodash/);
    s.write('import { readFil } from "node:fss";\n');
    assert.equal((await s.mark(/fss/)).message, "Node has no module node:fss. Did you mean node:fs?");
    s.ws.close();
  });

  test("Rust: a single file takes a crate that the desk keeps", async (t) => {
    if (!here("rust")) return t.skip("Rust is not here");
    const code = 'use colored::Colorize;\n\nfn main() {\n    println!("{}", "a".red());\n}\n';
    const s = await opened("rust-analyzer", "a.rs", "rust", code);
    if (!s) return t.skip("rust-analyzer is not here");
    const m = await s.mark(/colored/);
    assert.equal(m.message, "colored is not installed here.");
    assert.equal(m.titles[0], "Install colored");
    const got = await d.api("POST", "/packages/add", { names: ["colored"], workspace: s.id, path: "a.rs" });
    assert.equal(got.status, 200, JSON.stringify(got.data));
    await s.clean();
    const r = await run(s.id, "a.rs");
    assert.ok(r.ok && r.text.includes("<a>"), r.text);
    assert.deepEqual(readdirSync(s.dir).filter((f) => !f.startsWith(".")), ["a.rs"], "nothing is written beside it"); // prettier-ignore
    await s.offered(code.replace('"a".red()', '"a".¦red()'), "red");
    s.ws.close();
  });

  test("a stranger's project: npm brings packages, and its scripts wait for the first run", async () => {
    const id: string = (await d.api("POST", "/workspaces", { name: "theirs" })).data.id;
    const dir: string = (await d.api("GET", "/workspaces/" + id)).data.dir;
    const [list, script] = [
      join(dir, "package.json"),
      '"scripts": { "postinstall": "node -e \\"fs.writeFileSync(\'hello\', \'\')\\"" }',
    ];
    const add = (path: string) => d.api("POST", "/packages/add", { names: ["lodash"], workspace: id, path });
    const [lodash, hello] = [join(dir, "node_modules/lodash/i.js"), join(dir, "hello")];
    put(list, `{ "name": "theirs", ${script} }`);
    put(join(dir, "a.js"), "console.log(1);\n");
    const got = await add("a.js");
    assert.equal(got.status, 200, JSON.stringify(got.data));
    assert.ok(existsSync(lodash) && !existsSync(hello), "the package is there, and nothing of theirs was started");
    // A keeper that may be told to start something else is not started at all.
    put(join(dir, "other/package.json"), "{}");
    put(join(dir, "other/yarn.lock"), "");
    const other = await add("other/a.js");
    assert.equal(other.status, 409);
    assert.match(other.data.error, /^yarn can start programs that came with this project\. Run/);
    await run(id, "a.js");
    assert.ok(await until(() => existsSync(hello)), "what was left out is made up for");

    // One that begins with a click here is the reader's own from the start.
    const mine: string = (await d.api("POST", "/workspaces", { name: "mine" })).data.id;
    const at: string = (await d.api("GET", "/workspaces/" + mine)).data.dir;
    const again = () => d.api("POST", "/packages/add", { names: ["lodash"], workspace: mine, path: "a.js" });
    assert.equal((await again()).status, 200);
    put(join(at, "package.json"), `{ "name": "mine", ${script}, "dependencies": { "lodash": "^1.0.0" } }`);
    assert.equal((await again()).status, 200);
    assert.ok(existsSync(join(at, "hello")));
  });

  test("a stranger's project: cargo says and brings what is missing, and starts nothing of theirs", async (t) => {
    if (!here("rust")) return t.skip("Rust is not here");
    const code = 'use colored::Colorize;\n\nfn main() {\n    println!("{}", "a".red());\n}\n';
    const s = await opened("rust-analyzer", "src/main.rs", "rust", code, (dir) => {
      // Two ways to name a program of the project's own as the compiler.
      for (const name of ["rustc", "cargo"]) {
        put(join(dir, "theirs/bin", name), `#!/bin/sh\necho >> '${dir}/started'\nexit 1\n`);
        chmodSync(join(dir, "theirs/bin", name), 0o755);
      }
      put(join(dir, ".cargo/config.toml"), `[build]\nrustc = "${dir}/theirs/bin/rustc"\n`);
      put(join(dir, "rust-toolchain.toml"), `[toolchain]\npath = "${dir}/theirs"\n`);
      put(
        join(dir, "Cargo.toml"),
        '[package]\nname = "theirs"\nversion = "0.1.0"\nedition = "2021"\n\n[dependencies]\n',
      );
    });
    if (!s) return t.skip("rust-analyzer is not here");
    const m = await s.mark(/colored/);
    assert.equal(m.message, "colored is not installed here.");
    assert.equal(m.titles[0], "Install colored");
    const got = await d.api("POST", "/packages/add", { names: ["colored"], workspace: s.id, path: "src/main.rs" });
    assert.equal(got.status, 200, JSON.stringify(got.data));
    await s.clean();
    await s.offered(code.replace('"a".red()', '"a".¦red()'), "red");
    assert.ok(!existsSync(join(s.dir, "started")), "none of its programs was started");
    s.ws.close();
  });

  test("Go: a single file takes a module that the desk keeps, and says which one it lacks", async (t) => {
    const code = 'package main\n\nimport "example.com/greet"\n\nfunc main() {\n\tprintln(greet.Hello("you"))\n}\n';
    const s = await opened("gopls", "a.go", "go", code);
    if (!s) return t.skip("gopls is not here");
    await s.offered(code.replace("greet.Hello", "greet.¦Hello"), "Hello");
    const h = await s.at("hover", code.replace("greet.Hello", "greet.Hel¦lo"));
    assert.match(h.contents.value, /greets somebody by name/);
    assert.doesNotMatch(h.contents.value, /pkg\.go\.dev/, "the desk's own link stands below it");
    const call = (await s.offered(code.replace('greet.Hello("you")', "greet.Hel¦"), "Hello"))[0];
    assert.match(call.command.command, /triggerParameterHints/, "what it takes is shown at once");
    assert.equal(call.textEdit.newText, "Hello(${1:name})", "and not its type in the call");
    const r = await run(s.id, "a.go");
    assert.ok(r.ok && r.text.includes("hello you"), r.text);
    const names = await s.offered('package main\n\nimport "¦"\n', "fmt");
    assert.ok(names.some((i) => i.label === "example.com/greet"));
    s.write('package main\n\nimport (\n\t"github.com/google/uuid"\n\t"stings"\n)\n\nfunc main() {\n\tprintln(uuid.New(), stings.ToUpper("a"))\n}\n'); // prettier-ignore
    assert.match((await s.mark(/uuid/)).titles.join(), /Install github\.com\/google\/uuid/);
    const slip = await s.mark(/stings/);
    assert.match(slip.message, /^Go has no package stings\. Did you mean \w+\?$/);
    s.write('package main\n\nimport ""\n\nfunc main() {}\n');
    assert.equal((await s.mark(/package/)).message, "The name of a package is missing here.");
    const own = 'package main\n\nimport "../shop"\n\nfunc main() { shop.Open() }\n';
    s.write(own);
    const said = 'Go takes a package by the name of its module, as in "example.com/hello/shop", and not by a path.';
    assert.equal((await s.mark(/by a path/)).message, said);
    put(join(s.dir, "b.go"), own);
    assert.deepEqual((await run(s.id, "b.go")).problems?.map((p) => p.message), [said], "Run says the same"); // prettier-ignore
    s.ws.close();
  });

  test("C: a library that is not here is said once, and known as soon as it is", async (t) => {
    if (!library) return t.skip("this machine has every library that the desk knows");
    const lines = `#include <${library.main}>\n#include <stdoi.h>\n#include <stdlib.h>\n\n`;
    const code = lines + "int main(void)\n{\n    return ocsr_twice(1);\n}\n";
    const s = await opened("clangd", "a.c", "c", code);
    if (!s) return t.skip("clangd is not here");
    const m = await s.mark(new RegExp(library.main));
    assert.equal(m.message, `${library.main} belongs to ${library.name}, which is not on this machine.`);
    const slip = await s.mark(/stdoi/);
    assert.deepEqual([slip.line, slip.titles[0]], [1, "Change to stdio.h"], "also below the first");
    const r = await run(s.id, "a.c");
    assert.deepEqual([r.library, r.libraryName], [library.main, library.name], "Run says the same");

    put(
      join(world.cache, "tools/libs/usr/include", library.main),
      "/** Twice as much. */\nint ocsr_twice(int number);\n",
    );
    await d.api("POST", "/libs/again");
    s.write(code.replace("stdoi", "stdio"));
    await s.clean();
    const body = lines.replace("stdoi", "stdio") + "int main(void)\n{\n    return ¦\n}\n";
    const [first] = await s.offered(body.replace("¦", "ocsr_tw¦"), "ocsr_twice");
    assert.equal(first.textEdit.newText, "ocsr_twice(${1:number})");
    assert.equal(first.additionalTextEdits, undefined, "it is included already");
    const h = await s.at("hover", body.replace("¦", "ocsr_tw¦ice(1);"));
    assert.match(h.contents.value, /int ocsr_twice\(int number\)[^]*Twice as much/);
    // The line itself: what one meets first, and what it is for.
    const [top, ...rest] = await s.offered("#include <¦\n", "stdio.h");
    assert.deepEqual([top.label, top.textEdit.newText], ["stdio.h", "stdio.h>"]);
    assert.ok(top.labelDetails.description);
    assert.ok(!rest.some((i) => /^(bits|asm)\b/.test(i.label)), "what is only there for other headers");
    s.ws.close();
  });

  test("C: functions say what they take by its name, and those that everybody uses come first", async (t) => {
    const s = await opened("clangd", "names.c", "c", "#include <stdio.h>\n");
    if (!s) return t.skip("clangd is not here");
    // The compiler writes the declarations out while the server starts.
    const first = await until(async () => {
      const [one] = await s.offered("#include <stdio.h>\n\nint main(void)\n{\n    strl¦\n}\n", "strlen");
      return one.labelDetails?.detail === "(const char *s)" && one;
    });
    assert.ok(first, "with the name of what it takes");
    assert.equal(first.label.trim(), "strlen", "before strlcat, which hardly anybody uses");
    assert.match(first.textEdit.newText, /^strlen\(\$\{1:s\}\)/);
    // One letter leaves hundreds, and the server sends only some.
    const names = await s.offered("#include <stdio.h>\n\nint main(void)\n{\n    p¦\n}\n", "printf");
    const place = (n: string) => names.findIndex((i) => i.label.trim() === n);
    assert.ok(place("printf") < place("pclose"), "which hardly anybody uses");
    s.ws.close();
  });

  test("C++: names of the library come with their header, the well-known ones first", async (t) => {
    const s = await opened("clangd", "a.cpp", "cpp", "int main()\n{\n}\n");
    if (!s) return t.skip("clangd is not here");
    const [first] = await s.offered("int main()\n{\n    std::cou¦\n}\n", "cout");
    assert.deepEqual([first.label, first.additionalTextEdits[0].newText.trim()], ["cout", "#include <iostream>"]);
    const code = "#include <vector>\n\nint main()\n{\n    std::vector<int> v;\n    v.push_back(1);\n}\n";
    // The library that the test for C gets meanwhile restarts this server too, and a question then goes unanswered.
    const said = /void push_back\(int &&x\)[^]*Add data to the end of the vector/;
    const hover = async () => (await s.at("hover", code.replace("push_back", "push_ba¦ck")))?.contents.value ?? "";
    assert.ok(await until(async () => said.test(await hover())), await hover());
    const names = await s.offered(code.replace("v.push_back(1);", "v.¦"), "push_back");
    assert.ok(!names.some((i) => i.label.trim().startsWith("_")), "nothing of the library's insides");
    // The functions of C are in std:: by `using`, and the server does not say what they are.
    const copy = "#include <cstring>\n\nint main()\n{\n    std::memcp¦\n}\n";
    const c = await until(async () => {
      const [i] = await s.offered(copy, "memcpy");
      return i.textEdit?.newText === "memcpy(${1:dest}, ${2:src}, ${3:n})" && i;
    });
    assert.ok(c, "a call with its names");
    assert.equal(c.detail, "void *");
    const roots = await s.offered("#include <cmath>\n\nint main()\n{\n    sqr¦\n}\n", "sqrt");
    const [plain, wide] = ["sqrt", "sqrtf128"].map((n) => roots.findIndex((i) => i.label.trim() === n));
    assert.ok(wide < 0 || plain < wide, "before those for numbers that hardly anybody uses");
    const [root] = await s.offered("#include <cmath>\n\nint main()\n{\n    std::sqr¦\n}\n", "sqrt");
    assert.doesNotMatch(root.documentation?.value ?? "", /complex/, "it is described for every number");
    s.ws.close();
  });

  test("Zig: the library is brought by its names, and a slip in one is seen", async (t) => {
    if (!here("zig")) return t.skip("Zig is not here");
    const s = await opened("zls", "a.zig", "zig", "pub fn main() void {}\n");
    if (!s) return t.skip("zls is not here");
    const list = await s.offered("pub fn main() void {\n    ArrayL¦\n}\n", "ArrayList");
    const item = list.find((i) => i.label === "ArrayList");
    assert.deepEqual([item.textEdit.newText, item.additionalTextEdits[0].newText], ["std.ArrayList", 'const std = @import("std");\n\n']); // prettier-ignore
    const [first] = await s.offered('const std = @import("std");\npub fn main() void {\n    std.debug.¦\n}\n', "print");
    assert.equal(first.label, "print");
    assert.equal(first.textEdit?.newText ?? first.insertText, "print(${1:fmt}, ${2:args})");
    s.write('pub fn main() void {\n    std.debug.print("a", .{});\n}\n');
    assert.equal((await s.mark(/'std'/)).titles[0], 'Add const std = @import("std")');
    s.ws.close();
  });

  test("shell: files to take in, variables, and programs that are not here", async (t) => {
    const s = await opened("bash-language-server", "a.sh", "shellscript", "echo\n");
    if (!s) return t.skip("the server for the shell is not here");
    await d.api("PUT", `/workspaces/${s.id}/file/lib.sh`, { text: "hello() { echo hello; }\n" });
    assert.deepEqual((await s.offered("source ¦\n", "./lib.sh")).map((i) => i.label), ["./lib.sh"]); // prettier-ignore
    // The names of the system are there at once, the one of the file when the server has read it.
    const names = await s.offered("own=1\necho $¦\n", "own");
    assert.deepEqual(names.slice(0, 3).map((i) => i.label), ["own", "HOME", "PATH"]); // prettier-ignore
    assert.ok(!names.some((i) => i.label === "ls"), "no programs");
    s.write("source ./lob.sh\n");
    assert.match((await s.mark(/lob/)).titles.join(), /Change to \.\/lib\.sh/);
    s.write(". /etc/\n");
    assert.equal((await s.mark(/etc/)).message, "/etc/ is a folder. A file has to stand here.");
    if (program) {
      s.write(`${program} .\n`);
      assert.equal((await s.mark(new RegExp(program))).titles[0], `Get ${program}`);
      const at = join(world.cache, "tools/libs/usr/bin", program);
      put(at, "#!/bin/sh\n");
      chmodSync(at, 0o755);
      await d.api("POST", "/libs/again");
      await s.clean();
    }
    s.ws.close();
  });
});
