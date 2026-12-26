// A Markdown file reads like a page, and changes with its text; its links lead into the workspace, its commands to a terminal.
import assert from "node:assert/strict";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { type Desk, openApp, patience, startDesk } from "./lib/desk.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let ws = "";
const at = (p: string) => join(d.home, "workspaces", ws, p);
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="320" height="90"><rect width="320" height="90" fill="none" stroke="black"/></svg>`;
const readme = `---
title: Lab
---
# Lab 1

Read [the header](alloc.h#L2), then [the hints](#hints-and-rules). <a href="javascript:window.ran = 1" id="bad">x</a>

> [!NOTE]
> It builds with \`make\`.

\`\`\`bash
echo one > made.txt
echo two >> made.txt
\`\`\`

${"A line of the text.\n\n".repeat(40)}
## Hints and rules

![A drawing](img/box.svg) <img src="x" onerror="window.ran = 2"><style>body { display: none }</style>
`;
before(async () => {
  d = await startDesk();
  ws = (await d.api("POST", "/workspaces", { name: "Pages" })).data.id;
  mkdirSync(at("lab/img"), { recursive: true });
  writeFileSync(at("lab/README.md"), readme);
  writeFileSync(at("lab/alloc.h"), "#pragma once\nvoid *mm_malloc(unsigned long);\n");
  writeFileSync(at("lab/img/box.svg"), svg);
  a = await openApp(d);
  await a.go("#/w/" + ws);
});
after(async () => {
  await a.browser.close();
  await d.stop();
});
const page = () => a.page.locator(".room[role=document]");
const file = async (name: string) => {
  if (!(await a.page.getByRole("treeitem").count())) await a.page.keyboard.press("Control+b");
  await a.page.getByRole("treeitem", { name }).first().click();
};

test("a README reads like a page, and what a stranger put in it does nothing", async () => {
  await file("README.md");
  await page().getByRole("heading", { name: "Lab 1" }).waitFor();
  assert.equal(await page().getByText("title: Lab").count(), 0, "what is for the site stays away");
  assert.equal(await page().locator("blockquote[data-box=note] > p").first().innerText(), "Note");
  const picture = page().locator("img").first();
  await a.page.waitForFunction((i) => (i as HTMLImageElement).naturalWidth === 320, await picture.elementHandle());
  await page().locator("#bad").click();
  assert.equal(await a.page.evaluate(() => (window as any).ran), undefined);
  assert.ok(await page().isVisible());
});

test("its links lead to headings, and to files of the workspace at their line", async () => {
  await page().getByText("the hints").click();
  await a.page.waitForFunction(() => {
    const [h, box] = ["[data-slug=hints-and-rules]", ".room[role=document]"].map((x) =>
      document.querySelector(x)!.getBoundingClientRect(),
    );
    return h.top > box.top && h.bottom < box.bottom;
  });
  await page().getByText("the header").click();
  await a.page.locator(".view-lines", { hasText: "mm_malloc" }).waitFor();
  await a.page.getByText("2:1", { exact: true }).waitFor(); // the status bar
});

test("one key leads to its text and back; beside the text, the page follows what is typed", async () => {
  await file("README.md");
  await page().waitFor();
  await a.page.keyboard.press("Control+Shift+V");
  await a.page.locator(".view-lines", { hasText: "# Lab 1" }).waitFor();
  await page().waitFor({ state: "detached" });
  await a.page.getByRole("button", { name: "Page", exact: true }).click({ modifiers: ["Control"] });
  await page().waitFor();
  await a.page.locator(".view-lines", { hasText: "# Lab 1" }).click();
  await a.page.keyboard.press("Control+Home");
  for (let i = 0; i < 3; i++) await a.page.keyboard.press("ArrowDown");
  await a.page.keyboard.press("End");
  await a.page.keyboard.type(" and its sequel");
  await page().getByRole("heading", { name: "Lab 1 and its sequel" }).waitFor();
});

test("a file that was turned to its text is a text again tomorrow", async () => {
  await a.page.keyboard.press("Control+s");
  await a.page.waitForTimeout(700 * patience);
  await a.page.reload();
  // The text on one side and the page on the other, as they were left.
  await a.page.locator(".view-lines", { hasText: "sequel" }).waitFor();
  await page().getByRole("heading", { name: "Lab 1 and its sequel" }).waitFor();
});

test("commands in it go to a terminal, all of them, and wait there for Enter", async () => {
  const sent: string[] = [];
  a.page.on("websocket", (w) => w.on("framesent", (f) => sent.push(String(f.payload))));
  await a.page.reload(); // the line is there from the start
  await page().first().locator("pre").first().hover();
  await a.page.getByRole("button", { name: "Into a terminal" }).first().click();
  const until = async (f: () => boolean) => {
    for (const end = Date.now() + 8000 * patience; !f() && Date.now() < end;) await a.page.waitForTimeout(40);
    return f();
  };
  assert.ok(await until(() => sent.some((x) => x.includes("echo two"))), "it was typed");
  await a.page.waitForTimeout(400);
  assert.ok(!existsSync(at("lab/made.txt")), "nothing has run");
  await a.page.keyboard.press("Enter");
  assert.ok(
    await until(() => existsSync(at("lab/made.txt")) && /one\ntwo/.test(readFileSync(at("lab/made.txt"), "utf8"))),
    "both, in the folder of the file",
  );
  assert.deepEqual(
    a.errors.filter((e) => !/lab\/x\?raw/.test(e)), // the picture that was never there
    [],
  );
});

test("an empty Markdown file is there to be written", async () => {
  writeFileSync(at("plan.md"), "");
  await file("plan.md");
  // The cursor is in it, and nowhere else.
  await a.page.waitForFunction(
    () => document.activeElement?.closest(".monaco-editor")?.querySelector(".view-lines")?.textContent?.trim() === "",
  );
  await a.page.keyboard.type("# Plan");
  await a.page.locator(".view-lines", { hasText: "# Plan" }).waitFor();
});
