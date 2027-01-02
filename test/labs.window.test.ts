// Labs in the window: below their lessons in the outline, begun and gone on with from every door, and judged.
import assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
import { join } from "node:path";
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
    const seen = (e: Element) => e.checkVisibility({ visibilityProperty: true }) && e.getClientRects().length > 0;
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

/** The workspace of the course, and a file in it. */
const w = "lamps";
const put = (f: string, text: string) => d.api("PUT", `/workspaces/${w}/file/${f}`, { text });
const begin = () =>
  a.page
    .locator("[data-lab-page]")
    .getByRole("button", { name: /^(Start|Go on with it)$/ })
    .click();
/** In the palette, as one looks for it. */
const seek = async (title: string) => {
  await a.page.keyboard.press("Control+k");
  await a.page.getByRole("combobox").last().fill(title);
  await a.page
    .getByRole("option", { name: /^Lab 1/ })
    .first()
    .click();
};

test("from every door, and whatever is open there, a lab comes with its page and a file that is written in it", async () => {
  const { page } = a;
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

  // A report is there to be written, and not to be read.
  await seek("Lab 1E");
  await begin();
  await stands("01E", "report.md", "Start");
  await page.locator(".cm-focused, .monaco-editor.focused").waitFor();
  await page.getByRole("tab", { name: "notes.md" }).click();
  await page.locator(".monaco-editor .view-line", { hasText: "# Notes" }).waitFor();
  await page.getByRole("tab", { name: "report.md" }).click();
  await stands("01E", "report.md", "its tab");

  // Going back to the page of another lab in its tab leaves the editor as it is, and the page has a way to its files.
  const its = page.locator("[data-lab-page]").getByRole("button", { name: "Go to its files" });
  assert.equal(await its.count(), 0);
  await page.getByRole("button", { name: "Back to where you were" }).click();
  await stands("01C", "report.md", "back in the tab of the pages");
  await its.click();
  await stands("01C", "test_own.py", "the way to its files");
  await its.waitFor({ state: "detached" });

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

test("Check is about the lab of the file in front, or else of the page, says which, and leads to the line", async () => {
  const { page } = a;
  const label = page.locator('[role="tabpanel"]:not([hidden]) .which');
  const panel = page.locator('[role="tabpanel"]:not([hidden]) [role="status"]').first();
  const says = async (lab: string, what: string | RegExp) => {
    await shown(page, label.filter({ hasText: new RegExp(`^${lab}$`) }));
    await shown(page, panel.filter({ hasText: what }));
  };
  const check = page.locator("[data-lab-page]").getByRole("button", { name: /^Check/ });
  const row = page.locator("[data-lab-page] dl");
  const file = async (name: string) => {
    await page.keyboard.press("Control+p");
    await page.getByRole("combobox").last().fill(name);
    await page.getByRole("option", { name }).first().click();
    await page.getByRole("tab", { name, selected: true }).waitFor();
  };
  await put("labs/01A/row.py", "def one():\n    return '*'\n\n\ndef row(n):\n    return one()\n");
  await seek("Lab 1A");
  await stands("01A", "row.py", "the palette");

  // With a file of one's own in front, both the keys and the button mean the lab beside it.
  await file("mine.py");
  await page.keyboard.press("Alt+t");
  await says("Lab 1A", "1 of 3 pass");
  await shown(page, row.filter({ hasText: /Open tests\s*1\s*of 3/ }));
  // No line of it has failed: the answer comes from the function that was asked.
  await page.getByRole("button", { name: "row.py:5" }).click();
  await stands("01A", "row.py", "a failing test");
  await shown(page, page.getByRole("button", { name: "5:1", exact: true }));
  await page.getByRole("button", { name: /^The test, test_row.py:7/ }).click();
  await page.getByRole("tab", { name: "test_row.py", selected: true }).waitFor();
  await says("Lab 1A", "1 of 3 pass");

  // Another lab's page beside that file: its button is about it, and the keys are about the file.
  await seek("Lab 1D");
  await stands("01D", "lamps.sql", "the palette");
  await page.keyboard.press("Alt+t");
  await says("Lab 1D", "0 of 1 pass");
  await shown(page, page.locator(".ways").getByRole("button", { name: "lamps.sql" }));
  await file("row.py");
  await says("Lab 1A", "1 of 3 pass");
  assert.doesNotMatch(await check.innerText(), /Alt/, "the keys are not about this lab now");
  await put("labs/01D/lamps.sql", "select sum(lit) from lamps;\n");
  await shown(page, row.filter({ hasText: /Open tests\s*Not tried yet/ }));
  await check.click();
  await says("Lab 1D", "All 1 passes");
  await shown(page, row.filter({ hasText: /Open tests\s*1\s*of 1/ }));
  await page.keyboard.press("Alt+t");
  await says("Lab 1A", "1 of 3 pass");

  // A test of one's own in a lab is run by itself.
  await put(
    "labs/01C/regression_tests/test_own.py",
    "from switch import on\n\n\ndef test_one():\n    assert on('on')\n",
  );
  await file("test_own.py");
  await page.keyboard.press("Alt+t");
  await shown(page, panel.filter({ hasText: "0 of 1 pass" }));
  assert.equal(await label.count(), 0);

  // After a while: what was said is still there, and that a file is another one by now.
  await page.goto("about:blank");
  await put("labs/01A/row.py", "def row(n):\n    return '*' * n\n");
  await page.goto(`${d.base}/#/w/${w}`);
  await page.getByRole("tab", { name: "Tests" }).waitFor();
  await seek("Lab 1A");
  await page.getByRole("tab", { name: "Tests" }).click();
  await says("Lab 1A", "1 of 3 passed before your last change");
  await page.locator(".test.bad").first().waitFor();
  // Handed in since, the newer answer counts, and what failed before is gone.
  await page.keyboard.press("Alt+y");
  await says("Lab 1A", "All 3 passed when you submitted it");
  assert.equal(await page.locator(".test").count(), 0);
  assert.deepEqual(a.errors, []);
});

test("what is missing for a pass stands in the page from the beginning, with a way to it, and then why it is no pass", async () => {
  const { page } = a;
  const lab = page.locator("[data-lab-page]");
  const row = (words: RegExp) => shown(page, lab.locator("dl").filter({ hasText: words }));
  const says = (words: string | RegExp) => shown(page, lab.getByRole("status").filter({ hasText: words }));
  const submit = async () => {
    await lab.getByRole("button", { name: /^Submit/ }).click();
    await lab.locator(".now").waitFor();
  };
  await d.api("POST", `/workspaces/${w}/files`, { do: "delete", path: "labs/01C/regression_tests/test_own.py" });
  await put(
    "labs/01C/switch.py",
    "def on(lamp):\n    return lamp == 'on'\n\n\ndef turn(lamp):\n    return 'off' if on(lamp) else 'on'\n",
  );
  await seek("Lab 1C");
  await stands("01C", "switch.py", "the palette");
  await row(/Your own tests\s*0\s*of 2/);
  await lab.getByRole("button", { name: /^Check/ }).click();
  await page.getByRole("button", { name: /Write tests of your own: 2 have to count/ }).waitFor();
  await lab.getByRole("button", { name: "Write them" }).click();
  await stands("01C", "test_mine.py", "the way to one's own tests");
  await page.keyboard.type("from switch import on, turn\n\n\ndef test_dark():\nassert not on('off')");
  // It is counted while it is written.
  await row(/Your own tests\s*1 written, 2 have to count/);

  await submit();
  await says(/What is missing are tests of your own: 2 are needed .* and none does yet/);
  await says("test_dark passes on the original too");
  await row(/Your own tests\s*0\s*of 2, 1 written/);
  await put(
    "labs/01C/regression_tests/test_mine.py",
    "from switch import on, turn\n\n\ndef test_bright():\n    assert on('on')\n\n\ndef test_turn():\n    assert turn('off') == 'on'\n",
  );
  await submit();
  await says("Passed: 1 of 1 open tests and 1 of 1 hidden ones, and 2 of your own.");

  // What its program said is open where the desk does not know it all.
  await put("labs/01B/solution.py", "raise\n");
  await seek("Lab 1B");
  await stands("01B", "solution.py", "the palette");
  await submit();
  await says("Training failed with ValueError: no lamp.");
  await shown(page, lab.locator("pre", { hasText: "error: fit failed" }));
  await row(/Score on open data\s*No score,\s*has to be at least 0\.5/);
  await put("labs/01B/solution.py", "light = 'bright'\n");
  await submit();
  await says("It keeps to its budgets and is saved.");
  assert.equal(await lab.locator("pre").isVisible(), false);

  await seek("Lab 1E");
  await stands("01E", "report.md", "the palette");
  await row(/Your own scores\s*0\s*of 4 points, 3 asked for/);
  await lab.getByRole("button", { name: /^Grade it/ }).click();
  await says("a title: report.md begins with no title");
  await lab.getByRole("button", { name: "Go to them" }).click();
  await stands("01E", "scores.toml", "the way to one's own scores");
  // The file that was taken away above had a tab.
  assert.deepEqual(
    a.errors.filter((x) => !x.includes("test_own.py")),
    [],
  );
});

test("in a narrow window, and as the first thing in it, a lab comes with its page, its file and its tests", async () => {
  const page = await a.context.newPage();
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.setViewportSize({ width: 1000, height: 820 });
  await page.goto(d.base + "/#/");
  await page.keyboard.press("Control+k");
  await page.getByRole("combobox").last().fill("Lab 1A");
  await page
    .getByRole("option", { name: /^Lab 1A/ })
    .first()
    .click();
  await shown(page, page.getByRole("heading", { level: 1, name: "A Row that Counts" }));
  await shown(page, page.getByRole("tab", { name: "row.py" }));
  await page.keyboard.press("Alt+t");
  await shown(page, page.getByRole("tabpanel").getByText("Three lamps"));
  assert.deepEqual(errors, []);
  await page.close();
});

test("without the Python of its course a lab cannot be begun, and its page comes all the same and has the way to one", async () => {
  const m = withLabs();
  const code = join(m.courses.path, "courses/computer-systems/code");
  writeFileSync(join(code, "uv.lock"), "");
  writeFileSync(join(code, "runner.toml"), 'python = "~/.cache/nowhere/venv/bin/python"\n');
  const e = await startDesk({ home: homeWith(m), env: { OCSR_FETCH: "later" } });
  const b = await openApp(e);
  try {
    const { page } = b;
    await page.keyboard.press("Control+k");
    await page.getByRole("combobox").last().fill("Lab 1A");
    await page
      .getByRole("option", { name: /^Lab 1A/ })
      .first()
      .click();
    const way = page.getByRole("button", { name: "Write the command that gets it" });
    await shown(page, way);
    await way.click();
    await shown(page, page.locator(".shell:not([hidden]) .xterm-screen"));
  } finally {
    await b.browser.close();
    await e.stop();
  }
});
