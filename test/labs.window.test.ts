// The labs of a course in its outline: each below the lesson that opens it, and the one that is worked on is marked there.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { openApp, shown, startDesk, type Desk } from "./lib/desk.ts";
import { withLabs } from "./lib/labs.ts";
import { homeWith } from "./lib/material.ts";
import { scratch } from "./lib/scratch.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
before(async () => {
  d = await startDesk({
    home: homeWith(withLabs()),
    env: { OCSR_CACHE: scratch("ocsr-labs-window-cache"), OCSR_FETCH: "later" },
  });
  a = await openApp(d);
});
after(async () => {
  await a?.browser.close();
  await d?.stop();
});

test("a lab stands below its lesson in the outline, opens from there, and is marked while it is in front", async () => {
  const { page } = a;
  await a.go("/courses");
  await page.locator("li[data-quick]", { hasText: "Lamps" }).getByRole("button", { name: "Start" }).click();
  const outline = page.getByRole("navigation", { name: "Outline" });
  const rows = outline.getByRole("treeitem");
  await outline.getByRole("treeitem", { name: /Counting Letters/ }).click();
  await shown(page, outline.getByText("A Row that Counts"));
  const said = (await rows.allInnerTexts()).map((x) => x.replace(/\s+/g, " ").trim());
  const lab = said.findIndex((x) => x.startsWith("Lab 1A"));
  assert.match(said[lab], /^Lab 1A A Row that Counts/);
  assert.match(said[lab - 1], /A row of lamps/i, said.join(" | "));

  await rows.nth(lab).click();
  await shown(page, page.getByRole("heading", { level: 1, name: "A Row that Counts" }));
  await shown(page, outline.locator('[aria-current="true"]', { hasText: "Lab 1A" }));
  assert.equal(await outline.locator('[aria-current="true"]').count(), 1);
  assert.deepEqual(a.errors, []);
});
