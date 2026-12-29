// A book that is followed: its chapters as a route, the section that is being read marked on it, and done when one has read on.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { openApp, ours, patience, shown, startDesk, type Desk } from "./lib/desk.ts";
import { makePdf, type Leaf } from "./lib/pdf.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let id = "";
/** A heading, and words below it. */
const leaf = (size: number, text: string): Leaf => ({
  lines: [
    [60, 560, size, text, "F3"],
    ...Array.from({ length: 24 }, (_, n): Leaf["lines"][number] => [
      60,
      530 - n * 18,
      10,
      `Words about it, line ${n + 1}, which nobody has to read.`,
    ]),
  ],
});
before(async () => {
  d = await startDesk();
  a = await openApp(d);
  a.page.setDefaultTimeout(10_000 * patience);
  const pages = [
    leaf(24, "1 Lists"),
    leaf(15, "1.1 Nodes"),
    leaf(15, "1.2 Both ways"),
    leaf(24, "2 Trees"),
    leaf(15, "2.1 Roots"),
    leaf(15, "2.2 Leaves"),
    leaf(24, "3 Graphs"),
    leaf(15, "3.1 Edges"),
  ];
  const r = await fetch(`${d.base}/api/library?name=${encodeURIComponent("Shapes of Data.pdf")}`, {
    method: "POST",
    headers: { Authorization: "Bearer " + d.key },
    body: new Uint8Array(makePdf(pages, { title: "Shapes of Data" })),
  });
  id = (await r.json()).id;
  for (let i = 0; i < 100 && !(await d.api("GET", "/library/" + id)).data.read; i++) await a.page.waitForTimeout(100);
});
after(async () => {
  await a.browser.close();
  await d.stop();
});
const rail = (name: string) => a.page.locator("nav, aside").locator("button", { hasText: name }).first();
const marks = async () =>
  Object.entries((await d.api("GET", "/progress")).data.marks ?? {}) as [string, { read?: number }][];
const read = async () =>
  (await marks()).filter(([k, m]) => k.startsWith(id + "@") && !k.endsWith("@all") && m.read).length;

test("a book shows its chapters, and is followed", async () => {
  await a.go("/library");
  await a.page.locator(".title", { hasText: "Shapes of Data" }).first().click({ button: "right" });
  await a.page.getByRole("menuitem", { name: "Follow it, chapter by chapter" }).click();
  await shown(a.page, a.page.getByText("5 sections, in 3 stages"));
  await a.page.getByRole("button", { name: /^Follow it/ }).click();
  await a.page.waitForFunction(() => /^#\/w\//.test(location.hash));
  await shown(a.page, a.page.getByRole("button", { name: /Start.*Nodes/ }));
});
test("a section opens where it begins, and is done when one has read on from it", async () => {
  await a.page.getByRole("button", { name: /Start.*Nodes/ }).click();
  const strip = (text: string) => a.page.getByText(text, { exact: true }).first();
  await shown(a.page, strip("1 Lists, 1 of 2"));
  // The way of a hand: over the page, with the wheel.
  await a.page.mouse.move(400, 500);
  const on = async (pages: number) => {
    const high = await a.page
      .locator("canvas")
      .first()
      .evaluate((e) => e.getBoundingClientRect().height);
    await a.page.mouse.wheel(0, high * pages);
    await a.page.waitForTimeout(1200);
  };
  // To turn the pages at once is not to read them.
  await on(2);
  await shown(a.page, strip("1 Lists, 2 of 2"));
  assert.equal(await read(), 0);
  await on(-2);
  await shown(a.page, strip("1 Lists, 1 of 2"));
  await a.page.waitForTimeout(13_000);
  await on(1);
  await on(1);
  for (let i = 0; i < 50 && !(await read()); i++) await a.page.waitForTimeout(100);
  assert.equal(await read(), 1);
  await shown(a.page, strip("1 Lists, 2 of 2"));
});
test("whoever follows a book already is led to its route", async () => {
  await a.go("/follow?book=" + id);
  await shown(a.page, a.page.getByText("You follow this book already"));
  await a.page.getByRole("button", { name: "Open the route" }).click();
  await shown(a.page, rail("Trees"));
  assert.deepEqual(a.errors.filter(ours), []);
});
