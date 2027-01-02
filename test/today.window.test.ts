// A day by its few steps: the front page says which, and one key leads from each to the next, through lessons, labs and questions.
import assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { openApp, startDesk, type Desk } from "./lib/desk.ts";
import { withLabs } from "./lib/labs.ts";
import { homeWith } from "./lib/material.ts";
import { scratch } from "./lib/scratch.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
before(async () => {
  d = await startDesk({
    home: homeWith(withLabs()),
    env: { OCSR_CACHE: scratch("ocsr-today-cache"), OCSR_FETCH: "later" },
  });
  // The first part has been read. With the next lesson comes a lab.
  const marks = Object.fromEntries(
    ["on-and-off", "two-buttons"].map((l) => ["computer-systems/" + l, { opened: true, read: true }]),
  );
  await d.api("PATCH", "/progress", marks);
  await d.api("POST", "/workspaces", { name: "Lamps at home" });
  a = await openApp(d);
  a.page.setDefaultTimeout(8000);
});
after(async () => {
  await a?.browser.close();
  await d?.stop();
});
const steps = () =>
  a.page.evaluate(() =>
    [...document.querySelectorAll('section[aria-label="Today"] li')].map(
      (l) =>
        `${["done", "now"].filter((c) => l.classList.contains(c)).join(" ") || "later"}: ${[...l.querySelectorAll("b, span")].map((x) => x.textContent!.trim()).join(", ")}`,
    ),
  );
const until = async (what: () => Promise<unknown>, want: unknown) => {
  for (let i = 0; i < 80; i++) {
    if (JSON.stringify(await what()) === JSON.stringify(want)) return;
    await a.page.waitForTimeout(100);
  }
  assert.deepEqual(await what(), want);
};
const bar = () => a.page.evaluate(() => document.querySelector("header .today")?.textContent?.trim() ?? null);
const heading = () =>
  a.page.evaluate(
    () =>
      [...document.querySelectorAll<HTMLElement>(".page h1, .say h1")]
        .find((h) => h.checkVisibility({ visibilityProperty: true }))
        ?.textContent?.trim() ?? null,
  );

test("a day goes from the lesson over its lab to three questions, with one key", async () => {
  const { page } = a;
  await until(steps, [
    "now: Lesson 1.1, A Row of Lamps",
    "later: Lab 1A, A Row that Counts",
    "later: Three questions, about A Row of Lamps",
  ]);
  assert.equal(await bar(), null, "nothing is begun yet");
  await page.keyboard.press("Alt+g");
  await until(heading, "A Row of Lamps");
  await until(bar, "0/3");
  // It is read with that, and its lab is opened where the course is worked on, with its files.
  await page.keyboard.press("Alt+g");
  await until(heading, "A Row that Counts");
  await until(bar, "1/3");
  assert.match(page.url(), /#\/w\/lamps$/);
  await page.waitForSelector(".monaco-editor .view-line");

  // Solved, checked and handed in from the keys.
  writeFileSync(join(d.home, "workspaces/lamps/labs/01A/row.py"), 'def row(n):\n    return "*" * n\n');
  await page.waitForFunction(() => document.querySelector(".view-lines")?.textContent?.includes("*"));
  await page.keyboard.press("Alt+t");
  await page.getByText("All 3 pass").waitFor();
  await page.keyboard.press("Alt+y");
  await page.locator("[data-lab-page] .verdict.ok").waitFor();
  assert.match(
    (await page.locator("[data-lab-page] .verdict").textContent()) ?? "",
    /Passed: 3 of 3 open tests and 1 of 1 hidden ones\./,
  );
  await until(bar, "2/3");

  // Its lesson has no questions, so that is said, and the day ends.
  await page.keyboard.press("Alt+g");
  await until(heading, "Nothing to review");
  await page.keyboard.press("Alt+g");
  await until(async () => (await steps()).every((s) => s.startsWith("done")), true);
  await until(bar, null);
  assert.deepEqual(a.errors, []);
});

test("another lesson can follow, and what was left in the middle comes first the next time", async () => {
  await a.page.getByRole("button", { name: "One lesson more" }).click();
  await until(heading, "Letters in a Row");
  await until(bar, "3/6");
  await a.go("#/");
  await until(
    async () => (await steps()).slice(3),
    [
      "now: Lesson 1.2, Letters in a Row",
      "later: Lab 1B, Enough Light",
      "later: Three questions, about Letters in a Row",
    ],
  );
});
