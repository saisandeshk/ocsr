import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import type { Page } from "playwright-core";
import { openApp, patience, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let app: Awaited<ReturnType<typeof openApp>>;
let page: Page;
let here = false;
let ws = "";
const lesson = (ref: string, title: string) => ({
  id: ref.replace(/\W/g, "").slice(-12),
  kind: ref.startsWith("oser/") ? "exercise" : ref.startsWith("trentorch/") ? "problem" : "lesson",
  ref,
  title,
});
const view = () => page.locator(".view.on [role=document]");
const body = () => page.locator(".view.on article");
const settled = (ms = 500) => page.waitForTimeout(ms);
before(async () => {
  d = await startDesk();
  here = (await d.api("GET", "/content")).data.sources.every((x: any) => x.here);
  if (!here) return;
  ws = (
    await d.api("POST", "/workspaces", {
      name: "Reading",
      path: "core",
      sources: [
        lesson("computer-systems/linked-structures", "Linked Structures"),
        lesson("mathematics-from-scratch/partial-derivatives", "Partial Derivatives"),
        lesson("trentorch/linear-regression-mse-loss", "Mean Squared Error Loss"),
        lesson("oser/lru-cache/linked-list", "A playlist"),
      ],
    })
  ).data.id;
  app = await openApp(d, { width: 1500, height: 900 });
  page = app.page;
  await app.go("/w/" + ws);
  await body().waitFor();
  await settled(700);
});
after(async () => {
  await app?.browser.close();
  await d.stop();
});

test("a lesson opens as a page: title, needs, words, code with its tools, no leftovers", async (t) => {
  if (!here) return t.skip();
  assert.equal(await page.locator(".view.on h1").innerText(), "Linked Structures");
  assert.ok((await body().locator(".needs li").count()) >= 4);
  assert.ok((await body().locator(".tools >> text=Run").count()) >= 4);
  assert.equal(await body().evaluate((e) => /\[object/.test((e as HTMLElement).innerText)), false);
  const wide = await view().evaluate((v) => ({
    over: v.scrollWidth - v.clientWidth,
    measure: Math.max(...[...v.querySelectorAll("article p")].map((p) => p.getBoundingClientRect().width)),
  }));
  assert.ok(wide.over <= 1, "the page never scrolls sideways");
  assert.ok(wide.measure < 640, "lines stay readable");
});
test("the place in a lesson is kept to the line, at another width too", async (t) => {
  if (!here) return t.skip();
  const top = () =>
    view().evaluate((v) => {
      const y = v.getBoundingClientRect().top + 40;
      return [...v.querySelectorAll("article p, article pre, article li")]
        .find((p) => p.getBoundingClientRect().bottom > y)!
        .textContent!.trim()
        .slice(0, 40);
    });
  // It is set once the page has its final height, which takes a slow machine longer.
  const same = async (want: string) => {
    for (const end = Date.now() + 8000 * patience; (await top()) !== want && Date.now() < end;) await settled(100);
    assert.equal(await top(), want);
  };
  await view().evaluate((v) => v.scrollTo(0, 6200));
  await settled(900);
  const was = await top();
  await page.reload();
  await body().waitFor();
  await same(was);
  await page.setViewportSize({ width: 1180, height: 900 });
  await same(was);
  await page.setViewportSize({ width: 1500, height: 900 });
  await settled(600);
  await same(was);
  // Whoever scrolls and closes the window at once comes back to the same line as well.
  await view().evaluate((v) => v.scrollTo(0, 5000));
  const late = await top();
  assert.notEqual(late, was);
  await page.reload();
  await body().waitFor();
  await same(late);
  await view().evaluate((v) => v.scrollTo(0, 0));
  await page.reload();
  await body().waitFor();
  await settled(700);
  assert.equal(await view().evaluate((v) => v.scrollTop), 0, "the top stays the top");
});
test("a link shows what it leads to, opens in place, and Back returns to the line", async (t) => {
  if (!here) return t.skip();
  const a = body().locator("a.ref:not(.needs a)").first();
  await a.scrollIntoViewIfNeeded();
  await settled(500);
  const y = await view().evaluate((v) => v.scrollTop);
  const leads = (await a.getAttribute("data-ref"))!.split("#")[0];
  await a.hover();
  await page.locator(".peek:popover-open .term").waitFor();
  await a.click();
  await page.waitForFunction((r) => document.querySelector(".view.on h1")?.textContent !== r, "Linked Structures");
  await settled(500);
  const now = (await d.api("GET", "/workspaces/" + ws)).data;
  assert.ok(leads);
  await page.keyboard.press("Alt+ArrowLeft");
  await page.waitForFunction(() => document.querySelector(".view.on h1")?.textContent === "Linked Structures");
  await settled(500);
  assert.ok(Math.abs((await view().evaluate((v) => v.scrollTop)) - y) < 60);
  assert.ok(now);
});
test("words you mark are found again, with your note", async (t) => {
  if (!here) return t.skip();
  const p = body().locator("p", { hasText: "The innermost call" }).first();
  await p.scrollIntoViewIfNeeded();
  await settled(200);
  const b = (await p.boundingBox())!;
  await page.mouse.move(b.x + 40, b.y + 12);
  await page.mouse.down();
  await page.mouse.move(b.x + 320, b.y + 12, { steps: 5 });
  await page.mouse.up();
  await page.getByRole("toolbar", { name: "Selected text" }).waitFor();
  await page.keyboard.press("n");
  await page.locator(".sheet.pick textarea").fill("the last call runs first");
  await page.keyboard.press("Control+Enter");
  await settled(300);
  const marks = (await d.api("GET", "/marks/computer-systems/linked-structures")).data.marks;
  assert.equal(marks.length, 1);
  assert.equal(marks[0].note, "the last call runs first");
  assert.match(marks[0].a, /^step-1/);
  await page.reload();
  await body().waitFor();
  await settled(900);
  assert.equal(await page.evaluate(() => (CSS as any).highlights.get("lesson-mark")?.size), 1);
});
test("answers are graded, predictions covered, traces stepped through, figures enlarged", async (t) => {
  if (!here) return t.skip();
  const q = body().locator(".q").first();
  await q.locator("summary").click();
  await q.locator(".grade button", { hasText: "Good" }).click();
  assert.equal(await q.locator('.grade [aria-pressed="true"]').innerText(), "Good");
  const trace = body().locator("ol.trace").first();
  await body().locator(".stepper button", { hasText: "One step" }).first().click();
  assert.equal(await trace.locator("li:visible").count(), 1);
  await body().locator("button", { hasText: "Next step" }).first().click();
  assert.equal(await trace.locator("li:visible").count(), 2);
  await body().locator(".fig img").first().scrollIntoViewIfNeeded();
  await body().locator(".fig img").first().click();
  await page.locator("dialog[open] img").waitFor();
  await page.keyboard.press("Escape");
  await settled(200);
  assert.equal(await page.locator("dialog[open] img").count(), 0);
  await d.api("PATCH", "/prefs", { predict: "always" });
  await page.reload();
  await body().waitFor();
  await settled(600);
  const ask = body().locator(".ask").first();
  await ask.scrollIntoViewIfNeeded();
  await ask.locator("textarea").fill("24");
  await ask.locator("button").click();
  assert.ok(await body().locator(".said").first().isVisible());
  await d.api("PATCH", "/prefs", { predict: "asked" });
});
test("a problem starts with its files, an exercise in its own language", async (t) => {
  if (!here) return t.skip();
  await page.locator("[role=tab]", { hasText: "Mean Squared" }).click();
  await page.locator(".view.on .do button", { hasText: "Start" }).click();
  await page.locator(".view.on .do button", { hasText: "Open your file" }).waitFor();
  assert.match(
    (await d.api("GET", `/workspaces/${ws}/file/practice/linear-regression-mse-loss/solution.py`)).data.text,
    /def mse_loss/,
  );
  assert.equal((await d.api("GET", `/workspaces/${ws}/file/practice/linear-regression-mse-loss/tests.py`)).status, 200);
  // The cursor waits where one writes, and the first letter replaces what stands there.
  await page.keyboard.type("return 1.5");
  const mine = async () =>
    (await d.api("GET", `/workspaces/${ws}/file/practice/linear-regression-mse-loss/solution.py`)).data.text;
  for (let i = 0; i < 40 * patience && !/1\.5/.test(await mine()); i++) await settled(100);
  assert.match(await mine(), /for anything else\.\n    return 1\.5\n$/);
  await page.locator("[role=tab]", { hasText: "playlist" }).click();
  await page.locator(".view.on .do button", { hasText: "Start in C" }).click();
  await page.locator(".view.on .do button", { hasText: "Open your file" }).waitFor();
  assert.match((await d.api("GET", `/workspaces/${ws}/file/projects/lru-cache/linked-list.c`)).data.text, /int main/);
});
test("the blocks of a lesson share one tab, until somebody writes in it", async (t) => {
  if (!here) return t.skip();
  await page.locator("[role=tab]", { hasText: "Linked Structures" }).click();
  await settled(300);
  const tabs = () => page.locator(".ide [role=tablist]:not(.picks) [role=tab]").count();
  /** Where the file in front lies: every block has a folder of its own. */
  const path = () => page.getByRole("navigation", { name: "Where you are" }).first().innerText();
  const runs = body().locator(".code-bar button", { hasText: "Run" });
  const before = await tabs();
  const go = async (n: number) => {
    const was = await path().catch(() => "");
    await runs.nth(n).scrollIntoViewIfNeeded();
    await runs.nth(n).click();
    const end = Date.now() + 8000 * patience;
    while ((await path().catch(() => "")) === was) {
      assert.ok(Date.now() < end, `block ${n + 1} opens`);
      await settled(50);
    }
    await settled(400);
    return tabs();
  };
  const first = await go(0);
  assert.equal(first, before + 1);
  assert.equal(await go(1), first, "the second block has taken the tab of the first");
  await page.locator(".ide .monaco-editor .view-line").first().click();
  await page.keyboard.type("/* mine */ ");
  await settled(300);
  assert.equal(await go(2), first + 1, "what somebody has changed stays");
});
test("finishing a lesson marks it and turns the page", async (t) => {
  if (!here) return t.skip();
  await page.locator("[role=tab]", { hasText: "Linked Structures" }).click();
  await settled(300);
  await view().evaluate((v) => v.scrollTo(0, v.scrollHeight));
  await page.locator(".view.on footer button", { hasText: "Done, go on" }).click();
  await page.waitForFunction(() => /Function Pointers/.test(document.querySelector(".view.on h1")?.textContent ?? ""));
  await settled(500);
  assert.ok((await d.api("GET", "/progress")).data.marks["computer-systems/linked-structures"].read);
  assert.deepEqual(app.errors, []);
});
