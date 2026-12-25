// Cells in the window, by keyboard: what is run, what it gives, and that nothing moves under the hands.
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import type { Locator } from "playwright-core";
import { openApp, patience, shown, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
before(async () => {
  d = await startDesk();
  a = await openApp(d);
  a.page.setDefaultTimeout(8000 * patience);
});
after(async () => {
  await a.browser.close();
  await d.stop();
});
async function space(name: string, files: Record<string, string>, active: string, first?: string) {
  const { id } = (await d.api("POST", "/workspaces", { name })).data;
  await d.api("POST", `/workspaces/${id}/files`, { do: "write", path: "", files });
  await d.api("PATCH", "/workspaces/" + id, { view: "code", ide: { tabs: [active], active } });
  await a.go("/w/" + id);
  await a.page.waitForFunction((n) => document.title === n, name);
  // The workspace before may still be there: only its own words tell that this one has come.
  await shown(a.page, line(first ?? files[active].split("\n")[1]));
  await a.page.waitForSelector(".cell-zone.head .cell-room", { state: "attached" });
  const file = (p: string) => join(d.home, "workspaces", id, p);
  return { id, file, read: (p: string) => readFileSync(file(p), "utf8") };
}
const press = async (...keys: string[]) => {
  for (const k of keys) await a.page.keyboard.press(k);
};
const type = (t: string) => a.page.keyboard.type(t);
const open = async (file: string) => {
  await press("Control+p");
  await shown(a.page, a.page.locator("dialog[open] input"));
  await type(file);
  await shown(a.page, a.page.locator("dialog[open] [aria-selected=true]", { hasText: file }));
  await press("Enter");
};
/** A line of the text. Its spaces are not ordinary ones. */
const line = (words: string, page = a.page) =>
  page
    .locator(".view-line", { hasText: new RegExp(words.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/ /g, "\\s")) })
    .first();
/** Where it is. */
async function place(words: string, page = a.page) {
  let b: Awaited<ReturnType<Locator["boundingBox"]>> = null;
  // The editor draws its lines anew now and then: one that was there a moment ago may be another by now.
  while (!b) {
    await shown(page, line(words, page));
    b = await line(words, page).boundingBox();
  }
  return b;
}
/** Clicks at its beginning. */
async function click(words: string, page = a.page) {
  const b = await place(words, page);
  await page.mouse.click(b.x + 3, b.y + 8);
}
const result = (text: string | RegExp, page = a.page) => page.locator(".results", { hasText: text });
const cursor = () =>
  a.page.evaluate(() => {
    for (const b of document.querySelectorAll("footer button"))
      if (/^\d+:\d+$/.test(b.textContent!.trim())) return b.textContent!.trim();
  });
async function until(f: () => Promise<unknown>) {
  for (let i = 0; i < 80 * patience; i++) {
    if (await f()) return;
    await new Promise((r) => setTimeout(r, 50));
  }
  throw new Error("It did not come to that: " + f);
}

test("cell by cell to the end, where a new one begins", async () => {
  const w = await space("Steps", { "a.py": "# %% One\nx = 20\nprint('x is', x)\n\n# %%\nx + 1\n" }, "a.py");
  await click("x = 20");
  await press("Shift+Enter");
  await shown(a.page, result("x is 20"));
  await until(async () => (await cursor()) === "6:1");
  await press("Shift+Enter");
  await shown(a.page, result(/^\s*21\s*$/));
  // The cursor stands in a new cell already.
  await type("import time; time.sleep(.3); x * 2");
  await press("Control+Enter");
  await shown(a.page, result(/^\s*40\s*$/));
  await shown(a.page, a.page.locator(".head .n", { hasText: "[3]" }));
  await until(async () => w.read("a.py").endsWith("x + 1\n\n# %%\nimport time; time.sleep(.3); x * 2"));
  // What is run once more has other results, and the code that changed since says so.
  await press("End", "Backspace");
  await type("3");
  await shown(a.page, a.page.locator(".head .edited"));
  await press("Control+Enter");
  await shown(a.page, result(/^\s*60\s*$/));
  assert.equal(await a.page.locator(".head .edited").count(), 0);
});

