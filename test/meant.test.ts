// What Tab takes while a name is typed: what one has made oneself stands first, and no key brings an import that nobody meant. And what is
// meant still comes with its import. Asked of the real language servers, and put in order by Monaco's own code.
import "./lib/cache.ts";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { CompletionModel, LineContext } from "monaco-editor/editor/contrib/suggest/browser/completionModel.js";
import { chosen, order, strange } from "../client/src/ide/meant.ts";
import { making } from "../server/modules/lsp/python/where.ts";
import { begun, foreign, ordinary } from "../shared/ordinary.ts";
import { startDesk, type Desk } from "./lib/desk.ts";
import { brings, listed } from "./lib/list.ts";
import { put } from "./lib/packages.ts";
import { scratch } from "./lib/scratch.ts";
import { speak } from "./lib/server.ts";

order(CompletionModel);
/** Names of one's own that are also names in some library. */
const words = "convert data count total left node test result solution index".split(" ");

/** The list for letters at ¦ of a text, as the window shows it. */
function shown(answer: any, text: string, typed: string, language = "python") {
  const [before, after] = text.split("¦");
  const { list } = listed(answer, { before, after }, typed, language);
  list.lineContext = new LineContext(before.slice(before.lastIndexOf("\n") + 1) + typed, 0);
  return list.items;
}
/** What Tab takes: a name, with a + when it is not at hand. Nothing when it takes none. */
const tab = ([first]: any[]): string =>
  first && chosen(first) ? first.textLabel.replace("(…)", "") + (strange(first) ? " +" : "") : "";

test("where a name is made that nobody has yet", () => {
  const at = (text: string) => {
    const lines = text.split("\n");
    return making(text, { line: lines.length - 1, character: lines.at(-1)!.length });
  };
  for (const [text, is] of [
    ["def con", "new"],
    ["async def con", "new"],
    ["class Da", "new"],
    ["def f(da", "new"],
    ["def f(a, *, da", "new"],
    ["def f(a=da", undefined],
    ["def f(a: Da", undefined],
    ["for no", "new"],
    ["for a, (b, no", "new"],
    ["for a in no", undefined],
    ["[x for no", "new"],
    ["[x for x in no", undefined],
    ["[a, no", "start"],
    ["with open(p) as da", "new"],
    ["import numpy as n", "new"],
    ["except OSError as er", "new"],
    ["key = lambda no", "new"],
    ["key = lambda node: no", undefined],
    ["global to", "new"],
    ["to", "start"],
    ["    le", "start"],
    ["left, ri", "start"],
    ["if x: to", "start"],
    ["x = to", undefined],
    ["return to", undefined],
    ["f(to", "argument"],
    ["f(a, to", "argument"],
    ["f(a, key=to", undefined],
    ["x = [to", undefined],
    ["x = {to", undefined],
    ['f"{to', undefined],
  ] as const)
    assert.equal(at(text), is, text);
});

test("of a list with imports in it: one's own first, and of the others only what is clearly meant", () => {
  const far = { start: { line: 0, character: 0 }, end: { line: 0, character: 0 } };
  const own = (label: string) => ({ label, kind: 3, whose: "own", sortText: "07" });
  const hand = (label: string) => ({ label, kind: 3, sortText: "09" });
  const lib = (label: string, whose: string) => ({ label, kind: 3, whose, sortText: "50", additionalTextEdits: [{ range: far, newText: `from lib import ${label}\n` }] }); // prettier-ignore
  const list = (typed: string, ...items: any[]) => shown({ items }, "x = ¦\n", typed);
  const names = (typed: string, ...items: any[]) => list(typed, ...items).map((i) => i.textLabel);

  // To Monaco the whole word fits best, whoever has it.
  assert.deepEqual(names("convert", lib("convert", "known"), own("convert_binary")), ["convert_binary", "convert"]);
  assert.equal(names("conv", lib("convert", "known"), own("to_convert"), hand("convolve"))[0], "convolve");
  assert.equal(tab(list("convert", lib("convert", "any"))), "", "it stands there, and no key takes it");
  assert.equal(list("convert", lib("convert", "any")).length, 1);
  // What one's own name has in its middle does not stand before what is typed out.
  assert.equal(tab(list("sqrt", lib("sqrt", "known"), own("square_root"))), "sqrt +");
  assert.equal(tab(list("Counte", lib("Counter", "known"))), "Counter +");
  assert.equal(tab(list("count", lib("counting", "known"))), "", "count is a word by itself");
  assert.equal(tab(list("counting", lib("counting", "known"))), "counting +");
  assert.equal(tab(list("colle", lib("collections", "maybe"))), "collections +");
  assert.equal(tab(list("col", lib("collections", "maybe"))), "", "that may become column");
  assert.equal(tab(list("x", lib("xlabel", "known"))), "", "one letter says nothing");
  assert.equal(tab(list("node", hand("NotADirectoryError"))), "", "nor does a word that only has its letters in it");
  assert.equal(tab(list("nodes", own("nodes_left"))), "nodes_left");

  assert.equal(foreign("count"), "any");
  assert.equal(foreign("count", new Set(["count"])), "known");
  assert.equal(foreign("defaultdict"), "maybe");
  assert.ok(begun("colu") && !begun("colle") && words.every((w) => ordinary.has(w)));
});

