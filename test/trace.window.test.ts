// The time machine as someone uses it: with the keys, the track, the margin and the values, in a real browser.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import type { Page } from "playwright-core";
import { type Desk, exercises, openApp, patience, root, startDesk } from "./lib/desk.ts";

let d: Desk;
let app: Awaited<ReturnType<typeof openApp>>;
let page: Page;
let ws = "";
const classic = (name: string) => readFileSync(join(root, "test/trace/classics", name), "utf8");
const crash =
  '#include <stdio.h>\nstruct node { int value; struct node *next; };\nint main(void)\n{\n    struct node n = { 7, NULL };\n    printf("%d\\n", n.value);\n    printf("%d\\n", n.next->value);\n}\n';
const m = () => page.locator(".machine");
const at = async () => Number((await m().locator(".count").innerText()).replace(/[^\d/]/g, "").split("/")[0]);
const all = async () => Number((await m().locator(".count").innerText()).replace(/[^\d/]/g, "").split("/")[1]);
const value = (name: string) =>
  m()
    .locator(".values .row", { has: page.locator(`.name:text-is("${name}")`) })
    .first();
/** The line the arrow in the editor points at. */
const arrow = () =>
  page.evaluate(() => {
    const g = document.querySelector(".monaco-editor .here");
    if (!g) return 0;
    const y = g.getBoundingClientRect();
    const n = [...g.closest(".monaco-editor")!.querySelectorAll(".line-numbers")].find((e) => {
      const r = e.getBoundingClientRect();
      return r.top <= y.top + y.height / 2 && r.bottom > y.top + y.height / 2;
    });
    return Number(n?.textContent) || 0;
  });
/** The line the panel names. The editor has to show the same one a moment later. */
const line = async () => {
  const n = Number((await m().locator(".where").innerText()).split(":").pop());
  await until(async () => (await arrow()) === n, `the arrow at line ${n}`);
  return n;
};
const until = async (f: () => Promise<unknown>, what: string) => {
  for (let i = 0; i < 120; i++) {
    if (await f().catch(() => false)) return;
    await page.waitForTimeout(50);
  }
  assert.fail("Waited in vain: " + what);
};
const record = async (name: string) => {
  await page
    .locator(".files >> text=" + name)
    .first()
    .dblclick();
  await until(
    async () => (await page.locator(".tab.on, [role=tab][aria-selected=true]").first().innerText()).includes(name),
    name + " is open",
  );
  await page.locator(".monaco-editor .view-line").first().waitFor();
  await page.waitForTimeout(200);
  await page.keyboard.press("Control+Shift+Enter");
  await until(
    async () =>
      (await m().locator(".count").count()) > 0 &&
      (await page.evaluate(() => document.activeElement?.classList.contains("machine"))),
    name + " is recorded",
  );
};

before(async () => {
  d = await startDesk();
  ws = (await d.api("POST", "/workspaces", { name: "Time", path: "core" })).data.id;
  const files: Record<string, string> = {
    "reverse.c": classic("reverse.c"),
    "quicksort.c": classic("quicksort.c"),
    "tree.py": classic("tree.py"),
    "crash.c": crash,
    "leak.c":
      '#include <stdlib.h>\n#include <string.h>\nint main(void) {\n    int *a = malloc(40);\n    char *name = strdup("pears");\n    free(a);\n    return !name;\n}\n',
    "loop.py": "total = 0\nfor i in range(400):\n    total += i\nprint(total)\n",
  };
  for (const [name, text] of Object.entries(files)) await d.api("PUT", `/workspaces/${ws}/file/${name}`, { text });
  await d.api("PATCH", `/workspaces/${ws}`, { ide: { tabs: [], active: null, files: true } });
  app = await openApp(d);
  page = app.page;
  page.setDefaultTimeout(12000 * patience);
  await app.go("/w/" + ws);
  await page.locator(".files >> text=reverse.c").waitFor();
});
after(async () => {
  await app?.browser.close();
  await d.stop();
});