test("text reads as text, and as source while it is written", async () => {
  await space(
    "Words",
    { "a.py": "# %%\nfirst = 1\n\n# %% [markdown]\n# # A *title*\n# with $a^2$\n\n# %%\nlast = 2\n" },
    "a.py",
  );
  const title = a.page.locator(".cells-prose h1", { hasText: "A title" });
  await shown(a.page, title);
  await shown(a.page, a.page.locator(".cells-prose .katex"));
  assert.equal(await a.page.locator(".view-line", { hasText: "title" }).count(), 0, "its source is folded away");
  await click("first = 1");
  // Down through it without opening it, and up again.
  await press("ArrowDown", "ArrowDown");
  await shown(a.page, a.page.locator("[data-cells=resting]"));
  await press("ArrowDown");
  await until(async () => (await cursor())?.startsWith("8:"));
  await press("ArrowUp");
  await shown(a.page, a.page.locator("[data-cells=resting]"));
  await press("Enter");
  await shown(a.page, a.page.locator(".view-line", { hasText: "title" }));
  await press("End");
  await type(" anew");
  await press("Shift+Enter");
  await shown(a.page, a.page.locator(".cells-prose h1", { hasText: "A title anew" }));
  await until(async () => (await cursor()) === "9:1");
});

test("an error leads to its line, also in another cell", async () => {
  const code = "# %% Helper\ndef half(x):\n    return x / 0\n\n# %%\nhalf(3)\n";
  await space("Wrong", { "a.py": code, "b.csv": "x,y\n1,2\n" }, "a.py");
  await click("def half");
  await press("Shift+Enter", "Control+Enter");
  await shown(a.page, result("ZeroDivisionError"));
  await shown(a.page, a.page.locator(".view-overlays .cell-wrong"));
  // Another tab without a text and back: the results are still above the text, where the pointer reaches them.
  await open("b.csv");
  await shown(a.page, a.page.getByRole("columnheader", { name: "y" }));
  await open("a.py");
  await shown(a.page, result("ZeroDivisionError"));
  await a.page.locator(".wrong button", { hasText: "Helper, line 3" }).click();
  await until(async () => (await cursor())?.startsWith("3:"));
  await press("End", "Backspace");
  await type("2");
  await until(async () => (await a.page.locator(".view-overlays .cell-wrong").count()) === 0);
});

test("a question is answered below the cell, and what does not end is stopped", async () => {
  await space(
    "Ask",
    { "a.py": "# %%\nname = input('Who? ')\nprint('hello', name)\n\n# %%\nwhile True:\n    pass\n\n# %%\n'after'\n" },
    "a.py",
  );
  await click("name = input");
  await press("Control+Enter");
  await a.page.waitForFunction(() => document.activeElement?.ariaLabel === "Who? ");
  await type("Ada");
  await press("Enter");
  await shown(a.page, result("hello Ada"));
  await click("while True");
  await press("Shift+Enter", "Control+Enter");
  await shown(a.page, a.page.locator(".say", { hasText: "waiting" }).or(a.page.locator(".play.waits")).first());
  await press("Shift+F5");
  await shown(a.page, a.page.locator(".head .stopped"));
  await press("Control+Enter");
  await shown(a.page, result("'after'"));
});

test("a window that comes back finds what was printed without it, and two see the same", async () => {
  await space(
    "Again",
    { "a.py": "# %%\nimport time\nfor i in range(30):\n    print('step', i)\n    time.sleep(.05)\n" },
    "a.py",
  );
  await click("import time");
  await press("Control+Enter");
  await shown(a.page, result("step 2"));
  await a.page.reload();
  await shown(a.page, result("step 29"));
  await shown(a.page, result("step 0"));
  const other = await a.context.newPage();
  await other.goto(a.page.url());
  await shown(other, result("step 29", other));
  await click("import time", other);
  await other.keyboard.type("print('from the other')\n");
  await other.keyboard.press("Control+Enter");
  await shown(a.page, result("from the other"));
  await other.close();
});

