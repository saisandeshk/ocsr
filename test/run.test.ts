import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { brings } from "../client/src/features/run/brings.ts";
import type { RunState } from "../shared/types.ts";
import { explain } from "../shared/asm.ts";
import { same } from "../shared/compare.ts";
import { sweep } from "../server/modules/run/sweep.ts";
import { startDesk, type Desk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

let d: Desk;
let w = "";
const has = (tool: string) => (process.env.PATH ?? "").split(":").some((p) => existsSync(`${p}/${tool}`));
/** A window on a workspace's runs, or on one terminal. */
async function open(path: string, on: Desk = d) {
  const ws = new WebSocket(`${on.base.replace("http", "ws")}${path}`, {
    headers: { Authorization: "Bearer " + on.key },
  } as any);
  ws.binaryType = "arraybuffer";
  let text = "";
  let states: RunState[] = [];
  const said: any[] = [];
  const listeners = new Set<() => void>();
  ws.onmessage = async (e) => {
    if (typeof e.data === "string") {
      const m = JSON.parse(e.data);
      said.push(m);
      if (m.state) states.push(m.state);
      if (m.replay !== undefined) text = "";
    } else {
      const b = Buffer.from(e.data as ArrayBuffer);
      text += b[0] === 0x1f && b[1] === 0x8b ? (await import("node:zlib")).gunzipSync(b).toString() : b.toString();
      ws.send(JSON.stringify({ drawn: b.length }));
    }
    for (const f of listeners) f();
  };
  await new Promise((ok, no) => {
    ws.onopen = ok;
    ws.onerror = no;
  });
  const until = <T>(f: () => T | undefined | false, ms = 15000) =>
    new Promise<T>((done, fail) => {
      const look = () => {
        const r = f();
        if (r) {
          clearTimeout(late);
          listeners.delete(look);
          done(r as T);
        }
      };
      const late = setTimeout(() => {
        listeners.delete(look);
        fail(new Error("Waited too long. It said:\n" + text.slice(-600)));
      }, ms);
      listeners.add(look);
      look();
    });
  return {
    ws,
    until,
    text: () => text,
    clear: () => {
      text = "";
      states = [];
    },
    states: () => states,
    said,
    send: (m: object) => ws.send(JSON.stringify(m)),
    close: () => ws.close(),
  };
}
const write = (path: string, text: string) => d.api("PUT", `/workspaces/${w}/file/${path}`, { text });
let r: Awaited<ReturnType<typeof open>>;
async function run(path: string, text?: string, o: Record<string, any> = {}, only?: [number, number]) {
  if (text !== undefined) await write(path, text);
  r.clear();
  r.send({ do: "run", request: { path, ...o }, cols: 100, rows: 30, only });
  const s = await r.until(() => r.states().find((s) => s.phase === "done" && s.path === path), 40000);
  await new Promise((f) => setTimeout(f, 30));
  return {
    ...s,
    text: r
      .text()
      .replace(/\x1b\[[\d;?]*[a-zA-Z]/g, "")
      .replace(/\r/g, ""),
  };
}
before(async () => {
  d = await startDesk();
  w = (await d.api("POST", "/workspaces", { name: "Run" })).data.id;
  r = await open("/ws/run/" + w);
});
after(async () => {
  r.close();
  await d.stop();
});

test("Python's threads sleep while they wait for each other, unless somebody wants it otherwise", async () => {
  if (!has("python3")) return;
  writeFileSync(join(d.home, "workspaces", w, "waits.py"), "import os\nprint(os.environ['OMP_WAIT_POLICY'])\n");
  const r = await open(`/ws/run/${w}`);
  r.send({ do: "run", n: 1, request: { path: "waits.py" } });
  await r.until(() => r.states().at(-1)?.phase === "done");
  assert.match(r.text(), new RegExp(process.env.OMP_WAIT_POLICY || "PASSIVE"));
  r.close();
});

test("programs in many languages build, run and say hello", async (t) => {
  const all: [string, string, string][] = [
    ["gcc", "a.c", '#include <stdio.h>\nint main(void) { puts("hello from C"); return 0; }\n'],
    [
      "gcc",
      "posix.c", // what C itself does not have, as in the editor
      '#include <stdio.h>\n#include <string.h>\n#include <netdb.h>\nint main(void) { struct addrinfo h = { 0 }; char *s = strdup("hello from C"); return h.ai_flags + !puts(s); }\n',
    ],
    ["g++", "b.cpp", '#include <iostream>\nint main() { std::cout << "hello from C++\\n"; }\n'],
    ["python3", "c.py", 'print("hello from Python")\n'],
    ["bash", "d.sh", 'echo "hello from Bash"\n'],
    ["node", "e.js", 'console.log("hello from JavaScript");\n'],
    ["node", "f.ts", 'const who: string = "TypeScript"; console.log(`hello from ${who}`);\n'],
    ["rustc", "g.rs", 'fn main() { println!("hello from Rust"); }\n'],
  ];
  for (const [tool, path, text] of all)
    if (has(tool))
      await t.test(path, async () => {
        const s = await run(path, text);
        assert.equal(s.ok, true, s.text);
        assert.match(s.text, /hello from \S+/);
      });
});
test("TypeScript has all of its language: enums, namespaces, parameter properties, and lines that are right", async () => {
  const s = await run(
    "shapes.ts",
    [
      "enum Kind { Dot = 1, Line }",
      "namespace Units { export const each = 10; }",
      "class Shape { constructor(readonly kind: Kind, private size: number) {} get area() { return this.size * Units.each; } }",
      "const s: Shape = new Shape(Kind.Line, 4);",
      "console.log(Kind[s.kind], s.area);",
      "interface Named { name: string }",
      "function whose(n?: Named): string { return n!.name; }",
      "whose();",
    ].join("\n"),
  );
  assert.match(s.text, /^Line 40\n/);
  assert.match(s.text, /shapes\.ts:7:\d+/);
  assert.doesNotMatch(s.text, /Warning/);
});
test("a mistake is found where it is, and a crash says why", async () => {
  const bad = await run(
    "bad.c",
    "struct n { int value; };\nint main(void)\n{\n    struct n a = { 1 };\n    return a.vaule;\n}\n",
  );
  assert.equal(bad.ok, false);
  assert.match(bad.message!, /^Did not build: 1 error/);
  assert.equal(bad.problems![0].line, 5);
  assert.equal(bad.problems![0].path, "bad.c");
  assert.ok(bad.problems![0].fixes?.length, "gcc's own suggestion comes along");
  const deep = await run(
    "sort.cpp",
    "#include <algorithm>\n#include <vector>\nstruct P { int x; };\nint main() {\n  std::vector<P> v{{2}, {1}};\n  std::sort(v.begin(), v.end());\n}\n",
  );
  assert.equal(deep.message, "Did not build: 1 error");
  assert.deepEqual([deep.problems![0].path, deep.problems![0].line], ["sort.cpp", 6], "not in the library's own files");
  assert.match(deep.problems![0].message, /operator<.*‘P’/);
  const s = await run(
    "crash.c",
    '#include <stdio.h>\nstruct n { int v; struct n *next; };\nstatic int second(struct n *a) { return a->next->v; }\nint main(void)\n{\n    struct n one = { 1, 0 };\n    printf("%d\\n", second(&one));\n}\n',
  );
  assert.equal(s.signal, "SIGSEGV");
  if (has("gdb")) {
    assert.match(s.crash!.why!, /a->next.*null/);
    assert.equal(s.crash!.line, 3);
    assert.equal(s.crash!.frames[1].line, 7);
  }
  // The stack is cleared first, so that what lies in the pointer by chance is null every time.
  const unset = await run(
    "unset.c",
    "static void clear(void) { volatile long a[64]; for (int i = 0; i < 64; i++) a[i] = 0; }\nstatic void set(void) { int *p; *p = 1; }\nint main(void) { clear(); set(); }\n",
  );
  assert.match(unset.crash!.why!, /^`p` is used here, but it was never set to anything/, "not that it is null");
  const py = await run("oops.py", 'def f(x):\n    return x["b"]\n\nf({"a": 1})\n');
  assert.match(py.message!, /KeyError/);
  assert.equal(py.crash!.line, 2);
  assert.equal(py.crash!.why, "There is no key 'b'.");
  const asan = await run(
    "over.c",
    "#include <stdlib.h>\nint main(void)\n{\n    int *a = malloc(4 * sizeof *a);\n    a[4] = 1;\n    free(a);\n    return 0;\n}\n",
    { options: { sanitize: "address" } },
  );
  assert.match(asan.crash!.what, /Heap buffer overflow/);
  assert.equal(asan.crash!.line, 5);
});
test("a program of several files uses all of the C library, as with make; the plain standard is there when chosen", async () => {
  await write("shop/lib/item.h", "#pragma once\nchar *twin(const char *name);\n");
  await write(
    "shop/lib/item.c",
    '#include "item.h"\n#include <string.h>\nchar *twin(const char *s) { return strdup(s); }\n',
  );
  const main = '#include <stdio.h>\n#include "lib/item.h"\nint main(void) { puts(twin("pear")); }\n';
  const s = await run("shop/main.c", main);
  assert.equal(s.ok, true, s.text);
  assert.match(s.text, /^pear/);
  assert.deepEqual(s.files, ["shop/main.c", "shop/lib/item.c"]);
  assert.equal((await run("shop/main.c", undefined, { options: { std: "c17" } })).ok, false);
});
test(
  "a large program keeps its parts, so that only what was changed is compiled again",
  { timeout: 90_000 },
  async () => {
    const N = 140;
    const files: Record<string, string> = {
      "big/all.h": Array.from({ length: N }, (_, i) => `int f${i}(void);\n`).join(""),
    };
    for (let i = 0; i < N; i++) files[`big/f${i}.c`] = `#include "all.h"\nint f${i}(void) { return ${i}; }\n`;
    await d.api("POST", `/workspaces/${w}/files`, { do: "write", path: "", files });
    const sum = Array.from({ length: N }, (_, i) => `f${i}()`).join(" + ");
    const s = await run(
      "big/main.c",
      `#include <stdio.h>\n#include "all.h"\nint main(void) { printf("%d\\n", ${sum}); }\n`,
    );
    assert.equal(s.ok, true, s.text.slice(0, 900));
    const all = (N * (N - 1)) / 2;
    assert.match(s.text, new RegExp(`^${all}\\b`));
    assert.equal(s.files!.length, N + 1);
    const cache = process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache");
    const parts = () => readdirSync(join(cache, "build", w)).filter((f) => /^[0-9a-f]+\.o$/.test(f));
    const had = new Set(parts());
    assert.ok(had.size > N, `only ${had.size} are there`);
    await write("big/f7.c", '#include "all.h"\nint f7(void) { return 1007; }\n');
    assert.match((await run("big/main.c")).text, new RegExp(`^${all + 1000}\\b`));
    assert.equal(parts().filter((f) => !had.has(f)).length, 1, "one was compiled");
  },
);
test("a compiler that falls over is started once more; one that falls again is named as the one to blame", async () => {
  const bin = scratch("ocsr-cc");
  const falls = join(bin, "falls");
  writeFileSync(
    join(bin, "gcc"),
    `#!/bin/sh\nfor a; do case "$a" in --version|*guard*) exec /usr/bin/gcc "$@";; esac; done\nn=$(cat ${falls} 2>/dev/null || echo 0)\n[ "$n" = 0 ] && exec /usr/bin/gcc "$@"\necho $((n - 1)) > ${falls}\necho "x.c: internal compiler error: Segmentation fault signal terminated program cc1" >&2\nexit 4\n`,
    { mode: 0o755 },
  );
  const own = await startDesk({ env: { PATH: `${bin}:${process.env.PATH}` } });
  try {
    const { id } = (await own.api("POST", "/workspaces", { name: "Falls" })).data;
    const go = async (n: number, say: string) => {
      writeFileSync(falls, String(n));
      const text = `#include <stdio.h>\nint main(void) { puts("${say} ${Date.now()}"); }\n`;
      await own.api("PUT", `/workspaces/${id}/file/a.c`, { text });
      const s = await open("/ws/run/" + id, own);
      await new Promise((f) => setTimeout(f, 50)); // what the last one said is told first
      s.clear();
      s.send({ do: "run", request: { path: "a.c" }, cols: 100, rows: 30 });
      const end = await s.until(() => s.states().find((x) => x.phase === "done"), 40_000);
      await new Promise((f) => setTimeout(f, 30));
      s.close();
      return { ok: end.ok, text: s.text() };
    };
    const once = await go(1, "still here");
    assert.ok(once.ok, once.text);
    assert.match(once.text, /still here/);
    const twice = await go(9, "never");
    assert.equal(twice.ok, false);
    assert.match(twice.text, /internal compiler error/);
    assert.equal(own.log().match(/gcc crashed and is started once more/g)?.length, 2);
  } finally {
    await own.stop();
  }
});
test("input: typed when asked, or from a box; arguments and exit codes", async () => {
  await write(
    "ask.c",
    '#include <stdio.h>\nint main(int argc, char **argv)\n{\n    int n;\n    printf("a number? ");\n    if (scanf("%d", &n) != 1) return 9;\n    printf("twice is %d, %s\\n", 2 * n, argc > 1 ? argv[1] : "none");\n    return 3;\n}\n',
  );
  r.clear();
  r.send({ do: "run", request: { path: "ask.c", args: '"two words"' }, cols: 80, rows: 24 });
  await r.until(() => r.states().some((s) => s.waiting));
  assert.match(r.text(), /a number\? $/);
  r.send({ in: "21\r" });
  const s = await r.until(() => r.states().find((s) => s.phase === "done"));
  assert.equal(s.code, 3);
  assert.match(r.text(), /twice is 42, two words/);
  const box = await run("ask.c", undefined, { stdin: "4\n" });
  assert.match(box.text, /twice is 8, none/);
});
test("a program that never ends is stopped, and one that never stops talking does no harm", async () => {
  await write("loop.c", "int main(void) { for (volatile int i = 0;; i++) ; }\n");
  r.clear();
  r.send({ do: "run", request: { path: "loop.c" }, cols: 80, rows: 24 });
  await r.until(() => r.states().some((s) => s.phase === "running"));
  r.send({ do: "stop" });
  const s = await r.until(() => r.states().find((s) => s.phase === "done"), 3000);
  assert.match(s.message!, /^Stopped/);
  await write("flood.py", "while True: print('x' * 70)\n");
  r.clear();
  r.send({ do: "run", request: { path: "flood.py" }, cols: 80, rows: 24 });
  await r.until(() => r.states().some((s) => s.flood), 8000);
  assert.ok((await d.api("GET", "/workspaces")).status === 200, "the desk still answers");
  r.send({ do: "stop" });
  await r.until(() => r.states().find((s) => s.phase === "done"), 5000);
});
test("SQL runs in the workspace's own PostgreSQL, and mistakes are marked", async () => {
  const s = await run(
    "t.sql",
    "create table t (a int, b text);\ninsert into t values (1, 'one'), (2, null);\nselect * from t order by a;\nselect nope from t;\n",
  );
  assert.match(s.text, /a \| {1,3}b/);
  assert.match(s.text, /\(2 rows\)/);
  assert.equal(s.problems![0].line, 4);
  const again = await run("u.sql", "select count(*) from t;\n");
  assert.match(again.text, /\b2\b/, "the data is still there");
});
test("the query of a problem runs on the tables of that problem, and a mistake is marked where it is", async (t) => {
  const doc = (await d.api("GET", "/doc/trentorch/db-sql-perf-indexing-basics")).data;
  if (!doc.files) return t.skip("TrenTorch is not on this machine");
  const dir = "practice/db-sql-perf-indexing-basics";
  for (const f of doc.files) await write(`${dir}/${f.path}`, f.text);
  const ask = (text: string, only?: [number, number]) => run(`${dir}/solution.sql`, text, {}, only);
  const query = "select id, author from messages\nwhere room = 'garden'\norder by sent desc limit 2;\n";
  const rows = await ask(query);
  assert.match(rows.text, /\| id \| author \|\n\S+\n\| +\d+ \| Ben    \|\n/);
  assert.match(rows.text, /2 rows/);
  assert.deepEqual([rows.ok, rows.message], [true, "Finished"]);
  assert.match((await ask("explain query plan " + query)).text, /QUERY PLAN\n\|--SCAN messages\n`--USE TEMP B-TREE/);
  const index = "create index by_room on messages (room, sent);\nexplain query plan ";
  assert.match((await ask(index + query)).text, /`--SEARCH messages USING INDEX by_room \(room=\?\)/);
  const typo = await ask("select id\nfrom mesages;\n");
  assert.equal(typo.message, "Finished, with 1 error");
  assert.deepEqual(
    typo.problems!.map((p) => [p.path, p.line, p.column, p.endColumn, p.message]),
    [[`${dir}/solution.sql`, 2, 6, 13, "no such table: mesages"]],
  );
  const part = "select count(*) as n from messages;";
  const two = `delete from messages;\n${part}\n`;
  assert.match((await ask(two)).text, /\| 0 \|/);
  assert.match(
    (await ask(two, [22, 22 + part.length])).text,
    /\| [1-9]\d* \|/,
    "only what is selected, on fresh tables",
  );
});
test("a lesson's program runs as it was recorded: the same output, the same addresses, a fresh database", async (t) => {
  if (!(await d.api("GET", "/content")).data.sources.find((s: any) => s.id === "courses")?.here || !has("gcc"))
    return t.skip("the lessons are not on this machine");
  for (const [ref, id] of [
    ["computer-systems/structures", "c10"],
    ["computer-systems/linked-structures", "c2"],
    ["databases/null-and-three-valued-logic", "c11"],
  ]) {
    const cell = (await d.api("GET", "/doc/" + ref)).data.cells.find((c: any) => c.id === id);
    const f = (await d.api("POST", "/cell/" + ref, { workspace: w, folder: `lessons/${id}`, cell: id })).data;
    const s = await run(`lessons/${id}/${f.main}`, undefined, {
      args: f.run.args,
      stdin: f.run.stdin,
      options: { ...f.run.options, ...(f.setup ? { setup: f.setup } : {}) },
    });
    const { text } = (await d.api("GET", `/run/${w}/output`)).data;
    assert.ok(same(text, cell.output, cell.attrs, s), `${ref}#${id}\n${text}`);
    if (ref.endsWith("structures") && id === "c10")
      assert.match(text, /0x7fffffffe420/, "the stack begins where it did");
  }
});
test("assembly: the lines know where they come from, names are written as in the source, and a mistake is told", async () => {
  const asm = async (path: string, text: string, options: object) => {
    await write(path, text);
    return (await d.api("POST", "/asm/" + w, { path, options })).data;
  };
  const [plus, two, bad] = await Promise.all([
    asm(
      "size.cpp",
      "#include <map>\n#include <string>\nint size(const std::map<std::string, int> &m)\n{\n    return m.size() * 8;\n}\n",
      { opt: "-O2" },
    ),
    asm("max.c", "int max(int a, int b)\n{\n    if (a > b)\n        return a;\n    return b;\n}\n", {
      syntax: "intel",
    }),
    asm("bad.c", "int f(void)\n{\n    return x;\n}\n", {}),
  ]);
  assert.equal(plus.lines[0].text, "size(std::map<std::string, int> const&)");
  assert.ok(plus.lines.every((l: any) => l.t !== "op" || l.src === 5 || l.src === 6));
  const jump = two.lines.findIndex((l: any) => /^j/.test(l.op));
  assert.equal(two.lines[two.lines[jump].to].t, "label");
  if (two.arch === "x86-64") assert.match(explain(two.lines, jump, "intel")!.text, /when edi > esi/);
  assert.deepEqual([bad.ok, bad.error.line, bad.error.column], [false, 3, 12]);
  assert.match(bad.error.message, /undeclared/);
});
test("a terminal outlives the window that opened it", async () => {
  const { id } = (await d.api("POST", "/terminals/" + w, { cols: 90, rows: 20 })).data;
  const a = await open(`/ws/terminal/${w}/${id}`);
  a.send({ in: "export WHERE=desk; echo it-is-$((40 + 2))\r" });
  await a.until(() => a.text().includes("it-is-42"));
  a.close();
  await new Promise((f) => setTimeout(f, 60));
  const b = await open(`/ws/terminal/${w}/${id}`);
  await b.until(() => b.text().includes("it-is-42"));
  b.send({ in: "echo still-$WHERE\r" });
  await b.until(() => b.text().includes("still-desk"));
  // While something runs in it, that is its name.
  const names = async () => (await d.api("GET", `/terminals/${w}`)).data.map((t: any) => t.name);
  const named = async (name: RegExp) => {
    for (let i = 0; i < 60 && !name.test(await names()); i++) await new Promise((f) => setTimeout(f, 50));
    assert.match(String(await names()), name);
  };
  const [name] = await names();
  b.send({ in: "node -e 'setInterval(() => {}, 1000)'\r" });
  await named(/^node$/);
  assert.equal((await d.api("GET", `/terminals/${w}/${id}`)).data.busy, "node");
  b.send({ in: "\x03" });
  await named(new RegExp(`^${name}$`));
  await d.api("DELETE", `/terminals/${w}/${id}`);
  await new Promise((f) => setTimeout(f, 400));
  assert.equal((await d.api("GET", `/terminals/${w}`)).data.length, 0);
  b.close();
});
test("a command typed into a terminal from outside runs there, and the desk's own tools are found", async () => {
  const { id } = (await d.api("POST", "/terminals/" + w, { cols: 90, rows: 20 })).data;
  const a = await open(`/ws/terminal/${w}/${id}`);
  await d.api("PATCH", `/terminals/${w}/${id}`, { type: "echo sum-$((40 + 2)); echo $PATH\r" });
  await a.until(() => a.text().includes("sum-42"));
  if (existsSync(join(homedir(), ".cache/ocsr-work/cache/tools"))) await a.until(() => /cache\/tools/.test(a.text()));
  await d.api("DELETE", `/terminals/${w}/${id}`);
  a.close();
});
test("a project's commands: what a Makefile and a package.json have to call, and no files", () => {
  const lines = (name: string, text: string, beside: string[] = []) =>
    brings[name](text, (n) => beside.includes(n)).map((t) => t.line + (t.about ? "  " + t.about : ""));
  const makefile = `CC := gcc
OBJ = build/a.o \\
  build/b.o
.PHONY: all test clean
all: lisp
# Links it.
lisp: $(OBJ)
\t$(CC) -o $@ $^
build/%.o: src/%.c | build
\t$(CC) -c $< -o $@
build:
\tmkdir -p $@
test: lisp ## Runs every test
\t./run
clean:
\trm -rf build
`;
  assert.deepEqual(lines("Makefile", makefile), [
    "make",
    "make all",
    "make test  Runs every test",
    "make clean",
    "make lisp  Links it.",
  ]);
  const json = '{ "scripts": { "dev": "vite", "build": "vite build" } }';
  assert.deepEqual(lines("package.json", json), ["npm run dev  vite", "npm run build  vite build"]);
  assert.deepEqual(lines("package.json", json, ["yarn.lock"])[0], "yarn run dev  vite");
  assert.deepEqual(lines("package.json", '{ "scri'), []);
  assert.deepEqual([lines("pyproject.toml", ""), lines("pyproject.toml", "", ["tests"])], [[], ["python3 -m pytest"]]);
});
test("what is said again after the line was cut is taken once", async () => {
  await write("cat.py", "for l in iter(input, 'end'):\n    print('got', l, flush=True)\n");
  const one = await open("/ws/run/" + w);
  one.send({ do: "run", request: { path: "cat.py" }, n: 1, by: "me" });
  await one.until(() => one.states().some((s) => s.phase === "running"));
  one.send({ in: "a\n", n: 2, by: "me" });
  await one.until(() => one.text().includes("got a") && one.said.some((m) => m.got === 2));
  one.ws.close();
  const two = await open("/ws/run/" + w);
  for (const [n, t] of [
    [2, "a"],
    [3, "b"],
    [3, "b"],
    [4, "end"],
  ] as const)
    two.send({ in: t + "\n", n, by: "me" });
  await two.until(() => two.states().some((s) => s.phase === "done"));
  assert.equal(
    two
      .text()
      .match(/got \w/g)
      ?.join(),
    "got a,got b",
  );
  two.ws.close();
});

test("Python: an unknown module can be installed by hand, and the environment above a program is its own", async () => {
  const dir = (await d.api("GET", "/workspaces/" + w)).data.dir as string;
  await d.api("GET", `/workspaces/${w}/tree`); // from now on the folder is watched
  const news = await open("/ws/events");
  const s = await run("src/odd.py", "import madeup\nprint(madeup.word)\n");
  assert.equal(s.missing, "madeup");
  assert.match(s.install!, /^python3 -m venv .*\.venv && \.venv\/bin\/pip install madeup$/);
  execFileSync("python3", ["-m", "venv", "--without-pip", ".venv"], { cwd: dir });
  const lib = join(dir, ".venv/lib", readdirSync(join(dir, ".venv/lib"))[0], "site-packages");
  await new Promise((f) => setTimeout(f, 100));
  mkdirSync(join(lib, "madeup"));
  writeFileSync(join(lib, "madeup/__init__.py"), 'word = "found"\n');
  await news.until(() =>
    news.said.some((m) => m.name === "packages" && m.data.paths.some((p: string) => p.includes("madeup"))),
  );
  assert.equal((await run("src/odd.py")).text, "found\n");
  assert.ok(!JSON.stringify((await d.api("GET", `/workspaces/${w}/tree`)).data).includes("venv"));
  assert.ok(!news.said.some((m) => m.name === "files" && JSON.stringify(m.data.paths).includes("venv")));
  // A shell has the same one, first on its path.
  const { id } = (await d.api("POST", "/terminals/" + w, { cols: 90, rows: 20 })).data;
  const shell = await open(`/ws/terminal/${w}/${id}`);
  shell.send({ in: "python3 -c 'import sys; print(sys.prefix[-5:] + \"!\")'\r" });
  await shell.until(() => shell.text().includes(".venv!"));
  await d.api("DELETE", `/terminals/${w}/${id}`);
  shell.close();
  rmSync(join(dir, ".venv"), { recursive: true });
  news.close();
});
test("Python: a part of a project finds the rest of it, run alone, tested, stopped in or recorded", async (t) => {
  const files = {
    "shop/pay/__init__.py": "",
    "shop/pay/money.py": "def add(a, b):\n    return a + b\n\ndef lose():\n    raise ValueError('lost')\n",
    "shop/pay/cart.py":
      "import random\nfrom pay.money import add\nprint('cart', add(1, 2), random.__file__ is not None)\n",
    "shop/pay/till.py": "from . import money\nfrom .money import add\nprint('till', add(2, 2), __name__)\n",
    "shop/conftest.py": "import pytest\n\n@pytest.fixture\ndef three(): return 3\n",
    "shop/tests/helpers.py": "from pay.money import add, lose\n",
    "shop/tests/test_money.py":
      "from helpers import add, lose\n\ndef test_add(three):\n    assert add(1, 2) == three\n\ndef test_lose():\n    lose()\n",
    "shop/tests/test_other.py": "import paye\n\ndef test_it():\n    pass\n",
  };
  await d.api("POST", `/workspaces/${w}/files`, { do: "write", path: "", files });
  const cart = await run("shop/pay/cart.py");
  assert.match(cart.text, /cart 3 True/, cart.text);
  // One that speaks to its package with dots runs as a part of it.
  const till = await run("shop/pay/till.py");
  assert.match(till.text, /till 4 __main__/, till.text);
  const check = async (path: string) => (await d.api("POST", "/check/" + w, { path })).data;
  const c = await check("shop/tests/test_money.py");
  if (c.missing?.includes("pytest")) return t.skip("pytest is not here");
  assert.deepEqual([c.passed, c.total, c.missing, c.broken], [1, 2, undefined, undefined]);
  const lost = c.results.find((x: any) => !x.ok);
  assert.deepEqual([lost.at.line, lost.own], [7, { path: "shop/pay/money.py", line: 5 }]);
  // A name nobody knows is not offered as a package: it may be a slip, or somebody's trap.
  const other = await check("shop/tests/test_other.py");
  assert.deepEqual(other.missing, ["paye"]);
  assert.deepEqual([other.unknown.names, /pip install paye$/.test(other.unknown.command)], [["paye"], true]);
});
test("Python: a test that tells a long story is heard to its end", async (t) => {
  const text =
    "import pytest\n\nSTORY = '\\n'.join(f'{i} a message is lost' for i in range(200)) + '\\nand two of them lead'\n\n" +
    "def test_assert():\n    lead = 2\n    assert lead < 2, STORY\n\ndef test_fail():\n    pytest.fail(STORY, pytrace=False)\n";
  await d.api("POST", `/workspaces/${w}/files`, { do: "write", path: "", files: { "test_story.py": text } });
  const c = (await d.api("POST", "/check/" + w, { path: "test_story.py" })).data;
  if (c.missing?.includes("pytest")) return t.skip("pytest is not here");
  assert.equal(c.total, 2);
  for (const r of c.results) assert.match(r.message, /^0 a message is lost\n[^]*\n *and two of them lead$/, r.name);
});
test("Python: figures are shown, one after the other and drawn again", async (t) => {
  const s = await run(
    "plot.py",
    "import matplotlib.pyplot as plt\nplt.plot([1, 2])\nplt.pause(0.01)\nplt.plot([2, 1])\nplt.figure()\nplt.show()\nplt.plot([3])\nplt.show()\nprint('over')\n",
  );
  if (s.missing) return t.skip("no matplotlib");
  assert.equal(s.text, "over\n");
  assert.deepEqual(
    s.plots!.map((p) => p.name),
    ["1.png", "2.png", "3.png"],
  );
  const get = (name: string) =>
    fetch(`${d.base}/api/run/${w}/plots/${name}`, { headers: { Authorization: "Bearer " + d.key } });
  const png = await get("3.png");
  assert.equal(png.headers.get("content-type"), "image/png");
  assert.equal(Buffer.from(await png.arrayBuffer()).toString("latin1", 1, 4), "PNG");
  assert.equal((await get("9.png")).status, 404);
  assert.equal((await get("..%2f1.png")).status, 404);
  assert.equal((await run("plain.py", "print(1)\n")).plots, undefined);
  const quiet = await run("quiet.py", "import matplotlib.pyplot as plt\nplt.plot([1, 2])\nplt.show()\n");
  assert.deepEqual([quiet.message, quiet.plots?.length], ["Finished", 1], "a figure is something to see");
});

test("what was built goes with its workspace, and when nobody has used it for a month", async () => {
  const dir = scratch("ocsr-built");
  const put = (id: string, ...days: number[]) => {
    const at = join(dir, "build", id);
    mkdirSync(at, { recursive: true });
    for (const [n, d] of days.entries()) writeFileSync(join(at, `p${n}`), "");
    const then = (d: number) => new Date(Date.now() - d * 86_400_000);
    for (const [n, d] of days.entries()) utimesSync(join(at, `p${n}`), then(d), then(d));
    utimesSync(at, then(90), then(90));
  };
  put("used", 80, 2);
  put("idle", 80, 40);
  put("gone", 5);
  put("elsewhere", 1); // of another desk, maybe
  const gone = await sweep([join(dir, "build"), join(dir, "debug")], (id) => /used|idle/.test(id));
  assert.deepEqual([gone.map((f) => f.slice(dir.length)).sort(), readdirSync(join(dir, "build")).sort()], [["/build/gone", "/build/idle"], ["elsewhere", "used"]]); // prettier-ignore
});
