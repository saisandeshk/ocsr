// The editor as someone uses it through a tunnel that is not always there: nothing typed is lost, and everything is a key away.
import assert from "node:assert/strict";
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { after, before, test } from "node:test";
import type { Page } from "playwright-core";
import { blank, guess, starters, templates } from "../client/src/ide/starters.ts";
import { fuzzy, fuzzyPath } from "../shared/fuzzy.ts";
import { type Desk, openApp, patience, startDesk } from "./lib/desk.ts";
import { tunnel } from "./lib/tunnel.ts";

const files: Record<string, string> = {
  "main.c":
    '#include <stdio.h>\n#include "src/list.h"\n\nint main(int argc, char **argv)\n{\n    struct list *l = NULL;\n    for (int i = 0; i < argc; i++)\n        l = push(l, argv[i]);\n    puts(l->text);\n    return 0;\n}\n',
  "src/list.h":
    "struct list { const char *text; struct list *next; };\nstruct list *push(struct list *l, const char *text);\n",
  "src/list.c":
    '#include <stdlib.h>\n#include "list.h"\n\n/* Puts a text in front. */\nstruct list *push(struct list *l, const char *text)\n{\n    struct list *n = malloc(sizeof *n);\n    n->text = text;\n    n->next = l;\n    return n;\n}\n',
  "tools/plot.py": 'class Plot:\n    def draw(self):\n        print("drawing")\n\n\nPlot().draw()\n',
  "long.txt": Array.from({ length: 900 }, (_, i) => `line ${i + 1}`).join("\n") + "\n",
};
let d: Desk;
let app: Awaited<ReturnType<typeof openApp>>;
let page: Page;
let line: Awaited<ReturnType<typeof tunnel>>;
let ws: any;
let dir = "";
const disk = (path: string) => (existsSync(join(dir, path)) ? readFileSync(join(dir, path), "utf8") : null);
const until = async (f: () => unknown, what: string, ms = 8000) => {
  for (const end = Date.now() + ms * patience; Date.now() < end; await new Promise((r) => setTimeout(r, 40)))
    if (await Promise.resolve(f()).catch(() => false)) return;
  assert.fail("Waited in vain: " + what);
};
const panes = (p = page) => p.locator(".ide section.pane");
const text = (n = 0, p = page) =>
  panes(p)
    .nth(n)
    .locator(".view-lines")
    .evaluate((e) => (e as HTMLElement).innerText.replaceAll("\u00a0", " "));
/** The names on a strip of tabs; the one in front ends with a star. */
const tabs = (n = 0) =>
  panes()
    .nth(n)
    .getByRole("tab")
    .evaluateAll((all) =>
      all.map((t) => /[\w-]+\.\w+/.exec((t as HTMLElement).innerText)![0] + (t.ariaSelected === "true" ? "*" : "")),
    );
const front = (name: string) => until(async () => (await tabs()).includes(name + "*"), name + " is in front");
const status = () => page.locator(".ide > :last-child").innerText();
const at = (n: number) =>
  until(
    async () =>
      new RegExp(`\\b${n}:\\d`).test(await status()) &&
      (await page.evaluate(() => !!document.activeElement?.closest(".monaco-editor"))),
    "the cursor on line " + n,
  );
const key = async (...keys: string[]) => {
  for (const k of keys) await page.keyboard.press(k);
};
const type = (t: string, p = page) => p.keyboard.type(t);
/** Clicks into the code that is on the screen. Its first line may be far above. */
const code = async (p = page, n = 0) => {
  await panes(p)
    .nth(n)
    .locator(".monaco-editor .overflow-guard")
    .first()
    .click({ position: { x: 260, y: 12 } });
};
const file = (name: string) => page.getByRole("treeitem", { name });
const go = async (what: string) => {
  await key("Control+p");
  await page.locator('dialog[open] input, [role="dialog"] input').first().waitFor();
  await type(what);
  await page.waitForTimeout(120);
  await key("Enter");
};
const visit = async (p = page) => {
  await p.goto(line.base + "/#/w/" + ws.id);
  await p.locator(".view-line").first().waitFor();
};

