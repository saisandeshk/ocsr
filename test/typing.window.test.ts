// What somebody who writes Python fast sees: the bar right behind the last letter, and nothing pushed in between the letters.
import assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
import { after, before, test } from "node:test";
import { openApp, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let id = "";
before(async () => {
  d = await startDesk();
  id = (await d.api("POST", "/workspaces", { name: "Typing" })).data.id;
  writeFileSync(`${d.home}/workspaces/${id}/t.py`, "import math\n\nsize = math.floor(2.5)\n\n");
  await d.api("PATCH", "/workspaces/" + id, { ide: { tabs: ["t.py"], active: "t.py" } });
  a = await openApp(d);
  await a.go("#/w/" + id);
  await a.page.click(".monaco-editor .view-line >> nth=0");
});
after(async () => {
  await a?.browser.close();
  await d?.stop();
});
/** How far the bar stands from the end of the line that it is in, and how it is drawn. */
const bar = () =>
  a.page.evaluate(() => {
    const c = document.querySelector<HTMLElement>(".cursors-layer .cursor")!;
    const line = [...document.querySelectorAll<HTMLElement>(".view-line")].find((l) => l.style.top === c.style.top)!;
    const end = line.firstElementChild!.getBoundingClientRect().right;
    const s = getComputedStyle(c);
    return {
      off: c.offsetLeft + c.offsetParent!.getBoundingClientRect().left - end,
      lean: s.transform,
      moves: s.transitionDuration,
    };
  });
const line = (n: number) =>
  a.page.evaluate((n) => {
    const all = [...document.querySelectorAll<HTMLElement>(".view-line")];
    return all
      .sort((x, y) => parseFloat(x.style.top) - parseFloat(y.style.top))
      [n - 1]?.textContent?.replaceAll("\u00a0", " ");
  }, n);
const types = async (n: number, what: RegExp) => {
  for (let i = 0; i < 100; i++) {
    if (what.test((await line(n)) ?? "")) return;
    await a.page.waitForTimeout(80);
  }
  assert.match((await line(n)) ?? "", what);
};

test("the bar stands right behind the last letter, however fast one writes, and leans in slanted text", async () => {
  await a.page.keyboard.press("Control+End");
  for (const c of "total = size * 3") {
    await a.page.keyboard.type(c);
    const b = await bar();
    if (c !== " ") assert.ok(Math.abs(b.off) <= 1.5, `after "${c}" it is ${b.off} px away`);
    assert.match(b.moves, /^0s$/);
    assert.equal(b.lean, "none");
  }
  await a.page.keyboard.type("  # so");
  assert.match((await bar()).lean, /^matrix\(1, 0, -0\.158/);
  await a.page.keyboard.press("Enter");
  assert.equal((await bar()).lean, "none");
});

test("types come while Ctrl and Alt are held, and not into the line that is being written", async () => {
  await types(5, /^total = size \* 3  # so$/);
  assert.equal(await line(3), "size = math.floor(2.5)");
  await a.page.keyboard.down("Control");
  await a.page.keyboard.down("Alt");
  await types(3, /^size: int = math\.floor\(/);
  await a.page.keyboard.up("Alt");
  await a.page.keyboard.up("Control");
  await types(3, /^size = math\.floor\(2\.5\)$/);

  // For whoever wants them always: the line under the hand waits until the cursor has left it.
  await d.api("PATCH", "/prefs", { inlay: true });
  await types(3, /^size: int = /);
  await a.page.keyboard.type("half = size / 2");
  await a.page.waitForTimeout(700);
  assert.equal(await line(6), "half = size / 2");
  await a.page.keyboard.press("Enter");
  await types(6, /^half: float = size \/ 2$/);
  assert.deepEqual(a.errors, []);
});
