// A course from its first lesson to its last, and practice as a whole, as somebody goes through them with the keys alone.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { openApp, ours, patience, startDesk, type Desk } from "./lib/desk.ts";
import { homeWith } from "./lib/material.ts";
import { scratch } from "./lib/scratch.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
const wrong: string[] = [];
before(async () => {
  // What is found in this material is no business of the other tests, which share what they have indexed.
  d = await startDesk({ home: homeWith(), env: { OCSR_CACHE: scratch("ocsr-cache") } });
  a = await openApp(d);
  a.page.setDefaultTimeout(8000 * patience);
  a.page.on("pageerror", (e) => ours(e) && wrong.push(e.message));
});
after(async () => {
  await a?.browser.close();
  await d?.stop();
});
const marks = async () =>
  (await d.api("GET", "/progress")).data.marks as Record<string, { read?: number; done?: number }>;
const flat = (s: string) => s.replace(/\s+/g, " ").trim();
async function until(what: () => Promise<unknown>, why: string) {
  for (const end = Date.now() + 5000 * patience; !(await what());) {
    if (Date.now() > end) assert.fail(why);
    await a.page.waitForTimeout(50);
  }
}
const press = (k: string) => a.page.keyboard.press(k);
const title = (t: string) => a.page.locator(".page h1", { hasText: new RegExp(`^${t}$`) }).waitFor();
/** What has the keyboard, by its first words. */
const at = () => a.page.evaluate(() => (document.activeElement as HTMLElement).innerText?.replace(/\s+/g, " ") ?? "");
const course = "computer-systems/";

