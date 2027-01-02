// Names typed with real keys in a real browser, in Python: one's own name is the one that Tab takes, an ordinary word stays what it is,
// and what is meant comes with its import, which the line says when it is out of sight. Also over a slow line.
import "./lib/cache.ts";
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import type { Page } from "playwright-core";
import { openApp, patience, shown, startDesk, type Desk } from "./lib/desk.ts";
import { here, pythonWith } from "./lib/packages.ts";

const words = "convert data count total left node test result solution index".split(" ");
const python = pythonWith(words);
const skip = !python ? "no python3" : !here("basedpyright") && "basedpyright is not here yet";
let d: Desk;
let app: Awaited<ReturnType<typeof openApp>>;
let p: Page;
let id = "";
let late = 0; // ms in each direction
before(async () => {
  if (skip) return;
  d = await startDesk({ env: { OCSR_PYTHONS: python!.envs } });
  app = await openApp(d, { width: 1536, height: 864 });
  p = app.page;
  await p.routeWebSocket(/./, (ws) => {
    const server = ws.connectToServer();
    ws.onMessage((m) => (late ? void setTimeout(() => server.send(m), late) : server.send(m)));
    server.onMessage((m) => (late ? void setTimeout(() => ws.send(m), late) : ws.send(m)));
  });
  await p.reload();
  await open("start.py", "");
  // Until the desk knows what there is to import.
  for (let i = 0; i < 60; i++) {
    await p.keyboard.type("x = defaultd");
    await p.waitForTimeout(400);
    const seen = await list();
    for (let n = 0; n < 12; n++) await p.keyboard.press("Backspace");
    if (seen.includes("defaultdict")) break;
  }
});
after(async () => {
  await app?.browser.close();
  await d?.stop();
});

/** A workspace with one file, with the cursor at its end. */
async function open(path: string, text: string) {
  id = (await d.api("POST", "/workspaces", { name: path })).data.id;
  await d.api("PUT", `/workspaces/${id}/file/${path}`, { text });
  await d.api("PATCH", "/workspaces/" + id, { python: python!.python, view: "code", ide: { tabs: [path], active: path } }); // prettier-ignore
  await app.go("/w/" + id);
  await shown(p, p.locator("[role=tab]", { hasText: path }));
  await p.click(".monaco-editor .view-lines");
  await p.keyboard.press("Control+End");
}
/** What the list shows, the one that is chosen in brackets. */
const list = () =>
  p.evaluate(() =>
    [...document.querySelectorAll(".suggest-widget.visible .monaco-list-row")]
      .sort((a, b) => Number(a.getAttribute("data-index")) - Number(b.getAttribute("data-index")))
      .map((r) => [r.querySelector(".label-name")!.textContent, r.classList.contains("focused")] as const)
      .map(([name, chosen]) => (chosen ? `[${name}]` : name))
      .join(" "),
  );
/** Waits for what is saved, or for what the list shows, to be like this. */
async function until(what: () => Promise<string>, like: RegExp) {
  let now = "";
  for (let i = 0; i < 60 * patience && !like.test((now = await what())); i++) await p.waitForTimeout(100);
  assert.match(now, like);
}
const saved = async (path: string) => (await d.api("GET", `/workspaces/${id}/file/${path}`)).data.text as string;
const note = () => p.evaluate(() => [...document.querySelectorAll(".view-line .after")].map((x) => x.textContent).join("").replaceAll("\u00a0", " ").trim()); // prettier-ignore

test("one's own name is the one that Tab takes, and an ordinary word stays as it is", { skip }, async () => {
  await open("own.py", "def convert_binary(number):\n    return number\n\n\n");
  await p.keyboard.type("print(convert", { delay: 60 });
  await until(list, /^\[convert_binary\]/);
  assert.match(await list(), / convert\b/, "the other one is there for whoever goes down to it");
  await p.keyboard.press("Tab");
  await until(() => saved("own.py"), /\nprint\(convert_binary\)$/);

  await open("made.py", "");
  const made = words.filter((w) => w !== "test"); // that is a snippet of the desk, and opens when it is typed out
  for (const word of made) {
    await p.keyboard.type(word, { delay: 40 });
    await p.waitForTimeout(150);
    await p.keyboard.press("Enter");
  }
  await p.keyboard.type("end = 1");
  await until(() => saved("made.py"), /end = 1$/);
  assert.equal(await saved("made.py"), made.join("\n") + "\nend = 1");

  // With nothing chosen, Tab is Tab, and the arrow goes to what the list has.
  await p.keyboard.type("\nx = solution", { delay: 60 });
  await until(list, /^solution\b/);
  await p.keyboard.press("ArrowDown");
  await until(list, /^\[solution\]/);
  await p.keyboard.press("Enter");
  await until(() => saved("made.py"), /^from words import solution\n[^]*\nx = solution$/);
});

test(
  "what is meant comes with its import, is taken back with it, and says so when it is out of sight",
  { skip },
  async () => {
    const long = "import math\n\n" + Array.from({ length: 80 }, (_, i) => `row_${i} = ${i}\n`).join("");
    await open("long.py", long);
    await p.keyboard.type("seen = defaultd", { delay: 60 });
    await until(list, /^\[defaultdict\]/);
    await p.keyboard.press("Tab");
    await until(() => saved("long.py"), /^import math\nfrom collections import defaultdict\n[^]*\nseen = defaultdict$/);
    await until(note, /^\+ from collections import defaultdict$/);
    await p.keyboard.type("(int)");
    await until(note, /^\+ from/);
    for (let i = 0; i < 2; i++) await p.keyboard.press("Control+z");
    await until(() => saved("long.py"), /\nseen = defaultd$/);
    assert.equal(await saved("long.py"), long + "seen = defaultd", "one step takes back the word and the import");
    assert.equal(await note(), "");

    await open("short.py", "");
    await p.keyboard.type("seen = defaultd", { delay: 60 });
    await until(list, /^\[defaultdict\]/);
    await p.keyboard.press("Tab");
    await until(() => saved("short.py"), /^from collections import defaultdict\n/);
    assert.equal(await note(), "", "what one sees needs no note");
  },
);

test("whoever types quickly over a slow line gets the same", { skip }, async () => {
  await open("slow.py", "def convert_binary(number):\n    return number\n\n\n");
  late = 250;
  try {
    // Tab before there is any list: it waits for the answer.
    await p.keyboard.type("print(convert", { delay: 20 });
    await p.keyboard.press("Tab");
    await until(() => saved("slow.py"), /\nprint\(convert_binary\)$/);
    await p.keyboard.press("End");
    await p.keyboard.type("\ncount = 1\nfor node in []:\n", { delay: 20 });
    await p.keyboard.type("data = node\n", { delay: 20 });
    await p.keyboard.type("seen = defaultd", { delay: 20 });
    await p.keyboard.press("Tab");
    await until(() => saved("slow.py"), /^from collections import defaultdict\n/);
  } finally {
    late = 0;
  }
  const now = (await saved("slow.py")).split("\n");
  assert.deepEqual(now.filter((l) => /import/.test(l)), ["from collections import defaultdict"]); // prettier-ignore
  assert.deepEqual(now.slice(-4), ["count = 1", "for node in []:", "    data = node", "    seen = defaultdict"]);
  assert.deepEqual(app.errors, []);
});
