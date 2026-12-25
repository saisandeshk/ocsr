// The debugger as someone uses it: with the keys, the margin and the panel, in a real browser.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import type { Page } from "playwright-core";
import { type Desk, openApp, patience, root, startDesk } from "./lib/desk.ts";

let d: Desk;
let app: Awaited<ReturnType<typeof openApp>>;
let page: Page;
const sample = (name: string) => readFileSync(join(root, "test/debug", name), "utf8");
const crash =
  '#include <stdio.h>\nstruct node { int value; struct node *next; };\nint main(void)\n{\n    struct node n = { 7, NULL };\n    printf("%d\\n", n.next->value);\n}\n';
const panel = () => page.locator(".debug");
const status = () => panel().locator("[role=status]").innerText();
const row = (name: string) =>
  panel()
    .locator(".row", { has: page.locator(`.name:text-is("${name}")`) })
    .first();
/** Waits until the head of the panel says it. */
const says = (text: RegExp) =>
  page.waitForFunction(
    ([s, f]) => new RegExp(s, f).test(document.querySelector(".debug > .row")?.textContent ?? ""),
    [text.source, text.flags] as const,
    { timeout: 15000 * patience },
  );
const open = async (name: string) => {
  await page
    .locator(".files >> text=" + name)
    .first()
    .dblclick();
  await page.waitForFunction(
    (n) => document.querySelector(".tab.on, [role=tab][aria-selected=true]")?.textContent?.includes(n),
    name,
  );
  await page.locator(".monaco-editor .view-line").first().waitFor();
};
/** The number of the line that the arrow points at. The arrow has a layer of its own, so it is found by its height on the screen. */
const line = () =>
  page
    .waitForFunction(() => {
      const g = document.querySelector(".monaco-editor .here");
      if (!g) return false;
      const y = g.getBoundingClientRect();
      const n = [...g.closest(".monaco-editor")!.querySelectorAll(".line-numbers")].find((e) => {
        const r = e.getBoundingClientRect();
        return r.top <= y.top + y.height / 2 && r.bottom > y.top + y.height / 2;
      });
      return n?.textContent || false;
    })
    .then((h) => h.jsonValue());
/** Clicks beside the number of a line. */
const margin = async (n: number) => {
  const b = (await page
    .locator(".monaco-editor .margin-view-overlays .line-numbers", { hasText: new RegExp(`^${n}$`) })
    .boundingBox())!;
  await page.mouse.click(b.x - 8, b.y + b.height / 2);
};

before(async () => {
  d = await startDesk();
  const ws = (await d.api("POST", "/workspaces", { name: "Debugging", path: "core" })).data.id;
  for (const [name, text] of [
    ["list.c", sample("list.c")],
    ["deadlock.c", sample("deadlock.c")],
    ["crash.c", crash],
    ["ask.py", 'name = input("Who? ")\nsize = len(name)\nprint(size)\n'],
  ])
    await d.api("PUT", `/workspaces/${ws}/file/${name}`, { text });
  await d.api("PATCH", `/workspaces/${ws}`, { ide: { tabs: [], active: null, files: true } });
  app = await openApp(d);
  page = app.page;
  page.setDefaultTimeout(12000 * patience);
  await app.go("/w/" + ws);
  await page.locator(".files >> text=list.c").waitFor();
});
after(async () => {
  await app?.browser.close();
  await d.stop();
});

