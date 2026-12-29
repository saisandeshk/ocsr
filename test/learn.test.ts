import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { span } from "../shared/review.ts";
import { openApp, startDesk, type Desk } from "./lib/desk.ts";

const DAY = 86_400_000;
const L = "computer-systems/linked-structures";
let d: Desk;
let here = false;
let ids: string[] = [];
before(async () => {
  d = await startDesk();
  here = (await d.api("GET", "/content")).data.sources.every((x: any) => x.here);
  if (here) ids = (await d.api("GET", "/doc/" + L)).data.questions.map((q: any) => q.id);
});
after(() => d.stop());
const get = async (p: string) => (await d.api("GET", "/review" + p)).data;
const grade = async (id: string, g: number) => (await d.api("POST", "/review/grade", { id, grade: g })).data;

test("intervals read like speech", () => {
  assert.equal(span(60_000), "1 min");
  assert.equal(span(DAY), "1 day");
  assert.equal(span(4.2 * DAY), "4 days");
  assert.equal(span(21 * DAY), "3 weeks");
  assert.equal(span(400 * DAY), "13 months");
});
test("an answer decides when a question comes back, and can be taken back", async (t) => {
  if (!here) return t.skip();
  const good = await grade(ids[0], 3);
  const bad = await grade(ids[1], 1);
  const easy = await grade(ids[2], 4);
  assert.ok(good.due > Date.now() + 1.2 * DAY);
  assert.ok(bad.due <= Date.now() + 2 * DAY);
  assert.ok(easy.due > good.due);
  assert.equal((await get("")).done, 3);
  const marks = (await d.api("GET", "/progress")).data.marks;
  assert.ok(Math.abs(marks[L].due - bad.due) < 5, "the lesson knows when its first review is due");
  assert.equal((await d.api("POST", "/review/undo")).data.id, ids[2]);
  assert.equal((await get("")).done, 2);
  assert.equal((await d.api("POST", "/review/grade", { id: ids[0], grade: 7 })).status, 400);
});
test("a button says the same however often it is pressed, and only the last answer of a day counts", async (t) => {
  if (!here) return t.skip();
  const { id } = (await d.api("POST", "/review/cards", { front: "Two and two?", back: "4", ref: "" })).data;
  const { done } = await get("");
  const { next } = await get("/ask?id=" + encodeURIComponent(id));
  const said: string[] = [];
  for (const g of [4, 4, 4, 1, 4, 2, 3, 4]) said.push((await grade(id, g)).in);
  assert.deepEqual(
    said,
    [4, 4, 4, 1, 4, 2, 3, 4].map((g) => next[g - 1]),
    "as if each were the only one",
  );
  assert.equal((await get("")).done, done + 1);
  assert.deepEqual(await get("/given?id=" + encodeURIComponent(id)), { grade: 4, in: next[3] });
  assert.equal((await d.api("POST", "/review/undo")).data.id, id);
  assert.deepEqual(await get("/given?id=" + encodeURIComponent(id)), {});
  await d.api("DELETE", "/review/cards?id=" + encodeURIComponent(id));
});
test("an answer can be withdrawn, and the coming days say how much they bring", async (t) => {
  if (!here) return t.skip();
  const id = ids[4];
  const { total } = await get("");
  const count = async () => ((await get("/ahead")) as number[]).reduce((a, b) => a + b, 0);
  const n = await count();
  const { in: when } = await grade(id, 1);
  assert.equal(await count(), n + 1, when);
  assert.equal((await get("/ahead")).length, 14);
  await d.api("DELETE", "/review/given?id=" + encodeURIComponent(id));
  assert.equal(await count(), n);
  assert.equal((await get("")).total, total, "what came in with the answer went with it");
  assert.deepEqual(await get("/given?id=" + encodeURIComponent(id)), {});
});
test("reading a lesson brings its questions, from tomorrow and a few a day", async (t) => {
  if (!here) return t.skip();
  await d.api("PATCH", "/progress", { "computer-systems/structures": { read: true } });
  for (let i = 0; i < 40 && (await get("")).total < 5; i++) await new Promise((r) => setTimeout(r, 100));
  const s = await get("");
  assert.ok(s.total > 4);
  assert.equal(s.fresh, 0, "not on the same day");
  assert.equal((await get("/session")).cards.length, 0);
  assert.ok(s.next > Date.now());
});
test("a card of your own is asked with its formulas, and leaves with a file Anki reads", async (t) => {
  if (!here) return t.skip();
  const { id } = (
    await d.api("POST", "/review/cards", { front: "What is $e^{i\\pi}$?", back: "It is **-1**.", ref: L })
  ).data;
  const a = await get("/ask?id=" + encodeURIComponent(id));
  assert.match(a.q, /katex/);
  assert.match(a.a, /<strong>-1<\/strong>/);
  assert.equal(a.title, "Linked Structures");
  assert.equal(a.next.length, 4);
  assert.equal((await get("/session")).cards[0].id, id);
  const file = await get("/export");
  assert.match(file, /^#separator:Tab\n#html:true/);
  assert.match(file, /\\\(e\^\{i\\pi\}\\\)/);
  assert.ok(!file.includes("katex"));
  // Its lesson knows when it is due, and that it is not once the answer was taken back.
  const ref = "computer-systems/structures";
  const mine = (await d.api("POST", "/review/cards", { front: "Six by seven?", back: "42", ref })).data.id;
  const due = async () => (await d.api("GET", "/progress")).data.marks[ref].due ?? null;
  await grade(mine, 3);
  assert.ok((await due()) > Date.now());
  await d.api("POST", "/review/undo");
  assert.equal(await due(), null);
  await d.api("DELETE", "/review/cards?id=" + encodeURIComponent(mine));
});
test("a topic is tested in a few questions from its different corners", async (t) => {
  if (!here) return t.skip();
  const c = (await get("/check/data-structures")).cards;
  assert.ok(c.length >= 4 && c.length <= 6);
  assert.ok(new Set(c.map((x: any) => x.ref)).size >= 4);
  const k = await get("/knowledge/c-programming");
  assert.equal(k.asked, 2);
});
test("the review of a topic has the roadmap's own questions too", async (t) => {
  if (!here) return t.skip();
  const q = (await get("/check/data-structures")).cards.find((x: any) => x.id.startsWith("atlas/"));
  assert.ok(q);
  await d.api("POST", "/review/cards", { id: q.id });
  const mine = (await get("/session?topic=data-structures&more=1")).cards;
  assert.ok(mine.some((x: any) => x.id === q.id));
  assert.equal(mine.find((x: any) => x.id === q.id).topic !== undefined, true);
  assert.ok(!(await get("/session?topic=c-programming&more=1")).cards.some((x: any) => x.id === q.id));
});
test("a session with one hand: Space, a number, and what was missed comes once more", async (t) => {
  if (!here) return t.skip();
  for (const id of ids.slice(3, 5)) await d.api("POST", "/review/cards", { id });
  // Only questions that have a place in the lesson.
  for (const { id } of (await get("/session")).cards)
    if (!ids.includes(id)) await d.api("PATCH", "/review/cards", { id, suspended: true });
  const { browser, page, errors, go } = await openApp(d, { width: 1300, height: 850 });
  try {
    await go("/review");
    await page.locator(".review .q").waitFor();
    const first = await page.locator(".review .q").innerText();
    await page.keyboard.press("Space");
    await page.locator(".grades").waitFor();
    await page.keyboard.press("1");
    await page.waitForFunction((x) => (document.querySelector(".review .q") as HTMLElement)?.innerText !== x, first);
    await page.keyboard.press("u");
    await page.waitForFunction((x) => (document.querySelector(".review .q") as HTMLElement)?.innerText === x, first);
    await page.locator(".grades").waitFor();
    await page.keyboard.press("1");
    await page.waitForFunction((x) => (document.querySelector(".review .q") as HTMLElement)?.innerText !== x, first);
    // Looked up in its lesson, at its very place, also where that lesson was left at another; back, the sitting goes on.
    const at = await page.locator("footer .num").innerText();
    for (const top of [0, null]) {
      await page.keyboard.press("e");
      await page.waitForFunction(() => document.querySelector(".lesson .q")?.closest(".view")!.scrollTop! > 500);
      if (top !== null) await page.locator('.view[role="document"]').evaluate((v) => (v.scrollTop = 0));
      await page.waitForTimeout(400);
      await page.goBack();
      await page.locator(".review .q").waitFor();
      assert.equal(await page.locator("footer .num").innerText(), at);
    }
    for (let i = 0; i < 6 && !(await page.locator("text=Done for now").count()); i++) {
      await page.keyboard.press("Space");
      await page.locator(".grades").waitFor();
      await page.keyboard.press("3");
      await page.waitForTimeout(250);
    }
    await page.locator("text=Done for now").waitFor();
    assert.equal(await page.locator(".hard button").count(), 1);
    // A page's keys leave with it: Enter is the button in front here, not the front page's "Continue".
    await go("/");
    await page.locator(".home .last").waitFor();
    await go("/review");
    await page.locator("text=Nothing to review").waitFor();
    await page.keyboard.press("Enter");
    await page.locator(".home .last").waitFor();
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
});
test("an answer is written by beginning to type it, and Enter shows the right one", async (t) => {
  if (!here) return t.skip();
  for (const { id } of (await get("/session")).cards) await d.api("PATCH", "/review/cards", { id, suspended: true });
  for (const front of ["How far?", "How long?", "How deep?"])
    await d.api("POST", "/review/cards", { front, back: "So much." });
  const was = (await get("")).total;
  const { browser, page, errors, go } = await openApp(d, { width: 1300, height: 850 });
  const q = page.locator(".review .q"),
    field = page.getByRole("textbox", { name: "Your answer" }),
    show = page.getByRole("button", { name: "Show the answer" });
  try {
    await go("/review");
    await q.waitFor();
    assert.match(await show.innerText(), /Space/);
    await page.keyboard.type("how well a key fits");
    assert.equal(await field.inputValue(), "how well a key fits");
    assert.doesNotMatch(await show.innerText(), /Space/, "Space writes a space here");
    await page.keyboard.press("Shift+Enter");
    await page.keyboard.type("2");
    await page.keyboard.press("Enter");
    assert.equal(await page.locator(".review .mine").innerText(), "how well a key fits\n2");
    // Who has written writes on: the next question has the cursor.
    const first = await q.innerText();
    await page.keyboard.press("3");
    await page.waitForFunction((x) => (document.querySelector(".review .q") as HTMLElement)?.innerText !== x, first);
    await page.keyboard.type("such");
    assert.equal(await field.inputValue(), "such");
    // Cards of one's own, too, are counted down in the bar.
    await page.waitForFunction(() => /Review\s*2/.test(document.querySelector("header nav")!.textContent!));
    // Outside the field a letter can be a key. What it does can be taken back.
    await page.keyboard.press("Escape");
    const second = await q.innerText(),
      of = await page.locator("footer .num").innerText();
    await page.keyboard.press("s");
    await page.waitForFunction((x) => (document.querySelector(".review .q") as HTMLElement)?.innerText !== x, second);
    await page.locator(".toast").getByRole("button", { name: "Undo" }).click();
    await page.waitForFunction((x) => (document.querySelector(".review .q") as HTMLElement)?.innerText === x, second);
    assert.equal(await page.locator("footer .num").innerText(), of);
    for (let i = 0; i < 100 && (await get("")).total !== was; i++) await page.waitForTimeout(20);
    assert.equal((await get("")).total, was, "and it is asked again");
    // Clicked, the button does not keep Space for itself; reached with Tab, it does.
    const never = page.getByRole("button", { name: "Do not ask this again" });
    const next = (x: string) =>
      page.waitForFunction((x) => (document.querySelector(".review .q") as HTMLElement)?.innerText !== x, x);
    await never.click();
    await next(second);
    await page.keyboard.press("Space");
    await page.locator(".grades").waitFor();
    await page.locator(".toast").getByRole("button", { name: "Undo" }).last().click();
    await page.waitForFunction((x) => (document.querySelector(".review .q") as HTMLElement)?.innerText === x, second);
    await field.focus();
    while (!(await never.evaluate((b) => b === document.activeElement))) await page.keyboard.press("Tab");
    await page.keyboard.press("Enter");
    await next(second);
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
});