before(async () => {
  d = await startDesk();
  ws = (await d.api("POST", "/workspaces", { name: "Lists", lang: "c" })).data;
  dir = join(d.home, "workspaces", ws.id);
  for (const [path, t] of Object.entries(files)) {
    mkdirSync(dirname(join(dir, path)), { recursive: true });
    writeFileSync(join(dir, path), t);
  }
  await d.api("PATCH", "/workspaces/" + ws.id, {
    view: "code",
    ide: { ...ws.ide, files: true, tabs: ["main.c"], active: "main.c" },
  });
  line = await tunnel(d.port);
  app = await openApp({ ...d, base: line.base });
  page = app.page;
  page.setDefaultTimeout(6000 * patience);
  await visit();
});
after(async () => {
  await app?.browser.close();
  line?.close();
  await d?.stop();
  if (d) rmSync(d.home, { recursive: true, force: true });
});

test("in the file of an exercise one writes where it is empty, and not at the top", () => {
  const over = (text: string) => {
    const b = blank(text);
    if (!b) return null;
    const lines = text.split("\n");
    if (!b.endLine) return [b.line, b.column];
    const from = lines.slice(0, b.line - 1).join("\n").length + (b.line > 1 ? 1 : 0) + b.column - 1;
    const to = lines.slice(0, b.endLine - 1).join("\n").length + (b.endLine > 1 ? 1 : 0) + b.endColumn! - 1;
    return text.slice(from, to);
  };
  // What only says "here" goes with it, and what says something stays.
  assert.equal(
    over("def f(x):\n    # TODO: write your solution here\n    pass\n"),
    "# TODO: write your solution here\n    pass",
  );
  assert.equal(over("def f(x):\n    # TODO: sort without a copy.\n    pass\n"), "pass");
  assert.equal(over('def f(x):\n    """Says x."""\n    pass\n\n\ndef g(x):\n    pass\n'), "pass");
  // The body of a class of mistakes is nothing to write.
  assert.deepEqual(over("class Full(Exception):\n    pass\n\n\ndef f():\n    pass  \n"), "pass");
  assert.equal(blank("class Full(Exception):\n    pass\n\n\ndef f():\n    pass\n")!.line, 6);
  assert.deepEqual(blank('def f(x: int) -> int:\n    """Twice x."""\n    ...\n'), {
    line: 3,
    column: 5,
    endLine: 3,
    endColumn: 8,
  });
  assert.equal(blank("def row(n):\n    raise NotImplementedError\n")!.line, 2);
  assert.equal(over("struct bytes {\n    int todo;\n};\n"), "int todo;");
  assert.deepEqual(over("-- TODO: Return every row.\n\n"), [2, 1]);
  assert.deepEqual(over("-- Columns: room, guest\n"), [2, 1], "and not in the remark");
  assert.deepEqual(over("-- Columns: room, guest"), [1, 24]);
  assert.deepEqual(over('def f(x):\n    """Says x."""\n'), [2, 18]);
  // In C the lines that keep the compiler quiet go with it. What the function returns until then stays.
  const c = (body: string) => over(`int *top(int *a, int n)\n{\n${body}    return NULL;\n}\n`);
  assert.equal(c("    /* your code */\n    (void)a;\n    (void)n;\n"), "/* your code */\n    (void)a;\n    (void)n;");
  assert.equal(c("    // Your code here.\n"), "// Your code here.");
  assert.equal(c("    (void)a, (void)n;\n"), "(void)a, (void)n;");
  assert.equal(c("    /* Walk from the end. */\n    (void)a;\n"), "(void)a;");
  assert.equal(c("    (void)printf;\n    int b = 1; /* your code */\n"), "(void)printf;");
  assert.equal(c("    int b = (void)a, 1;\n"), null);
  // A program that runs already is read from its top.
  assert.equal(over("def f(x):\n    # Right, but too slow.\n    return sorted(x)[0]\n"), null);
  assert.equal(over(""), null);
});
test("a pasted program gets the name it should have", () => {
  const kinds: Record<string, string> = {
    py: "def add(a, b):\n    return a + b\n\nprint(add(1, 2))\n",
    c: '#include <stdio.h>\nint main(void) {\n  puts("hi");\n}\n',
    cpp: "#include <iostream>\nint main() {\n  std::cout << 1;\n}\n",
    rs: 'fn main() {\n    println!("{}", 1);\n}\n',
    go: 'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println("hi")\n}\n',
    html: "<!doctype html>\n<html><body>hi</body></html>\n",
    js: "const x = [1, 2].map((n) => n + 1);\nconsole.log(x);\n",
    ts: "interface P { x: number }\nconst p: P = { x: 1 };\nconsole.log(p);\n",
    sh: '#!/bin/bash\necho "$1"\n',
    json: '{ "a": [1, 2, 3] }\n',
    txt: "Dear all,\nthe meeting is at noon. I will bring cake.\n",
  };
  for (const [end, t] of Object.entries(kinds)) assert.equal(guess(t).name.split(".").pop(), end, t);
  assert.deepEqual(guess("```python\nprint(1)\n```"), { name: "main.py", text: "print(1)\n" });
  assert.equal(guess("// src/tree.c\nint x;\n").name, "src/tree.c");
  assert.doesNotMatch(guess("# ../../etc/passwd.sh\necho hi\n").name, /\.\./);
  for (const s of [...Object.values(starters), ...templates])
    if (s.at)
      assert.ok((s.text.split("\n")[s.at[0] - 1]?.length ?? -1) >= s.at[1] - 1, `${s.name}: the cursor's place`);
});
test("a few letters find the name one means", () => {
  const best = (q: string, list: string[]) =>
    list
      .map((p) => ({ p, f: fuzzyPath(q, p) }))
      .filter((x) => x.f)
      .sort((a, b) => b.f!.score - a.f!.score)[0]?.p;
  const list = ["src/list.c", "src/list.h", "docs/lesson/intro.md", "tools/plot.py", "src/hash_table.c", "Makefile"];
  assert.equal(best("list", list), "src/list.c");
  assert.equal(best("ht", list), "src/hash_table.c");
  assert.equal(best("mk", list), "Makefile");
  assert.equal(best("to/pl", list), "tools/plot.py");
  assert.equal(best("zzz", list), undefined);
  assert.deepEqual(fuzzy("st", "a stack")!.marks, [2, 3]);
  assert.ok(fuzzy("table hash", "hash_table.c"), "words in any order");
});
test("snippets are kept as they are typed, and a mistake in them is named by its line", async () => {
  const put = async (t: string) => (await d.api("PUT", "/snippets", { text: t })).data;
  assert.deepEqual((await put("c:\n  sq: |\n    int $1 = 0;\n    $0\n")).list, { c: { sq: "int $1 = 0;\n$0" } });
  const wrong = await put("c:\n  sq: [1\nd: 2\n");
  assert.ok(wrong.problem.line >= 2 && wrong.problem.text);
  assert.equal((await d.api("GET", "/snippets")).data.text, "c:\n  sq: [1\nd: 2\n");
  await put("c:\n  sq: int ${1:x} = ${2:0};$0\n");
});

