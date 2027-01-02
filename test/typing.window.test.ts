// What somebody who writes Python fast sees: the bar right behind the last letter, and nothing pushed in between the letters.
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { after, before, test } from "node:test";
import { openApp, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let id = "";
let here = "";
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

test("the bar stands right behind the last letter, however fast one writes, and leans in slanted text alone", async () => {
  await a.page.keyboard.press("Control+End");
  for (const c of "total = size * 3") {
    await a.page.keyboard.type(c);
    const b = await bar();
    if (c !== " ") assert.ok(Math.abs(b.off) <= 1.5, `after "${c}" it is ${b.off} px away`);
    assert.match(b.moves, /^0s$/);
    assert.equal(b.lean, "none");
  }
  await a.page.keyboard.type("  # so");
  assert.equal((await bar()).lean, "none", "a comment stands upright");
  await a.page.waitForFunction(() => {
    const said = [...document.querySelectorAll(".view-line span[class*=mtk]")].find((x) =>
      x.textContent!.includes("#"),
    );
    return !!said && getComputedStyle(said).fontStyle === "normal";
  });
  await a.page.keyboard.press("Enter");
});

test("the tabs stand still while one writes: that every key is saved needs no sign", async () => {
  await a.page.keyboard.press("Control+End");
  await a.page.evaluate(() => {
    const moved: string[] = ((window as any).moved = []);
    const files = document.querySelector('[role="tablist"][aria-label="Open files"]')!;
    new MutationObserver((l) => l.forEach((m) => moved.push(`${m.type} ${(m.target as Element).className}`))).observe(
      files,
      { subtree: true, childList: true, attributes: true, characterData: true },
    );
  });
  await a.page.keyboard.type("# more", { delay: 60 });
  await a.page.waitForTimeout(900);
  assert.match(readFileSync(`${d.home}/workspaces/${id}/t.py`, "utf8"), /# more$/);
  assert.deepEqual(await a.page.evaluate(() => (window as any).moved), []);
  for (const _ of "# more") await a.page.keyboard.press("Backspace");
});

test("types come while Ctrl and Alt are held, and not into the line that is being written", async () => {
  await types(5, /^total = size \* 3  # so$/);
  assert.equal(await line(3), "size = math.floor(2.5)");
  await a.page.keyboard.down("Control");
  await a.page.keyboard.down("Alt");
  await types(3, /^size: int = math\.floor\(2\.5\)$/); // and without the names of the arguments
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

test("the line shows what was written, and not what the list offers", async () => {
  const p = a.page;
  await p.keyboard.press("Control+Home");
  await p.keyboard.press("End");
  await p.keyboard.press("Enter");
  await p.keyboard.type("max(3, 4)");
  for (let i = 0; i < 5; i++) await p.keyboard.press("ArrowLeft");
  let so = "";
  for (const c of "abs") {
    await p.keyboard.type(c);
    await p.locator(".suggest-widget.visible").waitFor();
    await p.waitForTimeout(150);
    assert.equal(await line(2), `max(${(so += c)}3, 4)`);
  }
  await p.keyboard.press("Escape");
});

test("a list of suggestions that is out of date takes no Enter and no Tab", async () => {
  // From some moment on the language server answers late, as one does that has much to read.
  let late = 0;
  const p = a.page;
  await p.routeWebSocket(/./, (ws) => {
    const server = ws.connectToServer();
    ws.onMessage((m) => server.send(m));
    server.onMessage((m) => (late ? void setTimeout(() => ws.send(m), late) : ws.send(m)));
  });
  await d.api("PATCH", "/prefs", { inlay: false });
  await p.reload();
  await p.click(".monaco-editor .view-line >> nth=0");
  const list = p.locator(".suggest-widget.visible");
  for (const [key, after] of [
    ["Enter", ["total = 3", ""]],
    ["Tab", ["total = 3", undefined]],
  ] as const) {
    late = 0;
    await p.keyboard.press("Control+A");
    await p.keyboard.press("Delete");
    await p.keyboard.type("import math");
    await p.keyboard.press("Escape");
    await p.keyboard.press("Enter");
    await p.keyboard.type("t");
    await list.waitFor();
    await p.keyboard.type("o");
    await list.getByText(/^to/).first().waitFor();
    late = 1500;
    await p.keyboard.type("tal = 3", { delay: 20 });
    await types(2, /^total = 3$/);
    await p.keyboard.press(key);
    await p.waitForTimeout(200);
    assert.deepEqual([await line(2), await line(3)], after);
    assert.equal(await line(1), "import math");
    assert.equal(await list.count(), 0);
  }
  // Behind a word, Tab asks for its best ending first. There is none, and so it goes on by four columns.
  await types(2, /^total = 3 {3}$/);
  assert.deepEqual(a.errors, []);
});

/** Another workspace with one file, in front. */
const other = async (file: string, text: string) => {
  const id = (await d.api("POST", "/workspaces", { name: file })).data.id;
  writeFileSync(`${d.home}/workspaces/${id}/${file}`, text);
  await d.api("PATCH", "/workspaces/" + id, { ide: { tabs: [file], active: file } });
  here = id;
  await a.go("/w/" + id);
};
test("the bar leans where the letters do", async () => {
  await other("words.md", "*so*\n");
  await a.page.getByRole("button", { name: "Edit" }).click();
  await a.page.click(".monaco-editor .view-line >> nth=0");
  await a.page.keyboard.press("Home");
  await a.page.keyboard.press("ArrowRight");
  await a.page.waitForFunction(() => {
    const c = document.querySelector(".cursors-layer .cursor");
    return !!c && /^matrix\(1, 0, -0\.158/.test(getComputedStyle(c).transform);
  });
});

test("what a call takes stands in a box while it is written, and never in the line", async () => {
  await d.api("PATCH", "/prefs", { inlay: true });
  await other(
    "area.py",
    'def area(width, height):\n    """How big it is."""\n    return width * height\n\nsize = abs(3)\narea(2, 3)\n',
  );
  await a.page.click(".monaco-editor .view-line >> nth=0");
  await types(5, /^size: int = abs\(3\)$/);
  assert.equal(await line(6), "area(2, 3)");
  await a.page.keyboard.press("Control+End");
  await a.page.keyboard.type("area(");
  const box = a.page.locator(".parameter-hints-widget.visible");
  await box.filter({ hasText: "(width, height)" }).filter({ hasText: "How big it is." }).waitFor();
  await a.page.keyboard.type("4, 5)");
  await a.page.keyboard.press("Enter");
  await a.page.keyboard.type("more = abs(1)");
  await a.page.keyboard.press("Enter");
  await types(8, /^more: int = abs\(1\)$/);
  assert.equal(await line(7), "area(4, 5)");
  await d.api("PATCH", "/prefs", { inlay: false });
});

test("each letter is on the disk at once, and the history hears of it when there is a pause", async () => {
  await other("quick.py", "a = 1\n");
  const at = here;
  const file = `${d.home}/workspaces/${at}/quick.py`;
  const versions = async () => (await d.api("GET", `/history/${at}?path=quick.py`)).data.versions.length;
  await a.page.click(".monaco-editor .view-line >> nth=0");
  await a.page.keyboard.press("Control+End");
  const before = await versions();
  const took: number[] = [];
  let want = "";
  for (const c of "# one two three") {
    await a.page.keyboard.type(c);
    const began = performance.now();
    want += c;
    while (readFileSync(file, "utf8").split("\n")[1] !== want) {
      assert.ok(performance.now() - began < 2000, `"${want}" is not on the disk: ${readFileSync(file, "utf8")}`);
      await new Promise((r) => setTimeout(r, 2));
    }
    took.push(performance.now() - began);
  }
  const middle = took.sort((x, y) => x - y)[took.length >> 1];
  assert.ok(middle < 150, `a letter takes ${Math.round(middle)} ms to the disk`);
  assert.ok((await versions()) - before <= 3, "no version for every letter");

  // Without waiting for anything: what was typed stands there, once, and nobody is asked whose text it is.
  const text = "b = [" + Array.from({ length: 60 }, (_, i) => i).join(", ");
  await a.page.keyboard.press("Enter");
  await a.page.keyboard.press("Home");
  await a.page.keyboard.type(text, { delay: 8 });
  await a.page.waitForTimeout(1500);
  assert.equal(readFileSync(file, "utf8"), `a = 1\n# one two three\n${text}]\n`.replace(/\n$/, ""));
  const seen = await a.page.locator(".view-lines").evaluate((x) => x.textContent!.replaceAll("\u00a0", " "));
  assert.ok(seen.includes("59]"), seen);
  assert.deepEqual(a.errors, []);
});