test("one key records; the arrow keys move, and the editor and the values follow", async () => {
  await record("reverse.c");
  assert.equal(await at(), 1);
  assert.equal(await line(), 31);
  const n = await all();
  assert.ok(n > 80);
  for (let i = 0; i < 6; i++) await page.keyboard.press("ArrowRight");
  assert.equal(await at(), 7);
  assert.equal(await line(), 14);
  assert.match(await value("n").innerText(), /value: 25/);
  assert.match(await m().locator(".says").innerText(), /n->next = NULL/);
  assert.equal(await m().locator(".picture .box").count(), 1);
  await page.keyboard.press("ArrowLeft");
  assert.equal(await at(), 6);
  assert.equal(await line(), 13);
  await page.keyboard.press("End");
  assert.equal(await at(), n);
  await until(async () => (await m().locator(".picture .box").count()) === 5, "five nodes");
  assert.match(await m().locator(".says").innerText(), /Ended normally/);
  await page.keyboard.press("Home");
  assert.equal(await at(), 1);
});
test("Shift steps over a call; up and down go to where a call begins and ends", async () => {
  await page.keyboard.press("ArrowRight");
  await page.keyboard.press("ArrowRight");
  assert.equal(await line(), 33);
  await page.keyboard.press("Shift+ArrowRight");
  assert.equal(await m().locator(".where").innerText(), "main:33");
  assert.match(await m().locator(".says").innerText(), /push returned/);
  await page.keyboard.press("ArrowLeft");
  assert.match(await m().locator(".where").innerText(), /^push/);
  await page.keyboard.press("ArrowUp");
  assert.equal(await line(), 11);
  await page.keyboard.press("ArrowDown");
  assert.equal(await line(), 15);
});
test("a click in the margin goes to the next time that line ran", async () => {
  const click = async (n: number, shift = false) => {
    const number = page.locator(".monaco-editor .margin-view-overlays .line-numbers", {
      hasText: new RegExp(`^${n}$`),
    });
    // The editor may be drawing its lines anew just now.
    let b = await number.boundingBox();
    for (let i = 0; !b && i < 50; i++) {
      await page.waitForTimeout(40);
      b = await number.boundingBox();
    }
    assert.ok(b, `line ${n} is on the screen`);
    if (shift) await page.keyboard.down("Shift");
    await page.mouse.click(b.x - 8, b.y + b.height / 2);
    if (shift) await page.keyboard.up("Shift");
  };
  const from = await at();
  await click(13);
  const one = await at();
  assert.ok(one > from);
  await click(13);
  const two = await at();
  assert.ok(two > one);
  assert.equal(await line(), 13);
  await click(13, true);
  assert.equal(await at(), one);
  assert.equal(await page.locator(".monaco-editor .point").count(), 0, "it sets no breakpoint meanwhile");
});
test("every value knows where it came from, and its life is drawn on the track", async () => {
  await record("quicksort.c");
  await page.keyboard.press("End");
  await value("nums").locator(".fold").click();
  const cell = m()
    .locator(".values .row", { has: page.locator('.name:text-is("0")') })
    .first();
  assert.match(await cell.innerText(), /1$/);
  await cell.hover();
  await cell.locator(".when").click();
  assert.equal(await line(), 6);
  assert.match(await m().locator(".where").innerText(), /^swap/);
  await page.keyboard.press("End");
  await cell.locator(".it").click();
  assert.match(await m().locator(".track .focus").innerText(), /0\s*\d+ values, 1 to 7/);
  await page.keyboard.press("Escape");
  assert.equal(await m().locator(".track .focus").count(), 0);
});
test("dragging along the track goes through time", async () => {
  const t = (await m().locator(".track").boundingBox())!;
  const n = await all();
  await page.mouse.move(t.x + t.width * 0.25, t.y + 50);
  await page.mouse.down();
  const first = await at();
  assert.ok(Math.abs(first - n * 0.25) < n * 0.04);
  for (let k = 0; k <= 10; k++) await page.mouse.move(t.x + t.width * (0.25 + k * 0.05), t.y + 50);
  await page.mouse.up();
  assert.ok(Math.abs((await at()) - n * 0.75) < n * 0.04);
});
test("what it printed leads back to the line that printed it", async () => {
  await record("reverse.c");
  const out = m().locator(".printed pre");
  await until(async () => /25\n16/.test(await out.innerText()), "the output");
  const b = (await out.boundingBox())!;
  await page.mouse.click(b.x + 18, b.y + 11);
  assert.equal(await line(), 36);
  await page.keyboard.press("ArrowRight");
  await until(
    async () => (await m().locator(".printed .now").innerText()).trim() === "25",
    "the first number stands out",
  );
});
test("a crash opens at the crash", async () => {
  await record("crash.c");
  assert.equal(await line(), 7);
  assert.match(await m().locator(".says.bad").innerText(), /NULL/);
  await page.keyboard.press("ArrowLeft");
  assert.equal(await line(), 6);
});
test("what was never freed leads to the line that asked for it", async () => {
  await record("leak.c");
  await m().locator(".leaks button", { hasText: "6 bytes" }).click();
  assert.equal(await line(), 5);
  assert.equal(await m().locator(".leaks button").count(), 1);
});
test("Python, played from the beginning", async () => {
  await record("tree.py");
  await page.keyboard.press("End");
  await until(async () => (await m().locator(".picture .box.tree").count()) === 6, "six tree nodes");
  await record("loop.py");
  assert.ok((await all()) > 800);
  await page.keyboard.press("Space");
  await until(async () => (await at()) > 2, "it plays");
  await page.keyboard.press("Space");
  const here = await at();
  await page.waitForTimeout(600);
  assert.equal(await at(), here, "and pauses");
});
test("after a change the recording says so, and one key records again at the same place", async () => {
  await page.keyboard.press("Home");
  for (let i = 0; i < 4; i++) await page.keyboard.press("ArrowRight");
  const here = await at();
  await page
    .locator(".monaco-editor")
    .first()
    .click({ position: { x: 300, y: 40 } });
  await page.keyboard.press("Control+Home");
  await page.keyboard.type("start = 5\n");
  await m().locator(".stale").waitFor();
  assert.equal(await page.locator(".monaco-editor .stopped").count(), 0, "it marks no lines that may be wrong");
  await page.keyboard.press("Control+Shift+Enter");
  await until(
    async () =>
      (await m().locator(".stale").count()) === 0 && (await m().locator(".values").innerText()).includes("start"),
    "the new recording",
  );
  assert.equal(await at(), here);
});
test("a program that never ends can be stopped, and what it did stays", async () => {
  await d.api("PUT", `/workspaces/${ws}/file/server.c`, {
    text: "#include <unistd.h>\nint main(void)\n{\n    int turns = 0;\n    while (1) {\n        turns++;\n        usleep(20000);\n    }\n}\n",
  });
  await page.locator(".files >> text=server.c").waitFor();
  await page.locator(".files >> text=server.c").dblclick();
  await page.waitForTimeout(400);
  await page.keyboard.press("Control+Shift+Enter");
  await m().getByRole("button", { name: "Stop" }).click();
  await until(async () => (await m().getByRole("button", { name: "Stop" }).count()) === 0, "it has stopped");
  assert.ok((await all()) > 30);
  await m().focus();
  await page.keyboard.press("End");
  assert.match(await value("turns").innerText(), /\d\d/);
});
test("a program that does not build says why", async () => {
  await page.keyboard.press("Control+End");
  await d.api("PUT", `/workspaces/${ws}/file/bad.c`, { text: "int main(void) { return y; }\n" });
  await page.locator(".files >> text=bad.c").waitFor();
  await page.locator(".files >> text=bad.c").dblclick();
  await page.waitForTimeout(400);
  await page.keyboard.press("Control+Shift+Enter");
  await until(async () => /undeclared/.test(await m().locator(".wait pre").innerText()), "the compiler's words");
});
test("a test in C ends with what it found, and not with a number only the desk knows", async (t) => {
  if (!(await exercises(d))) return t.skip("the exercises are not on this machine");
  const id = (await d.api("POST", "/workspaces", { name: "A test in C" })).data.id;
  const text = readFileSync(join(root, "content/tests/oser/allocators/alignment/start.c"), "utf8");
  await d.api("PUT", `/workspaces/${id}/file/projects/allocators/alignment.c`, { text });
  const tabs = ["projects/allocators/alignment.c"];
  await d.api("PATCH", "/workspaces/" + id, { ide: { tabs, active: tabs[0], files: true } });
  await app.go("/w/" + id);
  await page.locator(".view-lines >> text=aligned_malloc").first().click();
  await page.keyboard.press("Alt+t");
  await page.getByRole("button", { name: "Watch it run" }).first().click();
  await until(async () => (await m().locator(".test").count()) === 1 && (await all()) > 1, "the test is recorded");
  await page.keyboard.press("End");
  await until(async () => (await at()) === (await all()), "the last line");
  assert.doesNotMatch(await m().innerText(), /exit code|Ended/);
});
test("a file that only defines a function says so when it runs, and a test of it or a call shows it at work", async (t) => {
  const id = (await d.api("POST", "/workspaces", { name: "Only a function" })).data.id;
  const put = (f: string, text: string) => d.api("PUT", `/workspaces/${id}/file/${f}`, { text });
  await put(
    "solution.py",
    'def add(a: int, b: int) -> int:\n    """Both together."""\n    total = a + b\n    return total\n',
  );
  await put("tests.py", "from solution import add\n\n\ndef test_small():\n    assert add(2, 3) == 5\n");
  await d.api("PATCH", "/workspaces/" + id, { ide: { tabs: [], active: null, files: true } });
  await app.go("/w/" + id);
  await page.locator(".files >> text=solution.py").first().dblclick();
  await until(
    async () => /def\sadd/.test(await page.locator(".monaco-editor .view-lines").first().innerText()),
    "the file is open",
  );
  await page.keyboard.press("Control+Enter");
  const says = page.locator(".uncalled");
  await says.first().waitFor({ timeout: 10_000 * patience });
  assert.match(await says.first().innerText(), /add\s+is defined here, and nothing calls it\./);
  // The time machine has nothing to show of it but a test.
  await page.keyboard.press("Control+Shift+Enter");
  const watch = m().getByRole("button", { name: "Watch a test" });
  await until(async () => (await watch.count()) || (await m().locator(".count").count()), "it is recorded");
  if (
    !(await watch.waitFor({ timeout: 5_000 * patience }).then(
      () => true,
      () => false,
    ))
  )
    return t.skip("no pytest here");
  await watch.click();
  await until(async () => (await m().locator(".test").count()) === 1 && (await all()) > 1, "the test is recorded");
  assert.match(await m().locator(".test").innerText(), /Small/);
  await until(async () => {
    await page.keyboard.press("ArrowRight");
    return (await value("total").innerText()).includes("5");
  }, "total is 5 in the test");
  // And a call that one writes oneself: its arguments are there to be replaced.
  await page.keyboard.press("Escape");
  await page.keyboard.press("Control+Enter");
  await says.first().getByRole("button", { name: "Write a call" }).click();
  await page.keyboard.type("20");
  await page.keyboard.press("Tab");
  await page.keyboard.type("22");
  const text = async () => (await d.api("GET", `/workspaces/${id}/file/solution.py`)).data.text;
  await until(async () => (await text()).endsWith("return total\n\n\nprint(add(20, 22))\n"), "the call is written");
  await page.keyboard.press("Control+Enter");
  await until(async () => /42/.test((await d.api("GET", `/run/${id}/output`)).data.text), "it prints 42");
  assert.equal(await says.count(), 0);
});
test("nothing went wrong on the page", () =>
  assert.deepEqual(
    app.errors.filter((e) => !/404|WebGL/.test(e)),
    [],
  ));
