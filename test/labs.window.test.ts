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

test("which hidden tests fail is told after a second try with other code, and it is noted", async () => {
  const { page } = a;
  const write = (body: string) =>
    d.api("PUT", `/workspaces/${workspace}/file/labs/01A/row.py`, { text: `def row(n):\n    return ${body}\n` });
  await page.locator("[data-lab-page]").getByRole("button", { name: "Start" }).click();
  await shown(page, page.getByRole("button", { name: "Submit" }));
  const { workspace } = (await d.api("GET", "/lab/state?ref=lab/computer-systems/01A")).data;
  const submit = async () => {
    const before = (await d.api("GET", "/lab/state?ref=lab/computer-systems/01A")).data.attempts.length;
    await page.getByRole("button", { name: "Submit" }).click();
    for (const end = Date.now() + 20_000; Date.now() < end; await new Promise((r) => setTimeout(r, 60))) {
      const s = (await d.api("GET", "/lab/state?ref=lab/computer-systems/01A")).data;
      if (!s.running && s.attempts.length > before) return;
    }
    assert.fail("It never came to an end.");
  };
  const ask = page.getByRole("button", { name: "Show what failed" });
  await write('"***" if n else ""');
  await submit();
  await shown(page, page.getByText("change something and submit once more"));
  assert.equal(await ask.count(), 0);

  await write('"***" if n > 0 else ""');
  await submit();
  await ask.click();
  await shown(page, page.getByRole("listitem").filter({ hasText: "A long row: 40" }));
  assert.equal(await ask.count(), 0);

  await write('"*" * n');
  await submit();
  await shown(page, page.getByText("Solved with a look at the names of hidden tests."));
  assert.equal(await page.getByText("A long row: 40").count(), 0);
  assert.deepEqual(a.errors, []);
});
