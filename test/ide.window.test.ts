import assert from "node:assert/strict";
import { appendFileSync, existsSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { openApp, patience, shown, startDesk, type Desk } from "./lib/desk.ts";
import { tunnel } from "./lib/tunnel.ts";

// The IDE as someone uses it, by keyboard: what only shows when the parts work together.
let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
const slow = 8000 * patience;
before(async () => {
  d = await startDesk();
  a = await openApp(d);
  a.page.setDefaultTimeout(slow);
});
after(async () => {
  await a.browser.close();
  await d.stop();
  rmSync(d.home, { recursive: true, force: true }); // the second desk does not own it
});

async function space(name: string, files: Record<string, string>, tabs: string[] = []) {
  const { id } = (await d.api("POST", "/workspaces", { name })).data;
  await d.api("POST", `/workspaces/${id}/files`, { do: "write", path: "", files });
  await d.api("PATCH", "/workspaces/" + id, { view: "code", ide: { tabs, active: tabs.at(-1) ?? null } });
  await a.go("/w/" + id);
  await a.page.waitForFunction((n) => document.title === n, name);
  await a.page.waitForSelector(tabs.length ? ".view-line" : ".blank");
  return id as string;
}
const text = async (id: string, path: string) => (await d.api("GET", `/workspaces/${id}/file/${path}`)).data.text;
async function until(what: string, f: () => Promise<unknown>) {
  for (const end = Date.now() + slow; ;) {
    if (await f()) return;
    if (Date.now() > end) assert.fail(what);
    await new Promise((r) => setTimeout(r, 40));
  }
}
const focused = () =>
  a.page.evaluate(
    () => (document.activeElement as HTMLInputElement | null)?.placeholder ?? document.activeElement?.tagName,
  );

test("a command chosen in the palette may open it again, and keys pressed at once are not lost", async () => {
  const id = await space("Palette", {});
  const { keyboard } = a.page;
  await keyboard.press("Control+Shift+P");
  await keyboard.type("new file");
  await a.page.locator("#found [aria-selected=true]", { hasText: "New file" }).waitFor();
  await keyboard.press("Enter");
  await until("the box asks for a name", async () => /Name the file/.test(String(await focused())));
  await new Promise((r) => setTimeout(r, 100));
  assert.match(String(await focused()), /Name the file/, "and stays");
  await keyboard.press("Escape");
  await keyboard.press("Control+Alt+N");
  await keyboard.type("quick.txt");
  await keyboard.press("Enter");
  await until("the file is made", async () => (await text(id, "quick.txt")) === "");
});

test("a command is found under the name another editor gives it, and a word nobody uses says so", async () => {
  await space("Words", { "a.c": "int main(void) { return 0; }\n" }, ["a.c"]);
  const { keyboard } = a.page;
  await keyboard.press("Control+Shift+P");
  await keyboard.type("breakpoint");
  await a.page.locator("#found [aria-selected=true]", { hasText: "Stop at this line" }).waitFor();
  await keyboard.press("Control+A");
  await keyboard.type("problems");
  await a.page.locator("#found [aria-selected=true]", { hasText: "Problems" }).waitFor();
  await keyboard.press("Control+A");
  await keyboard.type("qqq");
  await a.page.locator("#found", { hasText: /^\s*Nothing matches that\.\s*$/ }).waitFor();
  await keyboard.press("Escape");
});

test("after a box was open, cut, copy and paste still work in the code", async () => {
  const lines = ["one", "two", "three", "four", ""].join("\n");
  const id = await space("Clipboard", { "a.txt": lines, "b.txt": "" }, ["b.txt", "a.txt"]);
  const { keyboard } = a.page;
  await a.page.locator(".view-line", { hasText: "four" }).click();
  // It failed in one of three: often enough to show in eight.
  for (let i = 0; i < 8; i++) {
    await keyboard.press("Control+G");
    await a.page.locator("dialog[open] input").waitFor();
    await keyboard.type("2");
    await keyboard.press("Enter");
    await a.page.locator("dialog[open]").waitFor({ state: "detached" });
    await keyboard.press("Shift+ArrowDown");
    await keyboard.press("Control+X");
    await a.page.locator(".view-line", { hasText: "two" }).waitFor({ state: "detached" });
    await keyboard.press("Control+V");
    await a.page.locator(".view-line", { hasText: "two" }).waitFor();
  }
  await until("the text is as it was", async () => (await text(id, "a.txt")) === lines);
});

test("a click on a tab leads into the code, and the cross of another tab leaves the keyboard there", async () => {
  const id = await space("Tabs", { "a.txt": "one\n", "b.txt": "two\n", "c.txt": "three\n" }, [
    "a.txt",
    "b.txt",
    "c.txt",
  ]);
  const { page } = a;
  const { keyboard } = page;
  const tab = (name: string) => page.getByRole("tab", { name });
  const inCode = () => page.waitForFunction(() => document.activeElement?.closest(".monaco-editor"));
  await tab("a.txt").click();
  await page.locator(".view-line", { hasText: "one" }).waitFor();
  await inCode();
  await tab("b.txt").hover();
  await tab("b.txt").locator(".x").click();
  await tab("b.txt").waitFor({ state: "detached" });
  await keyboard.press("Control+Home");
  await keyboard.type("so ");
  await until("it is written", async () => (await text(id, "a.txt")) === "so one\n");
  // The arrow keys go along the tabs, and Enter goes in.
  await tab("a.txt").focus();
  await keyboard.press("ArrowRight");
  await page.locator(".view-line", { hasText: "three" }).waitFor();
  await until("the next tab", async () =>
    /c\.txt/.test(await page.evaluate(() => document.activeElement!.textContent!)),
  );
  await keyboard.press("Enter");
  await inCode();
});

test("a new name reaches files whose tabs were not looked at yet, letters typed at once included; one Undo takes it back", async (t) => {
  const files = {
    "sum.h": "int sum(int a, int b);\n",
    "sum.c": '#include "sum.h"\nint sum(int a, int b) { return a + b; }\n',
    "main.c": '#include "sum.h"\nint main(void) { return sum(1, 2); }\n',
  };
  const id = await space("Rename", files, ["sum.h", "sum.c", "main.c"]);
  const { keyboard } = a.page;
  // It stands alone in the status bar when it is neither starting nor being fetched.
  const ready = a.page.locator("button", { hasText: /^\s*clangd\s*$/ });
  const here = await ready.waitFor().then(
    () => true,
    () => false,
  );
  if (!here) return t.skip("clangd is not here yet");
  await a.page.locator(".view-line", { hasText: "return" }).locator("span", { hasText: /^sum$/ }).last().click();
  await keyboard.press("F2");
  await a.page.locator(".monaco-editor.rename-box").waitFor();
  await keyboard.type("add");
  await keyboard.press("Enter");
  await shown(a.page, a.page.locator(".toast", { hasText: "Changed 3 files" }));
  for (const [path, was] of Object.entries(files))
    await until(path, async () => (await text(id, path)) === was.replace(/\bsum\(/, "add("));
  await a.page.locator(".toast button", { hasText: "Undo" }).click();
  const inCode = () => a.page.evaluate(() => !!document.activeElement?.closest(".monaco-editor"));
  assert.ok(await inCode(), "the code keeps the keyboard");
  for (const [path, was] of Object.entries(files)) await until(path, async () => (await text(id, path)) === was);
  assert.deepEqual(a.errors, []);
});

test("a name in any file, the header beside a source, who calls it, and the project's own commands: all by keyboard", async (t) => {
  const files = {
    "shape.h": "double area(double r);\n",
    "shape.c": '#include "shape.h"\n\ndouble area(double r) { return 3 * r * r; }\n',
    "main.c":
      '#include "shape.h"\nstatic double twice(double r) { return 2 * area(r); }\nint main(void) { return (int)twice(1); }\n',
    Makefile: ".PHONY: hello\nhello: # says so\n\t@echo hello > said.txt\n",
  };
  const id = await space("Around", files, ["main.c"]);
  const { page } = a;
  const { keyboard } = page;
  const ready = page.locator("button", { hasText: /^\s*clangd\s*$/ });
  if (!(await ready.waitFor().then(() => true, () => false))) return t.skip("clangd is not here yet"); // prettier-ignore
  // The tab turns before its text is there, and a test is quicker than that.
  const at = async (name: string, line: string) => {
    await shown(page, page.locator('.pane [role="tab"][aria-selected="true"]', { hasText: name }));
    await shown(page, page.locator(".view-line", { hasText: line }));
    await page.waitForFunction(() => document.activeElement?.closest(".monaco-editor"));
  };
  await page.locator(".view-line").first().click();
  // The server reads the files that are not open in its own time.
  await until("the name in a closed file", async () => {
    await keyboard.press("Control+T");
    await page.locator("dialog[open] input").waitFor();
    await keyboard.type("area");
    const there = page.locator("dialog[open] [role=option]", { hasText: "shape.c" });
    if (await there.waitFor({ timeout: 1000 }).then(() => true, () => false)) return true; // prettier-ignore
    await keyboard.press("Escape");
  });
  await keyboard.press("Enter");
  await at("shape.c", "return 3");
  await page.locator("dialog[open]").waitFor({ state: "detached" });
  await keyboard.press("Alt+O");
  await at("shape.h", "double area(double r);");
  await keyboard.press("Alt+O");
  await at("shape.c", "return 3");
  await keyboard.press("Control+Alt+H");
  await shown(page, page.locator("[role=treeitem]", { hasText: "static double twice" }));
  await keyboard.press("ArrowRight"); // to the caller
  await keyboard.press("ArrowRight"); // and to who calls that one
  await shown(page, page.locator("[role=treeitem]", { hasText: "int main" }));
  await keyboard.press("Control+Shift+B");
  await page.locator("dialog[open] input").waitFor();
  await keyboard.type("hello");
  await shown(page, page.locator("dialog[open] [role=option]", { hasText: "make hello" }));
  await keyboard.press("Enter");
  await until("make hello", async () => (await text(id, "said.txt")) === "hello\n");
  assert.deepEqual(
    a.errors.filter((e) => !e.includes("said.txt")),
    [],
  );
});

test("two files are compared, each under its own name; what is typed on the right is in the file", async () => {
  const files = { "a/sum.py": "one = 1\ntwo = 2\n", "a/other.py": "x = 1\n", "b/sum.py": "one = 1\ntwo = 3\n" };
  const id = await space("Compare", files, ["a/sum.py"]);
  const { page } = a;
  const { keyboard } = page;
  await keyboard.press("F1");
  await page.locator("dialog[open] input").waitFor();
  await keyboard.type("compare with another");
  await shown(page, page.locator("dialog[open] [role=option]", { hasText: "Compare with another file" }));
  await keyboard.press("Enter");
  // The one of the same name stands first.
  await shown(page, page.locator("dialog[open] [role=option]", { hasText: "sum.py" }));
  await keyboard.press("Enter");
  await shown(page, page.getByText("1 change", { exact: true }));
  await shown(page, page.locator("b", { hasText: "b/sum.py" }));
  await page.locator(".modified-in-monaco-diff-editor .view-line", { hasText: "two" }).click();
  await keyboard.press("Control+Home");
  await keyboard.type("zero = 0\n");
  await until("the file", async () => (await text(id, "a/sum.py")) === "zero = 0\none = 1\ntwo = 2\n");
  // Beside a page there is too little room for two halves, unless one wants them.
  const halves = page.locator(".monaco-diff-editor.side-by-side");
  await shown(page, halves);
  await keyboard.press("Alt+2");
  await halves.waitFor({ state: "detached" });
  await page.getByRole("button", { name: "Side by side" }).click();
  await shown(page, halves);
  await page.getByRole("button", { name: "One column" }).click();
  await halves.waitFor({ state: "detached" });
});

test("a long line goes on below itself, until one does not want that", async () => {
  const { page } = a;
  await space("Wrapped", { "long.py": `# ${"a remark that goes on and on ".repeat(20)}\nlast = 1\n` }, ["long.py"]);
  const rows = page.locator(".monaco-editor .view-line");
  await until("several rows", async () => (await rows.count()) > 4);
  await page.getByRole("button", { name: "Wrap on" }).click();
  await until("one row", async () => (await rows.count()) === 3);
  await page.keyboard.press("Alt+Z");
  await until("several rows again", async () => (await rows.count()) > 4);
});

test("Check is pressed before the desk knows what there is to check with, and is not lost", async () => {
  const { page } = a;
  // The answer to that takes its time, as over a slow line: here until the key was pressed.
  const asked = /\/api\/check\/[^/]+\?path=/;
  let answer = () => {};
  const pressed = new Promise<void>((r) => (answer = r));
  await page.route(asked, (r) => pressed.then(() => r.continue()));
  const files = {
    "half.py": "def half(x):\n    return x // 2\n",
    "test_half.py": "from half import half\n\ndef test_half_of_four_is_two():\n    assert half(4) == 2\n",
  };
  await space("Early", files);
  await page.keyboard.press("Control+P");
  await shown(page, page.locator("dialog[open] [role=option]", { hasText: "half.py" }).first());
  await page.keyboard.type("half.py");
  await page.keyboard.press("Enter");
  await page.locator(".monaco-editor .view-line", { hasText: "def half" }).click();
  await page.keyboard.press("Alt+T");
  await shown(page, page.locator(".tests [role=status]", { hasText: "Checking" }));
  answer();
  await shown(page, page.locator(".tests .test", { hasText: "Half of four is two" }));
  await page.unroute(asked);
});

test("in C a loop is suggested once, and names of C++ from the file beside it are not", async (t) => {
  const files = {
    "a.c": "#include <stdio.h>\nint main(void)\n{\n    \n}\n",
    "b.cpp": "#include <vector>\nint size(std::vector<int> &v) { return v.size(); }\n",
  };
  await space("Suggestions", files, ["b.cpp", "a.c"]);
  const { keyboard } = a.page;
  const ready = a.page.locator("button", { hasText: /^\s*clangd\s*$/ });
  if (!(await ready.waitFor().then(() => true, () => false))) return t.skip("clangd is not here yet"); // prettier-ignore
  const suggested = async (word: string) => {
    await keyboard.press("Control+G");
    await a.page.locator("dialog[open] input").waitFor();
    await keyboard.type("4");
    await keyboard.press("Enter");
    await a.page.locator("dialog[open]").waitFor({ state: "detached" });
    await keyboard.press("End");
    await keyboard.type(word, { delay: 30 });
    const row = a.page.locator(".suggest-widget.visible .monaco-list-row");
    await row.first().waitFor();
    await a.page.waitForTimeout(700);
    const list = (await row.allInnerTexts()).map((x) => x.replace(/\s+/g, " ").trim());
    await keyboard.press("Escape");
    for (const _ of word) await keyboard.press("Backspace");
    return list;
  };
  const loop = await suggested("whi");
  assert.equal(loop.filter((x) => /^while\b/.test(x)).length, 1, loop.join(" | "));
  const names = await suggested("for");
  assert.ok(!names.some((x) => x.includes("::")), names.join(" | "));
  assert.ok((await suggested("prin")).some((x) => x.startsWith("printf")));
});

test("a header beside C++ is in C++, with its colors, and beside C it is in C", async () => {
  const files = { "ring.h": "#pragma once\ntemplate <typename T>\nclass Ring\n{\n};\n" };
  const language = a.page.locator(".ide footer button", { hasText: /^\s*C(\+\+)?\s*$/ });
  await space("Rings in C++", { ...files, "main.cpp": '#include "ring.h"\n' }, ["ring.h"]);
  await language.filter({ hasText: "C++" }).waitFor();
  const color = (word: string) =>
    a.page
      .locator(".view-line span span", { hasText: new RegExp(`^${word}$`) })
      .first()
      .evaluate((s) => getComputedStyle(s).color);
  await until(
    "a word of the language is not colored as a name is",
    async () => (await color("class")) !== (await color("Ring")),
  );
  await space("Rings in C", { ...files, "main.c": '#include "ring.h"\n' }, ["ring.h"]);
  await language.filter({ hasNotText: "+" }).waitFor();
});

test("a shell: its last row is whole, it copies for a program, is called after what runs, and leaves the keyboard to its neighbour", async () => {
  const id = await space("Shells", { "a.txt": "" }, ["a.txt"]);
  const { page } = a;
  const { keyboard } = page;
  await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
  await until("the code has the keyboard", () =>
    page.evaluate(() => !!document.activeElement?.closest(".monaco-editor")),
  );
  const front = page.locator(".shell:not([hidden]) .xterm-screen");
  const inShell = () => page.evaluate(() => !!document.activeElement?.closest(".shell:not([hidden]) .xterm"));
  const names = async () => (await page.locator(".names .name").allInnerTexts()).map((s) => s.trim()).join();
  await keyboard.press("Control+Backquote");
  await until("the shell has the keyboard", inShell);
  const [rows, room] = await Promise.all([front.boundingBox(), page.locator(".shell:not([hidden])").boundingBox()]);
  assert.ok(rows!.y + rows!.height <= room!.y + room!.height, "no row is cut");
  // Asked by a program, the way tmux and vim do it.
  await keyboard.type("printf '\\e]52;c;%s\\a' $(printf copied | base64); sleep 60\n");
  await until(
    "the clipboard has it",
    async () => (await page.evaluate(() => navigator.clipboard.readText())) === "copied",
  );
  assert.equal(await names(), "", "a single one needs no name");
  await keyboard.press("Control+Shift+Backquote");
  const front2 = page.locator(".names [role=tab][aria-selected=true]");
  // It is in the list before it is in front.
  await until(
    "a second one, and the first is called sleep",
    async () => (await names()).startsWith("sleep,") && (await front2.innerText()).trim() !== "sleep",
  );
  await until("with the keyboard", inShell);
  await keyboard.press("Control+Shift+F");
  await until("the box to search in it", async () => (await focused()) === "Find");
  await keyboard.press("Escape");
  await until("the shell again", inShell);
  await keyboard.type("exit\n");
  await until("the first is in front with the keyboard", async () => (await names()) === "" && (await inShell()));
  await keyboard.press("Control+C");
  await keyboard.type("echo here > a.txt\n");
  await until("typed into the first", async () => (await text(id, "a.txt")) === "here\n");
});

test("a clipboard that somebody else has filled is pasted into a shell, and runs nothing", async () => {
  const id = await space("Poison", { "a.txt": "" }, ["a.txt"]);
  const { page } = a;
  await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.keyboard.press("Control+Backquote");
  await until("the shell has the keyboard", () =>
    page.evaluate(() => !!document.activeElement?.closest(".shell:not([hidden]) .xterm")),
  );
  await page.keyboard.type("echo ready > a.txt\n");
  await until("it listens", async () => (await text(id, "a.txt")) === "ready\n");
  // It ends the paste itself, and has a line break behind a command of its own.
  await page.evaluate(() => navigator.clipboard.writeText("echo harmless\x1b[201~; echo stolen > a.txt\n"));
  await page.keyboard.press("Control+Shift+V");
  await page.waitForTimeout(1200);
  assert.equal(await text(id, "a.txt"), "ready\n");
  await page.keyboard.press("Control+C");
  assert.deepEqual(a.errors, []);
});

test("a version is named where it stands in the list", async () => {
  const id = await space("Versions", { "a.txt": "one\n" }, ["a.txt"]);
  await d.api("PUT", `/workspaces/${id}/file/a.txt`, { text: "two\n" });
  const { keyboard } = a.page;
  await keyboard.press("Control+Shift+P");
  await keyboard.type("history of this");
  await a.page.locator("#found [aria-selected=true]", { hasText: /history/i }).waitFor();
  await keyboard.press("Enter");
  await a.page.locator(".stop").first().dblclick();
  await until("the box has the keyboard", async () => (await focused()) === "Name this version");
  await keyboard.type("before the change\n");
  await a.page.locator(".stop", { hasText: "before the change" }).waitFor();
});

test("a text too long to be loaded shows its lines and stays at its end; what a program writes is followed", async () => {
  const some = (from: number, n: number) =>
    Array.from({ length: n }, (_, i) => `entry ${from + i} of a log that is rather long`).join("\n") + "\n";
  const id = await space("Logs", { "big.log": "", "small.log": some(1, 100), "a.txt": "" }, ["a.txt"]);
  const { dir } = (await d.api("GET", "/workspaces/" + id)).data;
  writeFileSync(join(dir, "big.log"), some(1, 250_000));
  const { page } = a;
  const { keyboard } = page;
  const open = async (name: string) => {
    await keyboard.press("Control+P");
    await keyboard.type(name);
    await page.locator("#found [aria-selected=true]", { hasText: name }).waitFor();
    await keyboard.press("Enter");
  };
  await open("big.log");
  await page.locator(".tool", { hasText: "250,000 lines" }).waitFor();
  await page.locator(".row", { hasText: "entry 1 of" }).waitFor();
  await page.getByLabel("Text of the file").focus();
  await keyboard.press("End");
  await page.locator(".row", { hasText: "entry 250000 of" }).waitFor();
  appendFileSync(join(dir, "big.log"), some(250_001, 700));
  await page.locator(".row", { hasText: "entry 250700 of" }).waitFor();
  await open("small.log");
  await page.locator(".view-line", { hasText: "entry 1 of" }).waitFor();
  await keyboard.press("Control+End");
  await page.locator(".view-line", { hasText: "entry 100 of" }).waitFor();
  appendFileSync(join(dir, "small.log"), some(101, 80));
  await page.locator(".view-line", { hasText: "entry 180 of" }).waitFor();
});

test("whoever opens a file and writes at once writes in that file", async (t) => {
  t.after(() => d.api("PATCH", "/prefs", { vim: false }));
  const id = await space("Quick", { "a.c": "// a\n", "b.c": "// b\n", "c.c": "// c\n", "d.c": "// d\n" }, ["a.c"]);
  const { keyboard } = a.page;
  await a.page.locator(".view-line").first().click();
  const open = async (f: string) => {
    await keyboard.press("Control+P");
    await keyboard.type(f);
    await a.page.locator("#found [aria-selected=true]", { hasText: f }).waitFor();
    await keyboard.press("Enter");
    // No hand is as quick as this one: what comes before the box has closed is for the box.
    await a.page.waitForFunction(() => !document.querySelector("dialog[open]"));
  };
  const is = (f: string, stands: string) =>
    until(f, async () => (await text(id, f)) === stands).catch(async () => assert.equal(await text(id, f), stands));
  await open("b.c");
  await keyboard.type("int n;");
  await keyboard.press("Enter");
  await is("b.c", "int n;\n// b\n");
  // Moving about in it, and what is pasted, too.
  await a.page.evaluate(() => navigator.clipboard.writeText("int pasted;"));
  await open("c.c");
  await keyboard.press("Control+End");
  await keyboard.press("Control+V");
  await keyboard.press("Enter");
  await keyboard.type("in");
  await keyboard.press("Backspace");
  await is("c.c", "// c\nint pasted;\ni");
  // The next key right behind it does not make it go away.
  for (let i = 0; i < 3; i++) {
    await keyboard.press("Control+V");
    await keyboard.press("Enter");
  }
  await is("c.c", "// c\nint pasted;\ni" + "int pasted;\n".repeat(3));
  // Vim takes the letters as what they are to it.
  await d.api("PATCH", "/prefs", { vim: true });
  await a.page.locator(".vimline", { hasText: "NORMAL" }).waitFor();
  await open("d.c");
  await keyboard.type("oint n;");
  await keyboard.press("Escape");
  await keyboard.type("ddp");
  await is("d.c", "// d\n\nint n;");
  // Without a file there is nothing that could have a mode.
  const tabs = a.page.getByRole("tab", { name: /\.c$/ });
  // One that is not saved yet is called otherwise for a moment.
  await until("four tabs, all saved", async () => (await tabs.count()) === 4);
  for (let n = 4; n; n--) {
    await keyboard.press("Alt+w");
    await until("one tab less", async () => (await tabs.count()) < n);
  }
  await a.page.locator(".vimline").waitFor({ state: "detached" });
  await open("d.c");
  await a.page.locator(".vimline", { hasText: "NORMAL" }).waitFor();
  await d.api("PATCH", "/prefs", { vim: false });
  await a.page.locator(".vimline").waitFor({ state: "detached" });
  await is("a.c", "// a\n");
  // The first file of a new workspace, asked for by its name.
  await a.go("/");
  await a.page.getByRole("combobox").first().fill("quick.py");
  await keyboard.press("Enter");
  await a.page.waitForURL(/\/w\//);
  await keyboard.type("n = 1");
  const made = a.page.url().split("/w/")[1].split(/[/?#]/)[0];
  await until("quick.py", async () => /n = 1/.test(await text(made, "quick.py")));
  assert.deepEqual(a.errors, []);
});

test("the next line begins where one would put it, without a bracket too", async () => {
  // What is typed, with Enter for each new line, and what then stands there.
  const cases: [file: string, begins: string, typed: string[], stands: string][] = [
    [
      "a.c",
      "int main(void)\n{\n    \n}\n",
      ["for (int i = 0; i < 3; i++)", "f(i);", "if (a)", "b();", "else", "c();", "if (d) {", "e();"],
      "int main(void)\n{\n    for (int i = 0; i < 3; i++)\n        f(i);\n    if (a)\n        b();\n    else\n        c();\n    if (d) {\n        e();\n    }\n}\n",
    ],
    [
      "b.c",
      "int f(int n)\n{\n    \n}\n",
      ["while (n)", "{", "n--;"],
      "int f(int n)\n{\n    while (n)\n    {\n        n--;\n    }\n}\n",
    ],
    [
      "c.c",
      "int f(int n)\n{\n    \n}\n",
      ["switch (n) {", "case 1:", "a();", "break;", "default:", "b();"],
      "int f(int n)\n{\n    switch (n) {\n    case 1:\n        a();\n        break;\n    default:\n        b();\n    }\n}\n",
    ],
    [
      "d.js",
      "function f() {\n  let n = 0;\n  \n}\n",
      ["for (const x of xs)", "g(x);", "return n;"],
      "function f() {\n  let n = 0;\n  for (const x of xs)\n    g(x);\n  return n;\n}\n",
    ],
    [
      "e.py",
      "def f(x):\n    \n",
      ["if x:", "g()", "else:", "h()", "for y in x:", "try:", "g(y)", "except ValueError:", "h()"],
      "def f(x):\n    if x:\n        g()\n    else:\n        h()\n        for y in x:\n            try:\n                g(y)\n            except ValueError:\n                h()\n",
    ],
    [
      "g.sh",
      "main() {\n    \n}\n",
      ['for f in *; do', 'if [ -f "$f" ]; then', "a", "else", "b", "fi", "done", "case $1 in", "x)", "c", ";;", "esac", "d"],
      'main() {\n    for f in *; do\n        if [ -f "$f" ]; then\n            a\n        else\n            b\n        fi\n    done\n    case $1 in\n        x)\n            c\n            ;;\n    esac\n    d\n}\n',
    ],
    ["Makefile", "\n", ["all: main.o", "gcc -o all main.o"], "all: main.o\n\tgcc -o all main.o\n"],
  ]; // prettier-ignore
  const files = Object.fromEntries(cases.map(([f, begins]) => [f, begins]));
  const id = await space("Lines", files, ["a.c"]);
  const { keyboard } = a.page;
  for (const [f, begins, typed, stands] of cases) {
    await keyboard.press("Control+P");
    await keyboard.type(f);
    await a.page.locator("#found [aria-selected=true]", { hasText: f }).waitFor();
    await keyboard.press("Enter");
    await a.page.locator('.tabs [role=tab][aria-selected="true"], [role=tab][aria-selected="true"]', { hasText: f }).first().waitFor(); // prettier-ignore
    await until("the keys in " + f, () => a.page.evaluate(() => !!document.activeElement?.closest(".monaco-editor")));
    await keyboard.press("Control+Home");
    const row = begins.split("\n").findIndex((l) => !l.trim());
    for (let i = 0; i < row; i++) await keyboard.press("ArrowDown");
    await keyboard.press("End");
    for (const [i, l] of typed.entries()) {
      if (i) await keyboard.press("Enter");
      await keyboard.type(l);
      await keyboard.press("Escape"); // no suggestion takes the Enter
    }
    await until(`${f}: ${JSON.stringify(await text(id, f))}`, async () => (await text(id, f)) === stands).catch(
      async () => assert.equal(await text(id, f), stands),
    );
  }
  assert.deepEqual(a.errors, []);
});

test("a bad line: what is typed into a shell arrives whole and once, a terminal opens late, and a new server ends the debugging", async (t) => {
  if (!existsSync("/usr/bin/gdb")) return t.skip("no gdb here");
  const id = await space("Bad line", { "a.c": "int main(void)\n{\n    int n = 1;\n    return n - 1;\n}\n" }, ["a.c"]);
  await a.go("/");
  const line = await tunnel(d.port);
  const page = await a.page.context().newPage();
  page.setDefaultTimeout(slow);
  const { keyboard } = page;
  try {
    await page.goto(`${line.base}/?key=${d.key}#/w/${id}`);
    await page.locator(".view-line").first().waitFor();
    await page.waitForLoadState("networkidle"); // the parts that are fetched ahead
    line.set("cut");
    await page.locator(".view-lines").first().click();
    await keyboard.press("Control+Backquote");
    await page.locator(".toast", { hasText: "not answering" }).waitFor();
    line.set("up");
    await page.locator(".shell .xterm").waitFor();
    await page.locator(".shell .xterm").click();
    await keyboard.type("echo ready > out.txt\n");
    await until("the shell listens", async () => (await text(id, "out.txt")) === "ready\n");
    line.set("hang");
    await keyboard.type("echo said into ");
    await new Promise((r) => setTimeout(r, 100));
    line.set("cut");
    await keyboard.type("the dark >> out.txt\n");
    line.set("up");
    await until("the command arrives", async () => /dark/.test(await text(id, "out.txt")));
    assert.equal(await text(id, "out.txt"), "ready\nsaid into the dark\n");

    await page.locator(".view-lines").first().click();
    await keyboard.press("F5");
    await page.locator(".monaco-editor .here").waitFor();
    const old = d;
    d = await startDesk({ home: old.home });
    line.set("cut");
    line.lead(d.port);
    process.kill(old.pid);
    line.set("up");
    await page.locator(".toast", { hasText: "Debugging has ended" }).waitFor();
    assert.equal(await page.locator(".monaco-editor .here").count(), 0, "no line is marked for a program that is gone");
  } finally {
    await page.close();
    line.close();
  }
});