test("the front page has the courses, and the arrows and Alt with a number go through its lines", async () => {
  const p = a.page;
  const mine = p.getByRole("region", { name: "Your courses" });
  await mine.waitFor();
  assert.deepEqual((await mine.locator(".entry").allInnerTexts()).map(flat), [
    "A Garden of Numbers 1 lesson",
    "Lamps 5 lessons",
  ]);
  await p.getByRole("combobox").focus();
  await press("ArrowDown");
  assert.match(await at(), /^A Garden of Numbers/, "out of the field to the first line");
  await press("ArrowDown");
  assert.match(await at(), /^Lamps/);
  await press("ArrowUp");
  await press("ArrowUp");
  assert.equal(await p.evaluate(() => document.activeElement?.localName), "input", "and back into it");
  await press("PageDown");
  assert.match(await at(), /^A Garden of Numbers/, "to the first part of the page");
  await press("PageDown");
  assert.ok(!(await mine.evaluate((e) => e.contains(document.activeElement))), "and on to the next");
  await press("PageUp");
  assert.match(await at(), /^A Garden of Numbers/);
  await press("Alt+2");
  await title("Lamps");
  await p.waitForURL(/#\/route\/computer-systems$/);
});
test("the page of a course says what each part and lesson is about, and Alt+G begins it", async () => {
  const p = a.page;
  assert.match(flat(await p.locator("header .eyebrow:visible").last().innerText()), /Course.*3 parts, 5 lessons/);
  assert.match(flat(await p.locator(".stage").first().innerText()), /^0 ?A Lamp 2 What one lamp can remember\. 0\.1/);
  await p.locator(".stage", { hasText: "On and Off" }).getByText("A lamp that stays on remembers.").waitFor();
  await p.getByRole("button", { name: "Tools", exact: true }).waitFor(); // the station where the rest of it is
  await press("Alt+g");
  await title("On and Off");
  const rail = p.getByRole("navigation", { name: "Outline" });
  assert.match(
    flat(await rail.innerText()),
    /^CO Lamps 0 A Lamp 2 0\.1 On and Off 0\.2 Two Buttons 1 Counting Letters 2 40 Far Away 1$/,
  );
});
test("one goes on lesson by lesson, over the ends of the parts, and what was read stays ticked off", async () => {
  await press("]");
  await title("Two Buttons");
  await press("[");
  await title("On and Off");
  await press("Alt+g");
  await title("Two Buttons");
  await until(async () => (await marks())[course + "on-and-off"]?.read, "Alt+G says that it was read");
  assert.ok(!(await marks())[course + "two-buttons"]?.read, "and what was only passed by is not");
  await press("Alt+g");
  await title("A Row of Lamps");
  assert.equal(await a.page.locator("nav [aria-current=true]").innerText().then(flat), "1.1 A Row of Lamps");
});
test("a lesson leads to its whole course, which opens beside it and goes on there", async () => {
  const p = a.page;
  await p.locator(".tools").getByRole("button", { name: "Lamps", exact: true }).click();
  await title("Lamps");
  assert.match(flat(await p.locator("header .eyebrow:visible").last().innerText()), /2 of 5 lessons read/);
  assert.match(p.url(), /#\/w\//, "in the workspace that is open");
  await p.locator(".head", { hasText: "Far Away" }).click();
  await p.getByRole("button", { name: /^40\.1/ }).click();
  await title("The Last Lamp");
});
test("what is read at a station counts in the course, and is where it goes on", async () => {
  const p = a.page;
  await a.go("/topic/c-programming");
  await p.getByRole("button", { name: /The whole course: Lamps/ }).waitFor();
  await p.locator(".row", { hasText: "Letters in a Row" }).click();
  await title("Letters in a Row");
  assert.match(p.url(), /#\/w\/letters/, "in the workspace of the station");
  await press("Alt+g");
  await title("The Last Lamp");
  await press("Alt+h");
  const line = p.getByRole("region", { name: "Your courses" }).locator(".entry").first();
  await until(
    async () => /^Lamps 40\.1 The Last Lamp 3 of 5$/.test(flat(await line.innerText())),
    "the front page knows",
  );
  await press("Alt+u");
  await p.getByRole("button", { name: "Go on: 40.1" }).waitFor();
  assert.match(flat(await p.locator("li").first().innerText()), /^Lamps .* 3 parts, 5 lessons, 3 read Go on: 40\.1$/);
});
test("a course is found by its name, and by that of a part", async () => {
  const p = a.page;
  for (const [q, found] of [
    ["lamps", "Lamps Course, 5 lessons"],
    ["counting letters", "Counting Letters Lamps, part 1"],
  ]) {
    await press("Control+k");
    await p.keyboard.type(q);
    await p
      .locator("dialog[open] [role=option]", { hasText: found.split(" ")[0] })
      .first()
      .waitFor();
    await until(
      async () => (await p.locator("dialog[open] [role=option]").allInnerTexts()).map(flat).includes(found),
      `${found} is found by “${q}”`,
    );
    await press("Escape");
  }
});
test("practice has a page of its own: found by a word, opened with Enter, and there to go on with", async () => {
  const p = a.page;
  await a.go("/");
  await press("Alt+p");
  await p.locator("h1", { hasText: "Practice" }).waitFor();
  await p.keyboard.type("letters");
  await press("ArrowDown");
  assert.match(await at(), /One book, six programs/i, "the set comes first");
  await press("ArrowDown");
  await press("Enter");
  await p.waitForURL(/#\/w\//);
  await p.locator(".page h1").waitFor();
  const made = flat(await p.locator(".page h1").innerText());
  await press("Alt+Shift+p");
  const begun = p.getByRole("region", { name: "Go on with" });
  await begun.waitFor();
  assert.ok(
    flat(await begun.innerText())
      .toUpperCase()
      .includes(made.toUpperCase()),
    `${made} waits there`,
  );
  // What is ticked off is done, and waits no longer.
  await begun.getByRole("button", { name: "Done: " + made }).click();
  await begun.waitFor({ state: "detached" });
  await p.getByText("You have done 1 of them.").waitFor();
});
test("from anywhere one key leads to something that is not solved", async () => {
  // There is only one thing to solve here, and it is not solved any more.
  const [only] = (await d.api("GET", "/atlas")).data.topics["c-programming"].projects[0].steps;
  await until(async () => (await marks())[only.ref]?.done, "what was ticked off has arrived");
  await d.api("PATCH", "/progress", { [only.ref]: { done: false } });
  await a.go("/courses");
  await until(async () => !(await marks())[only.ref]?.done, "it is open again");
  await press("Alt+Shift+s");
  await title(RegExp.escape(only.title));
});
test("whoever holds Alt sees the keys, until they let go", async () => {
  const p = a.page;
  await a.go("/");
  await p.keyboard.down("Alt");
  const keys = p.locator(".held kbd");
  await keys.first().waitFor();
  const all = await keys.allInnerTexts();
  for (const k of ["H", "M", "U", "P", "R", "B"]) assert.ok(all.includes(k), `${k} is among ${all.join(" ")}`);
  await p.keyboard.up("Alt");
  await keys.first().waitFor({ state: "detached" });
  // A key that is pressed with it at once does what it does, and nothing flickers.
  await press("Alt+m");
  await p.waitForURL(/#\/map/);
  assert.equal(await keys.count(), 0);
});
test("nothing went wrong on the way", () => {
  assert.deepEqual(wrong, []);
  assert.deepEqual(a.errors, []);
});