test("what is typed while the line is cut or silent is saved when it is back", async () => {
  await code();
  await key("Control+End");
  await type("// before\n");
  await until(() => disk("main.c")!.includes("// before"), "saved by itself");
  line.set("cut");
  await type("// while away\n");
  await until(
    async () => /Kept on this laptop/.test(await page.locator("body").innerText()),
    "it says where the text is",
  );
  assert.doesNotMatch(disk("main.c")!, /while away/);
  line.set("up");
  await until(() => disk("main.c")!.includes("// while away"), "saved when the line is back", 15_000);
  line.set("hang");
  await type("// into silence\n");
  await page.waitForTimeout(600);
  line.set("cut");
  line.set("up");
  await until(() => disk("main.c")!.includes("// into silence"), "saved after a silence", 15_000);
});
test("the server dies while someone types: the file is whole, and the rest arrives when it is up again", async () => {
  await code();
  await key("Control+End");
  const words = Array.from({ length: 50 }, (_, i) => `// word ${i}\n`).join("");
  const typing = type(words);
  await page.waitForTimeout(250);
  process.kill(d.pid, "SIGKILL");
  await typing;
  assert.ok(disk("main.c")!.startsWith(files["main.c"]));
  d = await startDesk({ home: d.home });
  line.lead(d.port);
  await until(() => disk("main.c")!.endsWith(words), "every word", 15_000);
});
test("a window closed while the line is cut gives its text back, merged with what changed meanwhile", async () => {
  line.set("cut");
  await type("// the lid is closed\n");
  await page.waitForTimeout(60);
  await page.goto("about:blank");
  writeFileSync(join(dir, "main.c"), "// from outside\n" + disk("main.c"));
  line.set("up");
  await visit();
  await until(
    () => /^\/\/ from outside\n[^]*\/\/ the lid is closed\n$/.test(disk("main.c")!),
    "both changes on the disk",
  );
});
test("a save whose answer was lost is known again, also when the window closes and the file changes meanwhile", async () => {
  await code();
  await key("Control+End");
  line.set("deaf");
  await page.keyboard.insertText("// written, and nobody was told\n"); // in one save: the next would wait for the answer
  await until(() => disk("main.c")!.endsWith("// written, and nobody was told\n"), "written");
  line.set("cut");
  await type("// and more\n");
  await page.waitForTimeout(60);
  await page.goto("about:blank");
  writeFileSync(join(dir, "main.c"), "// from outside again\n" + disk("main.c"));
  line.set("up");
  await visit();
  await until(
    () => /^\/\/ from outside again\n[^]*\/\/ written, and nobody was told\n\/\/ and more\n$/.test(disk("main.c")!),
    "all three changes on the disk",
  );
});
test("letters typed while no answer comes are all there, once, when the line is back", async () => {
  await code();
  await key("Control+End");
  await until(async () => !/Kept on this laptop/.test(await page.locator("body").innerText()), "all is saved");
  const whole = disk("main.c")!;
  for (const [n, words] of ["// one letter after another", "// and the same once more"].entries()) {
    const before = disk("main.c")!;
    line.set("deaf");
    await page.keyboard.type(words, { delay: 15 });
    await until(() => disk("main.c") !== before, "the first of them arrived");
    if (n) line.set("cut");
    await page.keyboard.type(", to the end\n", { delay: 15 });
    line.set("up");
    await until(() => disk("main.c") === before + words + ", to the end\n", "every letter on the disk", 30_000);
  }
  writeFileSync(join(dir, "main.c"), whole);
  await until(async () => !(await text()).includes("to the end"), "the window follows the disk");
});
test("what is taken back while nobody answers is taken back on the disk too", async () => {
  await code();
  await key("Control+End");
  await until(async () => !/Kept on this laptop/.test(await page.locator("body").innerText()), "all is saved");
  const whole = disk("main.c")!;
  line.set("deaf");
  await page.keyboard.insertText("//oops");
  await until(() => disk("main.c") === whole + "//oops", "written, and nobody was told");
  line.set("cut");
  await key("Control+z");
  await until(async () => !(await text()).includes("//oops"), "taken back");
  line.set("up");
  await until(() => disk("main.c") === whole, "the disk has what the window shows", 15_000);
});
test("a window closed beside another one leaves its text to that one, which is typing itself", async () => {
  const other = await app.context.newPage();
  other.setDefaultTimeout(6000 * patience);
  await visit(other);
  await code(other);
  await other.keyboard.press("Control+Home");
  line.set("cut");
  await type("// from the one that closed\n", other);
  await code();
  await key("Control+End");
  await type("// from the one that stays\n");
  await other.goto("about:blank"); // closing it at once would be a crash: the page would not hear of it
  await other.close();
  line.set("up");
  await until(
    () => /^\/\/ from the one that closed\n[^]*\/\/ from the one that stays\n$/.test(disk("main.c")!),
    "both on the disk",
    15_000,
  );
});
test("what another window leaves behind arrives, even when the browser says first that the window is gone", async () => {
  // Two windows that nobody holds a lock for any more, and only then their texts, one while the other is being taken over.
  const ghost = await app.context.newPage();
  await ghost.goto(line.base + "/health");
  const [main, list] = [disk("main.c")!, disk("src/list.h")!];
  await ghost.evaluate(
    ([ws, main, list]) => {
      const leave = (path: string, base: string, owner: string) =>
        localStorage.setItem(
          `ocsr:draft:${ws}\n${path}\n${owner}`,
          JSON.stringify({ ws, path, text: `// left in ${path}\n` + base, base, at: 0, owner }),
        );
      leave("main.c", main, "ghost-1");
      leave("notes/gone.txt", "", "ghost-1");
      setTimeout(() => leave("src/list.h", list, "ghost-2"), 3);
    },
    [ws.id, main, list],
  );
  await until(() => disk("main.c") === "// left in main.c\n" + main, "the first text");
  await until(() => disk("src/list.h") === "// left in src/list.h\n" + list, "the second text");
  await until(() => disk("notes/gone.txt") === "// left in notes/gone.txt\n", "the text of a file that is gone");
  await ghost.close();
  rmSync(join(dir, "notes"), { recursive: true });
  writeFileSync(join(dir, "main.c"), main);
  writeFileSync(join(dir, "src/list.h"), list);
  await until(async () => !(await text()).includes("left in"), "the window follows the disk");
});
test("what is brought back into one workspace is not announced in another", async () => {
  const other = (await d.api("POST", "/workspaces", { name: "Elsewhere" })).data;
  await d.api("PUT", `/workspaces/${other.id}/file/b.txt`, { text: "nothing\n" });
  await visit();
  // Another window left a text for a file of this one, and saving it takes until the reader is somewhere else.
  let held = false;
  let on = () => {};
  const gone = new Promise<void>((done) => (on = done));
  await page.route("**/file/long.txt", async (r) => {
    if (r.request().method() === "PUT") {
      held = true;
      await gone;
    }
    await r.continue();
  });
  const before = disk("long.txt")!;
  const draft = { ws: ws.id, path: "long.txt", text: before + "left behind\n", base: before, at: 0, owner: "gone" };
  const second = await app.context.newPage();
  await second.goto(line.base + "/#/");
  await second.evaluate(
    (x) => localStorage.setItem(`ocsr:draft:${x.ws}\n${x.path}\n${x.owner}`, JSON.stringify(x)),
    draft,
  );
  try {
    await until(() => held, "it is being saved");
    const said = await page.evaluate(() => (window as any).messages.length);
    await page.evaluate((id) => (location.hash = "#/w/" + id), other.id);
    await page.waitForFunction(() => document.title === "Elsewhere");
    on();
    await until(() => disk("long.txt") === draft.text, "it arrives where it belongs");
    await page.locator(".ide").getByText("b.txt").first().waitFor();
    await page.waitForTimeout(300);
    assert.ok(!existsSync(join(d.home, "workspaces", other.id, "long.txt")), "and nowhere else");
    assert.deepEqual(await page.evaluate((n) => (window as any).messages.slice(n), said), []);
  } finally {
    on();
    await page.unroute("**/file/long.txt");
    await second.close();
    writeFileSync(join(dir, "long.txt"), before);
    await visit();
  }
});
test("text that could not be saved is there again when its workspace is opened again", async () => {
  await page.locator(".ide .native-edit-context, .ide textarea.inputarea").first().focus();
  await key("Control+End");
  line.set("cut");
  await type("// left behind\n");
  const go = (hash: string) => page.evaluate((h) => void (location.hash = h), hash);
  await go("/");
  await page.waitForTimeout(600);
  line.set("up");
  const second = (await d.api("POST", "/workspaces", { name: "Elsewhere" })).data.id;
  await go("/w/" + second);
  await page.locator(".blank").waitFor();
  await go("/w/" + ws.id);
  await page.locator(".view-line").first().waitFor();
  await until(() => disk("main.c")!.endsWith("// left behind\n"), "it is saved", 15_000);
});
test("two windows on one file: both texts stay, and where they meet the owner chooses", async () => {
  writeFileSync(join(dir, "main.c"), files["main.c"]);
  await until(async () => (await text()).startsWith("#include <stdio.h>"), "a change on disk is shown");
  const other = await app.context.newPage();
  other.setDefaultTimeout(6000 * patience);
  await visit(other);
  await code(other);
  await other.keyboard.press("Control+Home");
  await code();
  await key("Control+End");
  await Promise.all([
    page.keyboard.type("// the end, slowly\n", { delay: 25 }),
    other.keyboard.type("// the start, slowly\n", { delay: 25 }),
  ]);
  const both = "// the start, slowly\n" + files["main.c"] + "// the end, slowly\n";
  await until(() => disk("main.c") === both, "both on the disk");
  await until(async () => (await text(0, page)).startsWith("// the start, slowly\n"), "and in the first window");
  await other.close();
  // The same line, changed on the disk and here, before either knows of the other.
  line.set("cut");
  await key("Control+Home");
  await type("mine ");
  writeFileSync(join(dir, "main.c"), "theirs " + both);
  line.set("up");
  const note = page.getByRole("alert").filter({ hasText: "main.c" }).or(panes().getByRole("alert")).first();
  await note.waitFor({ timeout: 15_000 * patience });
  assert.match(disk("main.c")!, /^theirs /, "nothing is written over");
  await note.getByRole("button", { name: "Keep mine" }).click();
  await until(() => disk("main.c") === "mine " + both, "the choice is on the disk").catch((e) =>
    assert.equal(disk("main.c"), "mine " + both, e.message),
  );
  const kept = (await d.api("GET", `/history/${ws.id}?path=main.c`)).data.versions;
  const texts = await Promise.all(
    kept.map(async (v: any) => (await d.api("GET", `/history/${ws.id}/version/${v.id}`)).data.text),
  );
  assert.ok(texts.includes("theirs " + both), "and the other one is in the history");
});