let d: Desk | undefined;
let venv = "";
before(async () => {
  const envs = scratch("ocsr-meant");
  let python = "";
  try {
    execFileSync("python3", ["-m", "venv", "--without-pip", join(envs, "mine")]);
    python = join(envs, "mine/bin/python");
    const site = execFileSync(python, ["-c", "import site; print(site.getsitepackages()[0])"], { encoding: "utf8" });
    // A library that has every one of these words.
    put(join(site.trim(), "words/__init__.py"), words.map((w) => `def ${w}(x): ...\n`).join("") + `__all__ = ${JSON.stringify(words)}\n`); // prettier-ignore
  } catch {}
  venv = python;
  d = await startDesk({ env: python ? { OCSR_PYTHONS: envs } : {} });
});
after(() => d?.stop());

type Speaker = NonNullable<Awaited<ReturnType<typeof speak>>>;
async function open(server: string, path: string, language: string, files: Record<string, string> = {}) {
  const { id } = (await d!.api("POST", "/workspaces", { name: path })).data;
  if (language === "python") await d!.api("PATCH", "/workspaces/" + id, { python: venv });
  for (const [f, text] of Object.entries(files)) await d!.api("PUT", `/workspaces/${id}/file/${f}`, { text });
  const { dir } = (await d!.api("GET", "/workspaces/" + id)).data;
  return speak(d!, { id, dir }, server, path, language, "");
}
/** Types a word at ¦, and says after each letter what Tab would take. `from`: the first letter after which it looks. */
async function typed(s: Speaker, language: string, text: string, word: string, from = 1) {
  const [before, after] = text.split("¦");
  const row = before.split("\n").length - 1;
  const out: { now: string; tab: string; first: any }[] = [];
  for (let n = from; n <= word.length; n++) {
    const now = word.slice(0, n);
    s.change(before + now + after);
    const answer = await s.ask("completion", row, before.length - before.lastIndexOf("\n") - 1 + n);
    const items = shown(answer, text, now, language);
    out.push({ now, tab: tab(items), first: items[0] });
  }
  return out;
}
/** Waits until a name can come with its import: the servers read what there is when they start. */
async function ready(s: Speaker, language: string, text: string, word: string) {
  for (let i = 0; i < 80; i++) {
    if ((await typed(s, language, text, word)).at(-1)!.tab.endsWith("+")) return;
    await new Promise((ok) => setTimeout(ok, 250));
  }
  assert.fail(`${word} never came`);
}
/** Where Tab would take something that is not at hand: after any letter of a name that is made, and of one that is used when it is whole.
 *  Where nothing begins with `da`, somebody who presses Tab may well want datetime. */
async function unmeant(s: Speaker, language: string, made: string[], used: string[] = []) {
  const out: string[] = [];
  for (const text of [...made, ...used])
    for (const word of words)
      for (const { now, tab } of await typed(s, language, text, word, used.includes(text) ? word.length : 1))
        if (tab.endsWith("+")) out.push(`${now} → ${tab} in ${text.replace("¦", now).trim()}`);
  return out;
}
/** What comes by itself before a word is typed out. */
async function comes(s: Speaker, language: string, text: string, word: string) {
  const it = (await typed(s, language, text, word)).find((t) => t.tab === word + " +");
  assert.ok(it, `${word} does not come in ${text}`);
  return it;
}