test("without a breakpoint it stops at the first line, and steps with the keys", async () => {
  await open("list.c");
  await page.keyboard.press("F5");
  await says(/Paused at the start/);
  const first = Number(await line());
  await page.keyboard.press("F10");
  for (let i = 0; Number(await line()) <= first; i++) {
    assert.ok(i < 50, "the arrow moved on");
    await page.waitForTimeout(50);
  }
  await page.keyboard.press("Shift+F5");
  await says(/Stopped/);
});
test("a click in the margin stops it there, and each line says what it worked with", async () => {
  await margin(27);
  await page.keyboard.press("F5");
  await says(/Stopped at a breakpoint/);
  assert.equal(await line(), "27");
  await page.waitForFunction(() =>
    [...document.querySelectorAll(".debug-value")].some((e) =>
      /total = 0/.test(e.textContent!.replaceAll("\u00a0", " ")),
    ),
  );
  assert.match(await panel().locator(".calls").innerText(), /sum[\s\S]*main/);
  await page.keyboard.press("F5");
  await page.waitForFunction(() =>
    /^total\s*3/.test(
      [...document.querySelectorAll(".debug .row")]
        .find((r) => r.querySelector(".name")?.textContent === "total")
        ?.textContent?.trim() ?? "",
    ),
  );
  assert.ok(await row("total").evaluate((e) => e.classList.contains("changed")), "what changed is marked");
});
test("a value unfolds, and can be changed", async () => {
  await row("p").locator(".fold").click();
  await row("value").waitFor();
  assert.match(await row("value").innerText(), /2/);
  await row("total").locator(".value").dblclick();
  await page.keyboard.type("40");
  await page.keyboard.press("Enter");
  await page.waitForFunction(() =>
    /40/.test(
      [...document.querySelectorAll(".debug .row")].find((r) => r.querySelector(".name")?.textContent === "total")
        ?.textContent ?? "",
    ),
  );
});
test("the console answers, and an expression can be watched", async () => {
  await panel().getByRole("tab", { name: "Console" }).click();
  await page.keyboard.type("total + 2");
  await page.keyboard.press("Enter");
  await page.waitForFunction(() => /42/.test(document.querySelector(".debug .lines")?.textContent ?? ""));
  const w = panel().getByLabel("Watch an expression");
  await w.fill("total * 2");
  await w.press("Enter");
  await page.waitForFunction(() =>
    /total \* 2\s*80/.test(document.querySelector(".debug .watched")?.textContent ?? ""),
  );
});
test("the memory of a value names its bytes", async () => {
  await row("p").click({ button: "right" });
  await page.getByText("Show the memory it points to").click();
  const m = page.locator(".memory");
  await m.locator(".parts").waitFor();
  assert.match(await m.locator(".parts").innerText(), /value\s*4[\s\S]*name\s*12[\s\S]*next\s*8/);
  assert.match(await m.locator(".tools").innerText(), /24 bytes/);
  assert.equal(await m.locator(".hex i.own").count(), 24);
  await page.keyboard.press("Shift+F5");
  await says(/Stopped/);
  await margin(27);
});
test("a crash stops where it happened and says why", async () => {
  await open("crash.c");
  await page.keyboard.press("Mod+Enter".replace("Mod", "Control"));
  await page.locator(".crash, .output").first().waitFor();
  await page.getByRole("button", { name: /Debug/ }).last().click();
  await says(/Segmentation fault/);
  assert.match(await panel().locator("> .row").innerText(), /null pointer/);
  assert.equal(await line(), "6");
  await page.keyboard.press("Shift+F5");
  await says(/Stopped/);
  await page.keyboard.press("F5");
  await says(/Segmentation fault/); // the key goes there too, as long as the crash is what is on the screen
  await page.keyboard.press("Shift+F5");
  await says(/Stopped/);
});
test("two threads that wait for each other are found", async () => {
  await open("deadlock.c");
  await page.keyboard.press("F5");
  await says(/Paused at the start/);
  await page.keyboard.press("F5");
  await page.waitForTimeout(700);
  await page.keyboard.press("F6");
  await says(/wait for each other/);
  assert.equal(await panel().locator(".thread.tied").count(), 2);
  assert.match(await panel().locator(".calls").innerText(), /forks\[1\], which thread \d holds/);
  await page.keyboard.press("Shift+F5");
  await says(/Stopped/);
});
test("Python: the keys step, what is typed goes to the program", async () => {
  await open("ask.py");
  await page.keyboard.press("F5");
  await says(/Paused at the start/);
  await page.keyboard.press("F10");
  await says(/Waiting for input/);
  await page.keyboard.press("F10");
  await page.keyboard.type("Ada\n");
  await says(/Paused/);
  await page.waitForFunction(() =>
    /Ada/.test(
      [...document.querySelectorAll(".debug .row")].find((r) => r.querySelector(".name")?.textContent === "name")
        ?.textContent ?? "",
    ),
  );
  assert.match(await row("name").innerText(), /'Ada'/, "F10 did not end up in the answer");
  await page.keyboard.press("F5");
  await says(/Ended/);
  assert.equal(await status(), "Ended normally");
});
test("nothing went wrong on the page", () =>
  assert.deepEqual(
    app.errors.filter((e) => !/404|WebGL/.test(e)),
    [],
  ));