test("a notebook file: its results are there, a run and an edit go into it, and others may change it too", async () => {
  const code = (source: string, n: number | null, out: string) => ({
    cell_type: "code",
    execution_count: n,
    metadata: { theirs: [1, 2] },
    outputs: n
      ? [{ data: { "text/plain": [out] }, execution_count: n, metadata: {}, output_type: "execute_result" }]
      : [],
    source: source.split(/(?<=\n)/),
  });
  const words = { cell_type: "markdown", metadata: {}, source: ["## Some words"] };
  const book = (...cells: object[]) =>
    JSON.stringify({ cells, metadata: { kernelspec: { name: "python3" } }, nbformat: 4, nbformat_minor: 4 }, null, 1) +
    "\n";
  const before = book(words, code("6 * 7", 5, "'from before'"), code("last = 1", null, ""));
  const w = await space("Book", { "a.ipynb": before }, "a.ipynb", "6 * 7");
  await shown(a.page, result("'from before'"));
  await shown(a.page, a.page.locator(".cells-prose h2", { hasText: "Some words" }));
  await click("6 * 7");
  await press("Control+Enter");
  await shown(a.page, result(/^\s*42\s*$/));
  await until(async () => w.read("a.ipynb") === book(words, code("6 * 7", 1, "42"), code("last = 1", null, "")));
  await click("last = 1");
  await press("End");
  await type("23");
  await until(async () => w.read("a.ipynb") === book(words, code("6 * 7", 1, "42"), code("last = 123", null, "")));
  // Another program writes it: what it gave is shown, and the cursor stays.
  const at = await cursor();
  writeFileSync(w.file("a.ipynb"), book(words, code("6 * 7", 9, "'theirs'"), code("last = 123", null, "")));
  await shown(a.page, result("'theirs'"));
  assert.equal(await cursor(), at);
  // Broken in between, and whole again.
  writeFileSync(w.file("a.ipynb"), before.slice(0, 200));
  await shown(a.page, a.page.locator(".note", { hasText: "cannot be read" }));
  await shown(a.page, line('"cells"'));
  writeFileSync(w.file("a.ipynb"), before);
  await shown(a.page, result("'from before'"));
  assert.equal(await a.page.locator(".note").count(), 0);
  assert.equal(w.read("a.ipynb"), before);
});

test("a cell that is run before the desk has answered runs when it does", async () => {
  await a.page.routeWebSocket(/\/ws\/cells\//, async (ws) => {
    await new Promise((r) => setTimeout(r, 900));
    ws.connectToServer();
  });
  await space("Early", { "a.py": "# %%\nprint(6 * 7)\n" }, "a.py", "6 * 7");
  await click("6 * 7");
  await press("Control+Enter");
  await shown(a.page, result(/^\s*42\s*$/));
  await a.page.unrouteAll({ behavior: "ignoreErrors" });
});

test("names, and a table beside the code", async () => {
  await space("Names", { "a.py": "# %%\nrows = [[i, i * i] for i in range(1000)]\nlabel = 'squares'\n" }, "a.py");
  await click("label");
  await press("Control+Enter");
  await a.page.locator("footer button", { hasText: /^\s*Python \d/ }).click();
  await a.page.getByRole("menuitem", { name: "Names and values" }).click();
  await shown(a.page, a.page.locator(".names .row", { hasText: "label" }));
  await a.page.getByRole("button", { name: "Open rows as a table" }).click();
  const table = a.page.locator("[role=table]");
  await shown(a.page, table.locator("[role=cell]", { hasText: /^\s*81\s*$/ }));
  await a.page.locator("[aria-label=Table]").evaluate((n) => (n.scrollTop = n.scrollHeight));
  await shown(a.page, table.locator("[role=cell]", { hasText: "998001" }));
});

test("what one reads and writes stays where it is when results come above", async () => {
  const slow = "# %%\nimport time\ntime.sleep(.6)\nfor i in range(20): print(i)\n\n";
  const rest = Array.from({ length: 30 }, (_, i) => `# %% Part ${i}\nvalue_${i} = ${i}\n`).join("\n");
  await space("Still", { "a.py": slow + rest }, "a.py");
  await click("import time");
  await press("Control+Enter");
  await a.page.mouse.move(700, 500);
  for (let i = 0; i < 8; i++) await a.page.mouse.wheel(0, 500);
  await a.page.waitForTimeout(250);
  const was = await place("value_9 =");
  assert.ok(was.y > 100, "it is in view, and the cell that runs is not");
  await until(() => a.page.locator("footer button", { hasText: /^\s*Python \d/ }).count());
  await a.page.waitForTimeout(200);
  assert.equal((await place("value_9 =")).y, was.y);
});

test("nothing went wrong on the way", () => {
  assert.deepEqual(a.errors, []);
});
