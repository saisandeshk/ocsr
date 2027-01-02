// Labs in the window: below their lessons in the outline, begun and gone on with from every door, and judged.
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
  a.page.setDefaultTimeout(8000);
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

/** What is in front: the lab on the left, and on the right the file in the editor that has the keyboard, of all that are open there. */
const front = () =>
  a.page.evaluate(() => {
    const seen = (e: Element) => e.checkVisibility() && e.getClientRects().length > 0;
    const page = [...document.querySelectorAll("[data-lab-page]")].find(seen)?.getAttribute("data-lab-page");
    const bars = [...document.querySelectorAll('[role="tablist"][aria-label="Open files"]')].filter(seen);
    const bar = bars.find((b) => !b.closest(".dim")) ?? bars[0];
    const text = (e?: Element | null) => e?.querySelector(".cut")?.textContent?.trim() ?? "";
    return {
      lab: page?.split("/").pop(),
      file: text(bar?.querySelector('[aria-selected="true"]')),
      open: bars.map((b) => [...b.querySelectorAll('[role="tab"]')].map(text)),
    };
  });
/** Waits until a lab and its file are in front, and stay there. */
async function stands(lab: string, file: string, from: string) {
  let now = await front();
  for (const end = Date.now() + 10_000; Date.now() < end; now = await front()) {
    if (now.lab === lab && now.file === file) {
      await a.page.waitForTimeout(250);
      const then = await front();
      assert.deepEqual([then.lab, then.file], [lab, file], `${from}: it did not stay`);
      return then.open;
    }
    await a.page.waitForTimeout(40);
  }
  assert.fail(`${from}: ${JSON.stringify(now)} instead of ${lab} with ${file}`);
}

test("from every door, and whatever is open there, a lab comes with its page and a file that is written in it", async () => {
  const { page } = a;
  const w = (await d.api("GET", "/lab/state?ref=lab/computer-systems/01A")).data.workspace as string;
  const put = (f: string, text: string) => d.api("PUT", `/workspaces/${w}/file/${f}`, { text });
  const begin = () =>
    page
      .locator("[data-lab-page]")
      .getByRole("button", { name: /^(Start|Go on with it)$/ })
      .click();
  /** In the palette, as one looks for it. */
  const seek = async (title: string) => {
    await page.keyboard.press("Control+k");
    await page.getByRole("combobox").last().fill(title);
    await page
      .getByRole("option", { name: /^Lab 1/ })
      .first()
      .click();
  };
  const practice = async (title: string) => {
    await a.go("/practice");
    await page.getByPlaceholder("A word, a station or the name of a problem").fill(title);
    await page.locator("main").getByRole("button", { name: title }).first().click();
  };
  await put("mine.py", "print(1)\n");

  // A second lab, in a workspace where the first is open, and a note of one's own beside it.
  await a.go("/w/" + w);
  await stands("01A", "row.py", "as it was left");
  await page.evaluate(() => (location.hash = "#/"));
  await practice("Enough Light");
  let open = await stands("01B", "solution.py", "Practice, and Start");
  assert.ok(open[0].includes("row.py"), "what was open stays");

  await seek("A Row that Counts");
  await stands("01A", "row.py", "the palette");
  // Its file was closed, and another one is in front in two editors beside each other.
  await page.getByRole("tab", { name: "row.py" }).press("Delete");
  await page.keyboard.press("Control+Backslash");
  assert.equal((await front()).open.length, 2);
  await practice("A Row that Counts");
  open = await stands("01A", "row.py", "Practice, with two editors");
  assert.equal(open.length, 2);
  await page.reload();
  await stands("01A", "row.py", "the window opened anew");

  // One that was not begun yet shows its page, and begins with its button: beside a file that only was looked at, and one that is pinned.
  await page.goto("about:blank");
  await d.api("PATCH", "/workspaces/" + w, {
    ide: { groups: [{ tabs: ["mine.py"], pinned: ["mine.py"], active: "mine.py" }] },
  });
  await page.goto(`${d.base}/#/w/${w}`);
  await page.getByRole("tab", { name: "mine.py" }).waitFor();
  await seek("Lab 1D");
  await begin();
  open = await stands("01D", "lamps.sql", "Start, beside a pinned file");
  assert.ok(open[0].includes("mine.py"));
  const line = () => page.locator(".monaco-editor.focused, .cm-focused").count();
  assert.ok(await line(), "one can write at once");

  // From the workspace of something else, where its page alone would be of no use.
  const { data: other } = await d.api("POST", "/workspaces", { name: "Something else" });
  await a.go("/w/" + other.id);
  await seek("Lab 1B");
  await stands("01B", "solution.py", "another workspace");
  // Back in the same one by way of the front page, for another lab.
  await a.go("/");
  await practice("Count the Lamps");
  await stands("01D", "lamps.sql", "the front page");

  // What was written in last is where one goes on.
  await seek("Lab 1C");
  await begin();
  await stands("01C", "switch.py", "Start");
  await put("labs/01C/regression_tests/test_own.py", "def test_one():\n    pass\n");
  await seek("Lab 1B");
  await stands("01B", "solution.py", "the palette");
  await seek("Lab 1C");
  await stands("01C", "test_own.py", "the palette, for the file written in last");

  // A second window on the same workspace goes its own way.
  const second = await a.context.newPage();
  await second.goto(`${d.base}/#/w/${w}`);
  await second.locator("[data-lab-page]").first().waitFor();
  await seek("Lab 1A");
  await stands("01A", "row.py", "with a second window");
  await second.close();

  await page.getByRole("button", { name: "Next, Lab 1B: Enough Light" }).click();
  await stands("01B", "solution.py", "Next, at the end of a lab");
  assert.deepEqual(a.errors, []);
});