describe("each language", { concurrency: 3 }, () => {
  test("Python: no word of one's own becomes that of a library, and what is meant comes with its import", async (t) => {
    if (!venv) return t.skip("no python3");
    const s = await open("basedpyright", "a.py", "python");
    if (!s) return t.skip("basedpyright is not here yet");
    await ready(s, "python", "x = ¦\n", "defaultd");
    const made = ["¦\n", "def ¦\n", "def f(¦):\n    pass\n", "for ¦ in x:\n    pass\n", "import sys as ¦\n", "f(¦)\n"];
    assert.deepEqual(await unmeant(s, "python", made, ["x = ¦\n", "print(¦)\n"]), []);

    const own = "def convert_binary(number):\n    return number\n\n\nprint(¦)\n";
    const seen = await typed(s, "python", own, "convert");
    assert.deepEqual(seen.slice(2).map((x) => x.tab), Array(5).fill("convert_binary")); // prettier-ignore

    for (const [word, line] of [
      ["defaultdict", "from collections import defaultdict"],
      ["Counter", "from collections import Counter"],
      ["deque", "from collections import deque"],
      ["Path", "from pathlib import Path"],
      ["heapq", "import heapq"],
    ])
      assert.equal(brings((await comes(s, "python", "x = ¦\n", word)).first), line);
    s.close();
  });

  for (const [language, server, path, files, made, used, own, wanted] of [
    [
      ...["c", "clangd", "a.c", {}],
      ["int main(void)\n{\n    int ¦;\n}\n", "int f(int ¦)\n{\n}\n"],
      ["int main(void)\n{\n    int a = ¦;\n}\n"],
      ["static int convert_binary(int n) { return n; }\nint main(void)\n{\n    return ¦;\n}\n", "convert_binary"],
      ["int main(void)\n{\n    int a = ¦;\n}\n", ["printf", "malloc", "strlen"]],
    ],
    [
      ...["cpp", "clangd", "a.cpp", {}],
      ["int main()\n{\n    int ¦;\n}\n", "int f(int ¦)\n{\n}\n"],
      undefined,
      ["static int convert_binary(int n) { return n; }\nint main()\n{\n    return ¦;\n}\n", "convert_binary"],
      undefined,
    ],
    [
      ...["typescript", "typescript", "a.ts", {}],
      ["export {};\nconst ¦ = 1;\n", "export function f(¦) {}\n", "export {};\nconst a = { ¦ };\n"],
      ["export {};\nconst a = ¦;\n"],
      ["export {};\nfunction convertBinary(n: number) { return n; }\nconsole.log(¦);\n", "convertBinary"],
      ["export {};\nconst a = ¦;\n", ["readFileSync", "createHash"]],
    ],
    [
      ...["javascript", "typescript", "b.js", {}],
      ["export {};\nconst ¦ = 1;\n"],
      ["export {};\nconst a = ¦;\n"],
      ["export {};\nfunction convertBinary(n) { return n; }\nconsole.log(¦);\n", "convertBinary"],
      ["export {};\nconst a = ¦;\n", ["readFileSync"]],
    ],
    [
      ...["go", "gopls", "a.go", { "go.mod": "module x\n\ngo 1.22\n" }],
      ["package main\n\nfunc main() {\n\tvar ¦ int\n}\n", "package main\n\nfunc main() {\n\t¦\n}\n"],
      undefined,
      ["package main\n\nfunc convertBinary(n int) int { return n }\n\nfunc main() {\n\ta := ¦\n}\n", "convertBinary"],
      ["package main\n\nfunc main() {\n\ta := ¦\n}\n", ["strconv", "fmt"]],
    ],
    [
      ...["rust", "rust-analyzer", "src/main.rs", { "Cargo.toml": '[package]\nname = "x"\nversion = "0.1.0"\n' }],
      ["fn main() {\n    let ¦ = 1;\n}\n", "fn f(¦: i32) {}\n\nfn main() {}\n"],
      ["fn main() {\n    let a = ¦;\n}\n"],
      ["fn convert_binary(n: i32) -> i32 { n }\n\nfn main() {\n    let a = ¦;\n}\n", "convert_binary"],
      ["fn main() {\n    let a = ¦;\n}\n", ["HashMap", "VecDeque"]],
    ],
    [
      ...["zig", "zls", "a.zig", {}],
      ["pub fn main() void {\n    const ¦ = 1;\n}\n"],
      ["pub fn main() void {\n    const a = ¦;\n}\n"],
      undefined,
      ["pub fn main() void {\n    const a = ¦;\n}\n", ["std"]],
    ],
  ] as [string, string, string, Record<string, string>, string[], string[]?, [string, string]?, [string, string[]]?][])
    test(`${language}: the same`, async (t) => {
      const s = await open(server, path, language, files);
      if (!s) return t.skip(`${server} is not here yet`);
      if (wanted) await ready(s, language, wanted[0], wanted[1][0]);
      assert.deepEqual(await unmeant(s, language, made, used), []);
      if (own) assert.equal((await typed(s, language, own[0], "convert")).at(-1)!.tab, own[1]);
      for (const word of wanted?.[1] ?? []) await comes(s, language, wanted![0], word);
      s.close();
    });

  test("TypeScript: a list asked for before the server has read anything spoils none of the next", async (t) => {
    const s = await open("typescript", "early.ts", "typescript");
    if (!s) return t.skip("typescript is not here yet");
    await ready(s, "typescript", 'import { join } from "node:path";\n\nconst a = ¦;\n', "readFileS");
    s.close();
  });
});