test("a few letters open a file, a line, a name in it, and the way back is a key", async () => {
  await go("long:700");
  await front("long.txt");
  await at(700);
  assert.match(await text(), /line 700\n/, "the line is on the screen");
  await go("list.c@push");
  await front("list.c");
  await at(5);
  await key("Alt+ArrowLeft");
  await front("long.txt");
  await at(700);
  await key("Alt+ArrowRight");
  await front("list.c");
  await key("Control+g");
  await type("9");
  await page.waitForTimeout(120);
  await key("Enter");
  await at(9);
});
test("a panel that comes does not lie over the line that is being written", async () => {
  await go("long:300");
  await at(300);
  // Some ten lines above the end of what is to be seen.
  await key("Control+Home");
  const height = (await panes().first().locator(".monaco-editor .overflow-guard").first().boundingBox())!.height;
  const low = Math.floor(height / 21) - 6;
  for (let i = 1; i < low; i++) await key("ArrowDown");
  await at(low);
  const seen = () => page.locator(".monaco-editor .current-line-margin, .monaco-editor .cursor").first().isVisible();
  await until(seen, "the line with the cursor");
  await key("Control+j");
  await page.locator(".ide [role='tab']", { hasText: "Problems" }).waitFor();
  await until(async () => new RegExp(`line ${low}\\n`).test((await text()) + "\n"), "its line is still there");
  const line = page.locator(".monaco-editor .view-line", { hasText: new RegExp(`^line.${low}$`) }).first();
  await until(async () => {
    const [a, b] = [await line.boundingBox(), await panes().first().locator(".monaco-editor").first().boundingBox()];
    return a!.y > b!.y && a!.y + a!.height < b!.y + b!.height;
  }, "and above the panel");
  await key("Control+j");
});
test("tabs: a look is replaced by the next, a pinned one stays, a closed one comes back", async () => {
  await file("list.h").click();
  await front("list.h");
  await file("plot.py").click();
  await front("plot.py");
  assert.ok(!(await tabs()).includes("list.h"), "only looked at");
  await panes().getByRole("tab", { name: "main.c" }).click({ button: "right" });
  await page.getByRole("menuitem", { name: "Pin" }).click();
  await panes().getByRole("tab", { name: "main.c" }).click({ button: "middle" });
  await panes().getByRole("tab", { name: "main.c" }).click({ button: "right" });
  await page.getByRole("menuitem", { name: "Close others" }).click();
  await until(async () => (await tabs()).join() === "main.c*", "the pinned one alone");
  await code();
  await key("Control+Shift+t");
  await until(async () => (await tabs()).length === 2, "the last closed is back");
  await panes().getByRole("tab", { name: "main.c" }).click({ button: "right" });
  await page.getByRole("menuitem", { name: "Unpin" }).click();
});
test("two sides show one text, and are there after a reload", async () => {
  await go("list.c");
  await front("list.c");
  await key("Control+\\");
  await until(async () => (await panes().count()) === 2, "a second side");
  await code(page, 1);
  await key("Control+Home");
  await type("// both\n");
  await until(async () => (await text(0)).startsWith("// both") && (await text(1)).startsWith("// both"), "one text");
  await until(() => disk("src/list.c")!.startsWith("// both"), "saved");
  await page.waitForTimeout(500);
  await page.reload();
  await until(async () => (await panes().count()) === 2, "both sides");
  await until(async () => (await text(1)).startsWith("// both"), "with their text");
  await code(page, 1);
  for (let i = 0; i < 6 && (await panes().count()) > 1; i++) {
    await key("Alt+w");
    await page.waitForTimeout(80);
  }
  assert.equal(await panes().count(), 1);
});
test("a file is dragged to another folder, and the arrows go on from it", async () => {
  await file("long.txt").dragTo(file("tools").first());
  await until(() => disk("tools/long.txt") === files["long.txt"] && disk("long.txt") === null, "moved");
  await file("long.txt").click();
  await key("ArrowDown", "Enter");
  await front("plot.py");
  await file("long.txt").dragTo(file("main.c"));
  await until(() => disk("long.txt") === files["long.txt"], "and back, next to a file of the folder above");
});
test("letters typed while a file gets another name go with it", async () => {
  await file("plot.py").dblclick();
  await front("plot.py");
  await page.evaluate(() => {
    const real = window.fetch;
    window.fetch = async (...a) => {
      if (String(a[0]).endsWith("/files")) await new Promise((r) => setTimeout(r, 500));
      return real(...a);
    };
  });
  await file("plot.py").click();
  await key("F2");
  await key("Control+a");
  await type("draw.py");
  await key("Enter");
  await code();
  await key("Control+End");
  await type("# meanwhile\n");
  await until(() => disk("tools/draw.py")?.endsWith("# meanwhile\n"), "in the new file");
  await front("draw.py");
  await page.waitForTimeout(700);
  assert.equal(disk("tools/plot.py"), null, "the old name does not come back");
  renameSync(join(dir, "tools/draw.py"), join(dir, "tools/plot.py"));
  await until(async () => (await file("plot.py").count()) === 1, "a rename from outside is seen");
});
test("a file that arrives late does not take the letters from the box that opened meanwhile", async () => {
  await page.route("**/file/**", async (r) => {
    await new Promise((done) => setTimeout(done, 400));
    await r.continue();
  });
  // The box had the focus before, too: only the second key says that it is wanted now.
  await key("Control+Shift+f");
  await go("list.h");
  await key("Control+Shift+f");
  await type("size");
  await until(async () => /^struct list \{/.test(await text()), "the file");
  await page.waitForTimeout(100);
  await type("of");
  await page.unrouteAll({ behavior: "wait" });
  assert.equal(await page.getByPlaceholder("Find in all files").inputValue(), "sizeof");
  assert.equal(disk("src/list.h"), files["src/list.h"]);
  await key("Escape");
});
test("search takes the first letters, shows what will change, changes it and takes it back", async () => {
  await go("main.c");
  await front("main.c");
  const was = [disk("main.c"), disk("src/list.c"), disk("src/list.h")];
  await key("Control+Shift+h");
  await type("push");
  const find = page.getByPlaceholder("Find in all files");
  await until(async () => (await find.inputValue()) === "push", "no letter is lost while it opens");
  await page.getByPlaceholder("Replace with").fill("prepend");
  await page.getByRole("button", { name: /Replace all/ }).click();
  await until(() => ["main.c", "src/list.c", "src/list.h"].every((f) => disk(f)!.includes("prepend(")), "changed");
  assert.doesNotMatch(disk("src/list.c")!, /push/);
  await page.getByRole("button", { name: "Undo" }).last().click();
  await until(
    () => disk("src/list.c") === was[1] && disk("src/list.h") === was[2] && disk("main.c") === was[0],
    "back",
  );
  await find.fill("(");
  await page.getByRole("button", { name: "Regular expression" }).click();
  await page.getByText("That pattern is not finished").waitFor();
  assert.equal(
    await page.getByRole("button", { name: /Replace all/ }).count(),
    0,
    "nothing to replace with half a pattern",
  );
  await page.getByRole("button", { name: "Regular expression" }).click();
});
test("a file goes back to an earlier version, and that can be undone", async () => {
  await go("main.c");
  await code();
  await key("Control+Home");
  await type("// newest\n");
  await key("Control+s");
  await until(() => disk("main.c")!.startsWith("// newest"), "saved");
  await key("Alt+Shift+h");
  const back = page.getByRole("button", { name: "Go back to this" });
  await back.click();
  await until(() => !disk("main.c")!.includes("// newest"), "the version before");
  await page.getByRole("button", { name: "Undo" }).last().click();
  await until(() => disk("main.c")!.startsWith("// newest"), "and the newest again");
  await go("main.c");
  await front("main.c");
});
test("several cursors, one's own snippet, and Vim for who wants it", async () => {
  await go("list.h");
  await front("list.h");
  await code();
  await key("Control+Home", "Control+ArrowRight", "Control+d", "Control+d");
  await type("chain");
  await until(() => disk("src/list.h")!.match(/chain/g)?.length, "typed at every cursor");
  await key("Escape", "Control+End");
  await type("sq");
  await page.locator(".suggest-widget.visible").waitFor();
  await key("Tab");
  await type("n");
  await key("Tab");
  await type("7");
  await until(() => disk("src/list.h")!.endsWith("int n = 7;"), "the snippet with its stops");
  // A star replaces what is selected, as any other key does.
  await key("Escape", "Control+End");
  await type("\nold");
  await key("Control+Shift+ArrowLeft");
  await type("*p = 1;");
  await until(() => disk("src/list.h")!.endsWith("int n = 7;\n*p = 1;"), "a star over a word");
  await d.api("PATCH", "/prefs", { vim: true });
  await page.reload();
  await page.locator(".view-line").first().waitFor();
  await until(async () => /normal/i.test(await status()), "Vim's mode in the status bar");
  await code();
  await type("ggOint first;");
  await key("Escape");
  await type("2");
  await until(
    async () => /NORMAL\s*2/.test(await status()),
    "a number that waits for its command, and no Esc before it",
  );
  await key("Escape");
  assert.doesNotMatch(await status(), /Esc/);
  await type(":w");
  await key("Enter");
  await until(() => disk("src/list.h")!.startsWith("int first;\n"), ":w");
});
// The last one is Monaco's own note: letters were typed while the language server was still coloring the text before them.
test("nothing went wrong on the page", () =>
  assert.deepEqual(
    app.errors.filter(
      (e) => !/ERR_|WebSocket|not answering|Failed to fetch|status of 40[049]|Invalid Semantic Tokens Data/.test(e),
    ),
    [],
  ));
