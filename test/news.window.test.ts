// What is new is said once on the front page, to whoever knew the desk before, and each thing can be tried.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { openApp, ours, patience, shown, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
before(async () => {
  d = await startDesk();
  a = await openApp(d);
  a.page.setDefaultTimeout(10_000 * patience);
});
after(async () => {
  await a.browser.close();
  await d.stop();
});
const line = () => a.page.locator(".home .entry", { hasText: "New here:" });

test("whoever comes for the first time is not told what is new", async () => {
  await a.go("/");
  await shown(a.page, a.page.getByText("What are you learning?"));
  for (let i = 0; i < 50 && !(await d.api("GET", "/prefs")).data.news; i++) await a.page.waitForTimeout(100);
  assert.ok((await d.api("GET", "/prefs")).data.news);
  assert.equal(await line().count(), 0);
});
test("whoever was here before hears of it once, and can try it at once", async () => {
  await d.api("POST", "/workspaces", { name: "From before" });
  await d.api("PATCH", "/prefs", { news: "2026-01-01" });
  await a.page.reload();
  await shown(a.page, line());
  for (const [width, height] of [
    [1366, 768],
    [1920, 1080],
    [1536, 864],
  ]) {
    await a.page.setViewportSize({ width, height });
    const [has, needs] = await line()
      .locator(".cut")
      .evaluate((e) => [e.clientWidth, e.scrollWidth]);
    assert.ok(needs <= has, `${width} wide, the line needs ${needs} and has ${has}`);
  }
  await line().click();
  await shown(a.page, a.page.getByRole("heading", { level: 1, name: "What is new" }));
  await a.page
    .locator("li", { hasText: "Every line says what it made" })
    .getByRole("button", { name: "Open a small network" })
    .click();
  await shown(a.page, a.page.locator(".view-line", { hasText: "class Attention" }));
  assert.equal(await a.page.title(), "A small network");
  await a.go("/");
  await shown(a.page, a.page.locator(".home .last", { hasText: "A small network" }));
  assert.equal(await line().count(), 0);
  // The second time it is the same one again.
  await a.go("/new");
  await a.page.getByRole("button", { name: "Open a small network" }).first().click();
  await shown(a.page, a.page.locator(".view-line", { hasText: "class Attention" }));
  assert.equal((await d.api("GET", "/workspaces")).data.length, 2);
  assert.deepEqual(a.errors.filter(ours), []);
});
