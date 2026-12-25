// A package that is not here, as somebody meets it who writes a program: the wavy line, the click that brings it, and the lists
// after it, in a real browser and in two windows at once. Nothing is fetched (test/lib/packages.ts).
import assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import type { Page } from "playwright-core";
import { openApp, patience, shown, startDesk, type Desk } from "./lib/desk.ts";
import { here, packaged } from "./lib/packages.ts";

let d: Desk;
let world: Awaited<ReturnType<typeof packaged>>;
let app: Awaited<ReturnType<typeof openApp>>;
let page: Page;
before(async () => {
  world = await packaged();
  d = await startDesk({ env: world.env });
  app = await openApp(d);
  page = app.page;
});
after(async () => {
  await app.browser.close();
  await d.stop();
  world.stop();
});

/** A workspace with one file, open in the window. */
async function write(path: string, text: string) {
  const { id } = (await d.api("POST", "/workspaces", { name: path })).data;
  const { dir } = (await d.api("GET", "/workspaces/" + id)).data;
  writeFileSync(join(dir, path), text);
  await d.api("PATCH", "/workspaces/" + id, { view: "code", ide: { tabs: [path], active: path } });
  await app.go("/w/" + id);
  // The workspace before it stays until this one is here, and its Run would be pressed.
  await shown(page, page.locator(".view-line", { hasText: text.split("\n")[0] }).first());
  return id as string;
}
/** The text of a file is like this, by what is saved: in the window the names of parameters stand between the letters. */
async function stands(id: string, path: string, like: RegExp) {
  let text = "";
  for (let i = 0; i < 100 * patience && !like.test(text); i++) {
    text = (await d.api("GET", `/workspaces/${id}/file/${path}`)).data.text;
    await new Promise((r) => setTimeout(r, 100));
  }
  assert.match(text, like);
}
const wave = ".squiggly-error";
const none = (p: Page) => p.waitForFunction((w) => !document.querySelector(w), wave, { timeout: 15_000 * patience });
const row = (text: string) => page.locator(".suggest-widget.visible .monaco-list-row", { hasText: text }).first();

test("a package is brought by a click on its name, for every window that shows the file", async (t) => {
  if (!here("typescript")) return t.skip("the server for TypeScript is not here");
  const id = await write("a.js", 'const _ = require("lodash");\n\n');
  await shown(page, page.locator(wave).first());
  const other = await app.context.newPage();
  await other.goto(`${d.base}/#/w/${id}`);
  await shown(other, other.locator(wave).first());
  await page.bringToFront();

  await page.locator(".view-line span span", { hasText: "lodash" }).last().click();
  await page.keyboard.press("Control+.");
  const fix = page.locator(".action-widget .monaco-list-row", { hasText: "Install lodash" }).first();
  await shown(page, fix);
  await fix.click();
  await page.waitForFunction(() => (window as any).messages.some((m: string) => /^lodash is here/.test(m)));
  await none(page);
  await none(other);
  await other.close();

  await page.locator(".view-line").first().click();
  await page.keyboard.press("Control+End");
  await page.keyboard.type("_.chu", { delay: 20 });
  await shown(page, row("chunk"));
  assert.deepEqual(app.errors, []);
});

test("what a run missed is no longer said once the editor has brought it", async (t) => {
  if (!here("rust-analyzer") || !here("rust")) return t.skip("Rust is not here");
  await write("a.rs", 'use colored::Colorize;\n\nfn main() {\n    println!("{}", "a".red());\n}\n');
  await page.getByRole("button", { name: /^Run/ }).first().click();
  const offer = page.getByRole("button", { name: "Install it and run again" });
  await shown(page, offer);
  await shown(page, page.locator(wave).first());
  await page.locator(".view-line span span", { hasText: "colored" }).first().click();
  await page.keyboard.press("Control+.");
  const fix = page.locator(".action-widget .monaco-list-row", { hasText: "Install colored" }).first();
  await shown(page, fix);
  await fix.click();
  await page.waitForFunction(() => (window as any).messages.some((m: string) => /^colored is here/.test(m)));
  await none(page);
  assert.equal(await offer.count(), 0, "the output does not ask for it either");
  assert.deepEqual(app.errors, []);
});

test("Run that is pressed the moment a program is seen runs it", async () => {
  for (const n of [1, 2, 3, 4]) {
    await page.evaluate((n) => {
      const seen = new MutationObserver(() => {
        const button = [...document.querySelectorAll("button")].find((b) => b.textContent!.trim() === "Run");
        if (!button || !document.querySelector(".view-lines")?.textContent!.includes(`program${n}`)) return;
        seen.disconnect();
        button.click();
      });
      seen.observe(document.body, { subtree: true, childList: true, characterData: true });
    }, n);
    const id = await write(`${n}.js`, `// program${n}\nconsole.log(1);\n`);
    let ran = 0;
    for (let i = 0; i < 50 * patience && ran !== 200; i++) {
      ran = (await d.api("GET", `/run/${id}/output`)).status;
      await new Promise((r) => setTimeout(r, 40));
    }
    assert.equal(ran, 200, `lost at the ${n}. time`);
  }
  assert.deepEqual(app.errors, []);
});

test("what a call has to be given is offered while its places are filled in", async (t) => {
  if (!here("clangd")) return t.skip("clangd is not here");
  const id = await write("a.c", "#include <string.h>\n\nvoid f(char *target, const char *origin)\n{\n    \n}\n");
  await page.locator(".view-line", { hasText: "{" }).click();
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("End");
  await page.keyboard.type("memcp", { delay: 20 });
  await shown(page, row("memcpy"));
  await page.keyboard.press("Tab");
  await shown(page, page.locator(".parameter-hints-widget.visible"));
  await page.keyboard.type("targ", { delay: 20 });
  await shown(page, row("target"));
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  await page.keyboard.type("orig", { delay: 20 });
  await shown(page, row("origin"));
  await page.keyboard.press("Tab");
  await page.keyboard.press("Escape");

  // A quote begins what is asked for. The editor would put it around the name that stands there, and the last one would be there twice.
  await page.keyboard.press("End");
  await page.keyboard.type(";");
  await page.keyboard.press("Enter");
  await page.keyboard.type("strcm", { delay: 20 });
  await shown(page, row("strcmp"));
  await page.keyboard.press("Tab");
  await shown(page, page.locator(".parameter-hints-widget.visible"));
  await page.keyboard.type('"a"', { delay: 20 });
  await page.keyboard.press("Tab");
  await page.keyboard.type('"b"', { delay: 20 });
  await stands(id, "a.c", /^    strcmp\("a", "b"\)$/m);
  // Around what somebody has selected themselves it is still put.
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await page.keyboard.press("Shift+Home");
  await page.keyboard.type("(");
  await stands(id, "a.c", /\(strcmp\("a", "b"\)\)$/m);
  assert.deepEqual(app.errors, []);
});
