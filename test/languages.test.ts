import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { EventEmitter } from "node:events";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { beside, shape } from "../client/src/features/languages/convert.ts";
import { telling } from "../server/modules/lsp/certain.ts";
import { cHover, complaint } from "../server/modules/lsp/clang.ts";
import { specs } from "../server/modules/lsp/servers.ts";
import { Session } from "../server/modules/lsp/session.ts";
import { shell } from "../server/modules/lsp/slips.ts";
import { python, rust } from "../server/modules/lsp/wording.ts";
import { wheel, Win } from "./lib/cells.ts";
import { patience, startDesk, type Desk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";
import { labels, speak } from "./lib/server.ts";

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
const server = (name: string, path: string, languageId: string, text: string, here = { id: w, dir }) =>
  speak(d, here, name, path, languageId, text);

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
  assert.match(await offered(/Expected ';'/), /Insert ';'/);
  assert.match(await offered(/strlen/), /Add #include <string\.h>/);
  const uses = async (right: string) => {
    let now = "";
    for (let i = 0; i < 40 * patience && now !== right; i++) {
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
test("Python without types: what will go wrong is said, and what is only guessed is not", async (t) => {
  const lines = async (path: string, text: string) => {
    const s = await server("basedpyright", path, "python", text);
    if (!s) return null;
    const all: any[] = (await s.problems())!;
    s.close();
    // What is only drawn paler, as a name nobody uses, is no complaint.
    return [...new Set(all.filter((x) => x.severity < 4).map((x) => x.range.start.line + 1))].sort((a, b) => a - b);
  };
  // Right, every line of it, whatever a checker thinks of `None`.
  const right = `import re


class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next
        self.left = None


head = None
for v in "abc":
    head = Node(v, head)
print(head.value, head.next.value)
head.left = Node(1)
print(re.match("a", "abc").group())
for i in range(3):
    model = i * 2
print(model)


def count(node, unused=0):
    count.calls = 1
    while node.next.next:
        node = node.next
    return node.value + 1


def flat(stack, rows=[]):
    out = []
    for r in rows:
        out.append(r)
    out = stack(out)
    return out.shape, rows.shape
`;
  const said = await lines("right.py", right);
  if (!said) return t.skip("basedpyright is not here yet");
  assert.deepEqual(said, []);
  const wrong = `import math

nums = [3, 1, 2]
nums.add(4)
"abc".push("d")
print("total: " + 5)
print(math.sqr(4), len(5))
for i in len(nums):
    pass


def area(w, h):
    return w * h


area(3)
area(w=3, height=4)
a, b = 1, 2, 3


class Node:
    def __init__(self, value):
        self.value = value

    def show(self):
        return self.valeu


Node(1).vaule


def half(n: int) -> int:
    return "x"


half("3")


def last(xs):
    for x in xs:
        found = x
    return found


import json
from collections import defaultdict

times = defaultdict(int)
with open("a.json") as f:
    times.update(json.loads(f))
print(times.item())
`;
  assert.deepEqual(await lines("wrong.py", wrong), [4, 5, 6, 7, 8, 16, 17, 18, 26, 29, 33, 36, 42, 50, 51]);
});
test("a mistake is said once, where it was made, in types as one writes them, and its fix is still found there", async (t) => {
  const c = '#include <stdio.h>\nint main(void)\n{\n    int n = 2\n\n    printf("%d\\n", n);\n    return 0;\n}\n';
  const s = await server("clangd", "semi.c", "c", c);
  if (!s) return t.skip("clangd is not here yet");
  const [semi] = (await s.problems())!;
  assert.deepEqual([semi.message, semi.at.start], ["Expected ';' at end of declaration", { line: 3, character: 13 }]);
  const fix = await s.ask("codeAction", 0, 0, { range: semi.range, context: { diagnostics: [semi] } });
  assert.ok(
    fix.some((a: any) => /insert ';'/i.test(a.title)),
    JSON.stringify(fix),
  );
  s.close();
  const plus = await server(
    "clangd",
    "out.cpp",
    "cpp",
    "#include <iostream>\n#include <map>\n#include <string>\n#include <vector>\nint main() {\n  std::map<std::string, std::vector<int>> m;\n  for (auto [k, v] : m) std::cout << k << v;\n}\n",
  );
  const [out] = (await plus!.problems())!;
  assert.equal(out.message, "Invalid operands to binary expression ('std::ostream' and 'std::vector<int>')");
  plus!.close();
  const said = (list: any[]) => list.map((d) => [d.message, d.range.start.line + 1]);
  const at = (line: number, message: string, code = "") => ({
    message,
    code,
    range: { start: { line, character: 0 }, end: { line, character: 1 } },
  });
  const both = [
    at(4, "Syntax Error: expected SEMICOLON"),
    at(4, "expected `;`, found `println`"),
    at(9, "Syntax Error: expected R_PAREN"),
  ];
  assert.deepEqual(said(rust(both)), [
    ["expected `;`, found `println`", 5],
    ["expected )", 10],
  ]);
  const quote = [
    at(9, "Couldn't parse this double quoted string. Fix to allow more checks.", "SC1073"),
    at(9, "The mentioned syntax error was in this simple command.", "SC1009"),
  ];
  assert.deepEqual(said(shell(quote, "")), [["Couldn't parse this double quoted string.", 10]]);
});
test("C++: a name says its type where the declaration does not, and a call that fits nothing says why, once", () => {
  const says = (kind: string, fact: string, code = "") => {
    const value = `### variable \`${kind}\`\n\n---\n${fact}\n${code && "\n---\n```cpp\n" + code + "\n```"}`;
    return cHover({ contents: { value } })
      .contents.value.replace(/```(cpp)?\n?/g, "")
      .trim();
  };
  const pair =
    "std::pair<const std::basic_string<char, std::char_traits<char>, std::allocator<char>>, std::vector<int, std::allocator<int>>>";
  assert.equal(
    says(
      "it",
      "Type: `iterator (aka __gnu_cxx::__normal_iterator<int *, vector<int, std::allocator<int>>>)`",
      "auto it = x.begin()",
    ),
    "auto it = x.begin()\n\nType `std::vector<int>::iterator`",
  );
  assert.equal(
    says("found", `Type: \`iterator (aka _Rb_tree_iterator<${pair}>)\``, "auto found = m.find(k)"),
    "auto found = m.find(k)\n\nAn iterator to `std::pair<const std::string, std::vector<int>>`",
  );
  assert.equal(
    says("v", `Type: \`std::tuple_element<1UL, ${pair}>::type (aka std::vector<int>)\``),
    "std::vector<int> v",
  );
  assert.equal(says("add", "→ `int`", "auto add = [](int a, int b) {}").split("\n").at(-1), "Returns `int`");
  const plain = "const std::string s";
  assert.equal(says("s", "Type: `const std::string (aka const basic_string<char>)`", plain), plain);

  const range = { start: { line: 6, character: 4 }, end: { line: 6, character: 9 } };
  const note = (message: string, file = "/usr/include/c++/13/bits/stl_vector.h") => ({
    message,
    location: { uri: "file://" + file, range: { ...range, start: { line: 90, character: 0 } } },
  });
  const why = "Candidate function not viable: no known conversion from 'const char[2]' to";
  const list = (message: string, ...relatedInformation: any[]) =>
    complaint({ message, range, relatedInformation }, [], "").relatedInformation.map((n: any) => n.message);
  assert.deepEqual(
    list(
      "No matching member function for call to 'push_back'",
      note(why + " 'const value_type' (aka 'const int') for 1st argument"),
      note(why + " 'value_type' (aka 'int') for 1st argument"),
      note("Candidate function not viable: requires 2 arguments, but 1 was provided", "/work/a.cpp"),
    ),
    [why + " 'const int' for 1st argument", "Candidate function not viable: requires 2 arguments, but 1 was provided"],
  );
  assert.deepEqual(list("Invalid operands to binary expression", note(why + " 'char' for 2nd argument")), []);
});
test("Python: below a complaint stands what its first line does not say", () => {
  const no = 'Argument of type "str | None" cannot be assigned to parameter "x" of type "str" in function "f"';
  assert.equal(
    python(no + '\n  Type "str | None" is not assignable to type "str"\n    "None" is not assignable to "str"'),
    no + '\n    "None" is not assignable to "str"',
  );
  const item = 'Cannot access attribute "item" for class "int"';
  assert.equal(python(item + '\n  Attribute "item" is unknown'), item);
});
test("a package that a cell installs is there at once, and the checker knows it", async (t) => {
  const here = (await d.api("POST", "/workspaces", { name: "Packages" })).data;
  here.dir = (await d.api("GET", "/workspaces/" + here.id)).data.dir;
  execFileSync("python3", ["-m", "venv", "--without-pip", join(here.dir, ".venv")]);
  wheel(here.dir, "ocsr_tiny", "1.0", { files: { "ocsr_tiny/__init__.py": "def four() -> int:\n    return 4\n" } });

  const s = await server("basedpyright", "uses.py", "python", "import ocsr_tiny\nprint(ocsr_tiny.four())\n", here);
  if (!s) return t.skip("basedpyright is not here yet");
  assert.match((await s.problems())!.map((x: any) => x.message).join(), /ocsr_tiny is not installed here/);
  const w = await new Win(d, here.id, "cells.py").open();
  const [a] = await w.run(
    "!pip install -q ./ocsr_tiny-1.0-py3-none-any.whl && echo done\nimport ocsr_tiny\nocsr_tiny.four()",
  );
  if (/could not be (fetched|downloaded)/.test(a.text)) return t.skip("uv is not here yet");
  assert.match(a.text, /done\n4$/);
  assert.ok(await s.clean(), "the checker has looked again");
  w.close();
  s.close();
});
test("what a cell puts on Python's path, the checker finds as well", async (t) => {
  const here = (await d.api("POST", "/workspaces", { name: "Paths" })).data;
  here.dir = (await d.api("GET", "/workspaces/" + here.id)).data.dir;
  await d.api("PUT", `/workspaces/${here.id}/file/elsewhere/src/helper_of_mine.py`, {
    text: "def six():\n    return 6\n",
  });
  const s = await server(
    "basedpyright",
    "uses.py",
    "python",
    "import helper_of_mine\nprint(helper_of_mine.six())\n",
    here,
  );
  if (!s) return t.skip("basedpyright is not here yet");
  assert.match(
    (await s.problems())!.map((x: any) => x.message).join(),
    /helper_of_mine is in elsewhere\/src, and from this file Python does not look there/,
  );
  const w = await new Win(d, here.id, "cells.py").open();
  const [a] = await w.run("import sys\nsys.path.append('elsewhere/src')\nimport helper_of_mine\nhelper_of_mine.six()");
  assert.equal(a.text, "6");
  assert.ok(await s.clean(), "it has looked there");
  w.close();
  s.close();
});
test("beside a suggestion stands what it is, as its language writes it", () => {
  const is = (lang: string, label: string, detail: string, more = {}) => shape({ label, detail, ...more }, lang);
  assert.equal(is("go", "Split", "func(s string, sep string) []string"), "func Split(s string, sep string) []string");
  assert.equal(
    is("rust", "entry(…)", "fn(&mut self, K) -> Entry<'_, K, V>"),
    "fn entry(&mut self, K) -> Entry<'_, K, V>",
  );
  assert.equal(is("c", " strlen(const char *)", "size_t"), "size_t strlen(const char *)");
  assert.equal(
    is("c", "strdup", "char *", { labelDetails: { detail: "(const char *)" } }),
    "char *strdup(const char *)",
  );
  assert.equal(is("cpp", "push_back(…)", "[2 overloads]"), "push_back(…) // in 2 ways");
  assert.equal(is("c", "stdio.h", "/usr/include", { kind: 17 }), "");
  const value = (i: object, lang: string) => beside({ label: "useState", ...i }, lang)?.value;
  assert.equal(
    value(
      { detail: 'Add import from "react"\nfunction useState(): void', documentation: "Keeps a value." },
      "javascript",
    ),
    'Add import from "react"\n\n---\n```javascript\nfunction useState(): void\n```\n\n---\nKeeps a value.',
  );
  assert.equal(
    value({ documentation: { kind: "markdown", value: "```python\nclass A()\n```" }, detail: "A" }, "python"),
    "```python\nclass A()\n```",
  );
  assert.equal(value({}, "go"), undefined);
});
test("a type behind a name is one that is known and short", () => {
  const kept = [": int", "-> list[str]", ": DataFrame"].map((label) => ({ kind: 1, label }));
  const left = [
    ": Any | ndarray[_AnyShape, _dtype]",
    ": Unknown",
    ": NDArray[Incomplete]",
    ": tuple[Series | DataFrame, dict[str, int]]",
  ];
  assert.deepEqual([...kept, ...left.map((label) => ({ kind: 1, label }))].filter(telling), kept);
  assert.ok(telling({ kind: 2, label: [{ value: "seed=" }] }));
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
test("TypeScript: a word that is spelled wrong comes with the right one", async (t) => {
  const code = 'const word: string = "a";\nconsole.log(word.toUppercase());\n';
  const s = await server("typescript", "spelled.ts", "typescript", code);
  if (!s) return t.skip("TypeScript is not here yet");
  const wrong = await s.problem((x) => x.severity === 1);
  assert.match(wrong?.message, /'toUppercase' does not exist/);
  const [fix] = await s.ask("codeAction", 1, 17, { range: wrong.range, context: { diagnostics: [wrong] } });
  assert.deepEqual([fix.title, fix.edit.changes[s.uri][0].newText], ["Change to toUpperCase", "toUpperCase"]);
  s.close();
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
test("Rust: borrow errors are there without a save, with a way out, and stay when another program is checked", async (t) => {
  const code = (name: string) =>
    `fn main() {\n    let ${name} = String::from("x");\n    let b = ${name};\n    println!("{${name}} {b}");\n}\n`;
  const [one, two] = await Promise.all([
    server("rust-analyzer", "one.rs", "rust", code("one")),
    server("rust-analyzer", "two.rs", "rust", code("two")),
  ]);
  if (!one || !two) return t.skip("rust-analyzer is not here yet");
  const wrong = (s: typeof one) => s!.problem((x) => x.severity === 1);
  const moved = await wrong(one);
  assert.match(moved?.message, /^borrow of moved value: `one`/);
  assert.equal(moved.range.start.line, 3);
  const notes = moved.relatedInformation.map((n: any) => n.location.range.start.line);
  assert.deepEqual(notes, [2, 1, 2], "and none about the insides of println!");
  const fixes = await one.ask("codeAction", 0, 0, { range: moved.range, context: { diagnostics: [moved] } });
  assert.match(fixes[0].title, /^Consider cloning the value/);
  assert.equal(fixes[0].edit.changes[one.uri][0].newText, ".clone()");
  assert.match((await wrong(two))?.message, /`two`/);
  two.save();
  await new Promise((r) => setTimeout(r, 700));
  assert.match((await wrong(one))?.message, /`one`/);
  one.close();
  two.close();
});
test("a file of a library opens to read, and nothing else does", async () => {
  assert.match((await d.api("GET", "/source?path=/usr/include/stdio.h")).data.text ?? "#", /#/);
  assert.ok((await d.api("GET", "/source?path=relative.h")).status >= 400);
  assert.ok((await d.api("GET", "/source?path=/no/such/file.h")).status >= 400);
});
test("who calls a function, and a new name for it, reach every file at once, also those the server has not read yet", async (t) => {
  const { id } = (await d.api("POST", "/workspaces", { name: "Many files" })).data;
  const here = (await d.api("GET", "/workspaces/" + id)).data;
  const files: Record<string, string> = { "sum.h": "int sum(int a, int b);\n" };
  for (let i = 0; i < 150; i++)
    files[`part${i}.c`] =
      `#include <math.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <unistd.h>\n#include "sum.h"\nint part${i}(void) { return sum(${i}, 2); }\n`;
  await d.api("POST", `/workspaces/${here.id}/files`, { do: "write", path: "", files });
  const s = await server("clangd", "sum.c", "c", '#include "sum.h"\nint sum(int a, int b) { return a + b; }\n', here);
  if (!s) return t.skip("clangd is not here yet");
  const [item] = await s.ask("prepareCallHierarchy", 1, 5);
  assert.equal((await s.ask("callHierarchy/incomingCalls", 0, 0, { item })).length, 150);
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
test("what a server needs long for the first time is asked once the first text has been read, by a new server again", async () => {
  const at = scratch("ocsr-first");
  const [script, log] = [join(at, "server.mjs"), join(at, "log")];
  // It writes down what it is asked, and has read every text at once.
  writeFileSync(log, "");
  writeFileSync(
    script,
    `import { appendFileSync } from "node:fs";
let all = "";
const say = (m) => {
  const s = JSON.stringify({ jsonrpc: "2.0", ...m });
  process.stdout.write("Content-Length: " + Buffer.byteLength(s) + "\\r\\n\\r\\n" + s);
};
process.stdin.on("data", (d) => {
  all += d;
  for (let h; (h = /^Content-Length: (\\d+)\\r\\n\\r\\n/.exec(all)); ) {
    const end = h[0].length + Number(h[1]);
    if (all.length < end) return;
    const m = JSON.parse(all.slice(h[0].length, end));
    all = all.slice(end);
    appendFileSync(${JSON.stringify(log)}, m.method + "\\n");
    const uri = m.params?.textDocument?.uri;
    if (m.method === "textDocument/didOpen") say({ method: "textDocument/publishDiagnostics", params: { uri, diagnostics: [] } });
    else if (m.id !== undefined) say({ id: m.id, result: m.method === "initialize" ? { capabilities: {} } : null });
  }
});
`,
  );
  specs.slow = {
    tool: "slow",
    first: "textDocument/completion",
    launch: async () => ({ cmd: process.execPath, args: [script] }),
  };
  const s = new Session({
    name: "slow",
    dir: at,
    tools: { ensure: async () => ({ path: script, version: "1" }) } as any,
    packages: {} as any,
    libs: {} as any,
    python: async () => ({ python: "", n: 0 }) as any,
    offers: () => false,
    byHand: () => "",
    files: () => [],
  });
  const heard = async (n: number, what: string) => {
    const said = () => readFileSync(log, "utf8").split("\n").filter(Boolean);
    for (let i = 0; i < 100 * patience && said().filter((m) => m === what).length < n; i++)
      await new Promise((r) => setTimeout(r, 20));
    return said();
  };
  try {
    const ws = Object.assign(new EventEmitter(), { readyState: 1, send() {}, terminate() {}, ping() {} });
    s.join(ws as any);
    const open = (name: string) =>
      ws.emit(
        "message",
        JSON.stringify({
          method: "textDocument/didOpen",
          params: { textDocument: { uri: `file://${at}/${name}`, languageId: "python", version: 1, text: "x\n" } },
        }),
      );
    open("a.py");
    await heard(1, "textDocument/completion");
    open("b.py");
    const once = await heard(2, "textDocument/didOpen");
    assert.deepEqual(once.slice(once.indexOf("textDocument/didOpen")), [
      "textDocument/didOpen",
      "textDocument/completion",
      "textDocument/didOpen",
    ]);
    await s.restart();
    const again = await heard(2, "textDocument/completion");
    assert.equal(again.filter((m) => m === "initialize").length, 2);
    assert.equal(again.filter((m) => m === "textDocument/completion").length, 2);
  } finally {
    await s.stop();
    delete specs.slow;
  }
});
