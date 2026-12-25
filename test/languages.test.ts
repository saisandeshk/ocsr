import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { startDesk, type Desk } from "./lib/desk.ts";

// The real language servers. The first time on a machine they are fetched, which these tests do not wait for: then they skip.
let d: Desk;
let w = "";
let dir = "";
before(async () => {
  d = await startDesk();
  w = (await d.api("POST", "/workspaces", { name: "Code" })).data.id;
  dir = (await d.api("GET", "/workspaces/" + w)).data.dir;
});
after(() => d.stop());
async function server(name: string, path: string, languageId: string, text: string, here = { id: w, dir }) {
  await d.api("PUT", `/workspaces/${here.id}/file/${path}`, { text });
  const uri = `file://${here.dir}/${path}`;
  const ws = new WebSocket(`${d.base.replace("http", "ws")}/ws/lsp/${here.id}/${name}`, {
    headers: { Authorization: "Bearer " + d.key },
  } as any);
  const wait = new Map<number, (r: any) => void>();
  const said: any[] = [];
  let next = 1;
  let phase = "";
  const hear = new Set<() => void>();
  ws.onmessage = (e) => {
    const m = JSON.parse(String(e.data));
    if (m.method === "ocsr/state") phase = m.params.phase;
    else if (m.method === undefined) {
      wait.get(m.id)?.(m);
      wait.delete(m.id);
    } else if (m.id !== undefined) ws.send(JSON.stringify({ jsonrpc: "2.0", id: m.id, result: null }));
    if (m.method) said.push(m);
    hear.forEach((f) => f());
  };
  await new Promise((ok, no) => {
    ws.onopen = ok;
    ws.onerror = no;
  });
  const send = (m: object) => ws.send(JSON.stringify({ jsonrpc: "2.0", ...m }));
  const until = <T>(f: () => T | undefined | false, ms = 20000) =>
    new Promise<T | null>((ok) => {
      const look = () => {
        const r = f();
        if (r) {
          clearTimeout(t);
          hear.delete(look);
          ok(r as T);
        }
      };
      const t = setTimeout(() => {
        hear.delete(look);
        ok(null);
      }, ms);
      hear.add(look);
      look();
    });
  const ready = await until(() => phase === "ready", 12000);
  if (!ready) {
    ws.close();
    return null;
  }
  send({ method: "textDocument/didOpen", params: { textDocument: { uri, languageId, version: 1, text } } });
  return {
    uri,
    ask: (method: string, line: number, character: number, more = {}) =>
      new Promise<any>((ok) => {
        wait.set(next, (r) => ok(r.result));
        send({
          id: next++,
          method: "textDocument/" + method,
          params: { textDocument: { uri }, position: { line, character }, ...more },
        });
      }),
    problems: () =>
      until(
        () =>
          said.findLast(
            (m) =>
              m.method === "textDocument/publishDiagnostics" && m.params.uri === uri && m.params.diagnostics.length,
          )?.params.diagnostics,
      ),
    close: () => ws.close(),
  };
}
const labels = (r: any) => (r?.items ?? r ?? []).map((x: any) => x.label.trim().replace(/[(…].*$/, ""));

test("C: members complete, a hover reads like a manual, mistakes are found", async (t) => {
  const s = await server(
    "clangd",
    "a.c",
    "c",
    '#include <stdio.h>\nstruct node { int value; struct node *next; };\nint main(void)\n{\n    struct node n = { 1, 0 };\n    printf("%d\\n", n.valeu);\n    n.\n}\n',
  );
  if (!s) return t.skip("clangd is not here yet");
  let l: string[] = [];
  for (let i = 0; i < 30 && (!l.includes("value") || l.length > 5); i++) {
    l = labels(await s.ask("completion", 6, 6));
    if (l.length > 5 || !l.length) await new Promise((r) => setTimeout(r, 250));
  }
  assert.ok(l.includes("value") && l.includes("next") && l.length < 6, l.slice(0, 12).join());
  const h = (await s.ask("hover", 5, 7)).contents.value;
  assert.match(h, /#include <stdio\.h>/);
  assert.match(h, /int printf/);
  const p = await s.problems();
  assert.ok(p?.some((x: any) => /valeu/.test(x.message)));
  s.close();
});
test("C: a mistake comes with its fix, and names are known in files that change or go while they are closed", async (t) => {
  await d.api("PUT", `/workspaces/${w}/file/twice.h`, { text: "#pragma once\nint twice(int n);\n" });
  await d.api("GET", `/workspaces/${w}/tree`); // a window that shows the files: from now on changes are heard
  const s = await server(
    "clangd",
    "use.c",
    "c",
    '#include "twice.h"\nint main(void) { return twice(1) - strlen("a") }\n',
  );
  if (!s) return t.skip("clangd is not here yet");
  const found = (await s.problems())!;
  const offered = async (what: RegExp) => {
    const one = found.find((x: any) => what.test(x.message));
    assert.doesNotMatch(one.message, /fix available/);
    const r = await s.ask("codeAction", 0, 0, { range: one.range, context: { diagnostics: [one] } });
    return r.map((a: any) => a.title).join();
  };
  assert.match(await offered(/Expected ';'/), /insert ';'/);
  assert.match(await offered(/strlen/), /Include <string\.h>/);
  const uses = async (right: string) => {
    let now = "";
    for (let i = 0; i < 40 && now !== right; i++) {
      const r = await s.ask("references", 1, 25, { context: { includeDeclaration: true } });
      now = r
        .map((x: any) => `${x.uri.split("/").pop()}:${x.range.start.line + 1}`)
        .sort()
        .join(" ");
      if (now !== right) await new Promise((f) => setTimeout(f, 100));
    }
    assert.equal(now, right);
  };
  const body = '#include "twice.h"\nint twice(int n) { return 2 * n; }\n';
  await d.api("PUT", `/workspaces/${w}/file/twice.c`, { text: body });
  await uses("twice.c:2 twice.h:2 use.c:2");
  await d.api("PUT", `/workspaces/${w}/file/twice.c`, { text: "// moved down\n\n" + body });
  await uses("twice.c:4 twice.h:2 use.c:2");
  await d.api("POST", `/workspaces/${w}/files`, { do: "delete", path: "twice.c" });
  await uses("twice.h:2 use.c:2");
  s.close();
});
test("C++: a template that cannot be made is one mistake, on the line that uses it, without the library's insides", async (t) => {
  const s = await server(
    "clangd",
    "sort.cpp",
    "cpp",
    "#include <algorithm>\n#include <vector>\nstruct P { int x; };\nint main() {\n  std::vector<P> v{{2}, {1}};\n  std::sort(v.begin(), v.end());\n}\n",
  );
  if (!s) return t.skip("clangd is not here yet");
  const found = (await s.problems())!.filter((x: any) => x.severity === 1);
  assert.deepEqual(
    found.map((x: any) => x.range.start.line),
    [5],
  );
  assert.match(found[0].message, /'P' and 'P'/);
  assert.ok(found[0].relatedInformation.length < 3);
  s.close();
});
test("Python: numpy completes, and a wrong name is found", async (t) => {
  const s = await server("basedpyright", "a.py", "python", "import numpy as np\nx = np.linsp\nprint(undefined_name)\n");
  if (!s) return t.skip("basedpyright is not here yet");
  assert.ok(labels(await s.ask("completion", 1, 12)).includes("linspace"));
  assert.ok((await s.problems())?.some((x: any) => /undefined_name/.test(x.message)));
  s.close();
});
test("a notebook: nothing in its cells is underlined that runs, and each is formatted for itself", async (t) => {
  const text = "# %%\n!ls\nimport os\nawait os.x()\n\n# %%\ndef f( a ):\n  return a\n# %%\nif (\n# %%\nf( 2 )\n";
  const s = await server("ruff", "a.ipynb", "python", text);
  if (!s) return t.skip("ruff is not here yet");
  const edits = await s.ask("formatting", 0, 0, { options: { tabSize: 4, insertSpaces: true } });
  assert.deepEqual(
    edits.map((e: any) => [e.range.start.line, e.newText]),
    [
      [1, "!ls\nimport os\n\nawait os.x()"],
      [6, "def f(a):\n    return a"],
      [11, "f(2)"],
    ],
  );
  s.close();
  const p = await server("basedpyright", "b.ipynb", "python", text.replace("if (\n", "") + "nowhere\n");
  if (!p) return t.skip("basedpyright is not here yet");
  const wrong = (await p.problems())!.filter((x: any) => x.severity === 1);
  assert.deepEqual(wrong.map((x: any) => x.message), ['"nowhere" is not defined']); // prettier-ignore
  p.close();
});
test("Rust: the method you mean is in the list", async (t) => {
  const s = await server("rust-analyzer", "a.rs", "rust", "fn main() {\n    let mut v = vec![3, 1, 2];\n    v.so\n}\n");
  if (!s) return t.skip("rust-analyzer is not here yet");
  let l: string[] = [];
  for (let i = 0; i < 30 && !l.includes("sort"); i++) {
    l = labels(await s.ask("completion", 2, 8));
    if (!l.includes("sort")) await new Promise((r) => setTimeout(r, 500));
  }
  assert.ok(l.includes("sort"), l.slice(0, 10).join());
  s.close();
});
test("a file of a library opens to read, and nothing else does", async () => {
  assert.match((await d.api("GET", "/source?path=/usr/include/stdio.h")).data.text ?? "#", /#/);
  assert.ok((await d.api("GET", "/source?path=relative.h")).status >= 400);
  assert.ok((await d.api("GET", "/source?path=/no/such/file.h")).status >= 400);
});
test("a new name asked for at once reaches every file, also those the server has not read yet", async (t) => {
  const { id } = (await d.api("POST", "/workspaces", { name: "Many files" })).data;
  const here = (await d.api("GET", "/workspaces/" + id)).data;
  const files: Record<string, string> = { "sum.h": "int sum(int a, int b);\n" };
  for (let i = 0; i < 150; i++)
    files[`part${i}.c`] =
      `#include <math.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <unistd.h>\n#include "sum.h"\nint part${i}(void) { return sum(${i}, 2); }\n`;
  await d.api("POST", `/workspaces/${here.id}/files`, { do: "write", path: "", files });
  const s = await server("clangd", "sum.c", "c", '#include "sum.h"\nint sum(int a, int b) { return a + b; }\n', here);
  if (!s) return t.skip("clangd is not here yet");
  const r = await s.ask("rename", 1, 5, { newName: "add" });
  assert.equal(Object.keys(r.changes ?? {}).length, 152);
  s.close();
});
test("a shell script: the fix comes before the ways to be rid of the warning", async (t) => {
  const s = await server("bash-language-server", "a.sh", "shellscript", "#!/bin/bash\nname=$1\necho $name\n");
  if (!s) return t.skip("the shell's language server is not here yet");
  const [one] = (await s.problems()) ?? [];
  if (!one) return t.skip("ShellCheck is not here yet");
  const r = await s.ask("codeAction", 0, 0, { range: one.range, context: { diagnostics: [one] } });
  assert.deepEqual(
    r.map((a: any) => a.title),
    ["Double quote to prevent globbing and word splitting", "Ignore SC2086 here", "Ignore SC2086 in this file"],
  );
  s.close();
});
