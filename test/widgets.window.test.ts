// Controls (ipywidgets) in the window: a hand on a slider, the keyboard, two windows, and what a notebook has kept.
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { rich } from "./lib/cells.ts";
import { openApp, patience, shown, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let ws = "";
let lacks: string | false = false;
before(async () => {
  d = await startDesk();
  ws = (await d.api("POST", "/workspaces", { name: "Controls" })).data.id;
  [lacks, a] = await Promise.all([rich(d, ws, "ipywidgets", "matplotlib"), openApp(d)]);
  a.page.setDefaultTimeout(8000 * patience);
});
after(async () => {
  await a.browser.close();
  await d.stop();
});
const file = (p: string) => join(d.home, "workspaces", ws, p);
async function open(name: string, text: string) {
  ws = (await d.api("POST", "/workspaces", { name })).data.id;
  await rich(d, ws);
  writeFileSync(file(name), text);
  await d.api("PATCH", "/workspaces/" + ws, { view: "code", ide: { tabs: [name], active: name } });
  await a.go("/w/" + ws);
  await a.page.waitForFunction((n) => document.title === n, name);
  await a.page.waitForSelector(".cell-zone.head .cell-room", { state: "attached" });
}
async function all(page = a.page) {
  // On a busy machine a click can come while the page still turns.
  await until(async () => {
    await page.locator(".view-line").first().click();
    return page.evaluate(() => !!document.activeElement?.closest(".monaco-editor"));
  }, "the keys in the editor");
  await page.keyboard.press("Control+a");
  await page.keyboard.press("Control+Enter");
}
const slider = (name: string, page = a.page) => page.getByRole("slider", { name, exact: true });
const says = (text: string | RegExp, page = a.page) =>
  shown(page, page.locator(".controls", { hasText: text }).first());
const now = (name: string, page = a.page) => slider(name, page).getAttribute("aria-valuenow");
async function until(f: () => Promise<unknown>, what: string) {
  for (let i = 0; i < 100 * patience; i++) {
    if (await f()) return;
    await new Promise((r) => setTimeout(r, 40));
  }
  assert.fail(what);
}
const real = (name: string, f: () => Promise<void>) => test(name, async (t) => (lacks ? t.skip(lacks) : f()));

real("a figure follows a hand on the slider, in its place and never empty", async () => {
  await open(
    "drag.py",
    `# %%
import matplotlib.pyplot as plt
from ipywidgets import interact
ran = []
@interact(k=(0, 100))
def f(k=5):
    ran.append(k)
    plt.figure(figsize=(4, 2)); plt.plot([0, k], [0, 1]); plt.xlim(0, 100)
# %%
print(len(ran), "runs, the last", ran[-1])
`,
  );
  await all();
  await shown(a.page, a.page.locator(".controls img"));
  await says("k");
  await a.page.evaluate(() => {
    const w = window as any;
    w.seen = { pictures: new Set(), places: new Set(), on: true };
    const look = () => {
      const i = document.querySelector<HTMLImageElement>(".controls img");
      const r = i?.getBoundingClientRect();
      w.seen.pictures.add(i?.src);
      w.seen.places.add(
        i?.complete && i.naturalWidth ? [r!.x, r!.y, r!.width, r!.height].map(Math.round).join() : "none",
      );
      if (w.seen.on) requestAnimationFrame(look);
    };
    look();
  });
  const rail = (await a.page.locator(".rail").boundingBox())!;
  const at = (await slider("k").boundingBox())!;
  await a.page.mouse.move(at.x + 7, at.y + 7);
  await a.page.mouse.down();
  for (let i = 1; i <= 80; i++) {
    await a.page.mouse.move(at.x + 7 + (i / 80) * rail.width, at.y + 7);
    await a.page.waitForTimeout(8);
  }
  assert.equal(await now("k"), "100", "it stands where the hand is, whatever Python does");
  await a.page.mouse.up();
  const seen = async () =>
    a.page.evaluate(() => ({
      pictures: (window as any).seen.pictures.size as number,
      places: [...(window as any).seen.places] as string[],
    }));
  await until(async () => (await seen()).pictures > 3, "the figure follows");
  await a.page.waitForTimeout(400);
  const { places } = await seen();
  assert.equal(places.length, 1, "it never jumps and is never gone: " + places.join(" / "));
  await a.page.evaluate(() => ((window as any).seen.on = false));
  await a.page.locator(".view-line", { hasText: "runs" }).click();
  await a.page.keyboard.press("Control+Enter");
  const line = a.page.locator(".results", { hasText: "the last 100" });
  await shown(a.page, line);
  const runs = Number(/\d+/.exec(await line.innerText())![0]);
  assert(runs > 3 && runs < 80, `${runs} runs`);
});

real("keys, a typed number, words, a menu and a button", async () => {
  await open(
    "keys.py",
    `# %%
import ipywidgets as W
from ipywidgets import interact
@interact(n=(0, 50), x=(0.0, 1.0, 0.05), name="ab", kind=["one", "two"], on=False)
def f(n=7, x=0.5, name="ab", kind="one", on=False):
    print(n, x, name, kind, on)
b = W.Button(description="Wrong"); b.on_click(lambda _: 1 / 0)
b
`,
  );
  await all();
  await says("7 0.5 ab one False");
  await slider("n").focus();
  for (const [key, want] of [
    ["End", 50],
    ["PageDown", 45],
    ["ArrowLeft", 44],
    ["Home", 0],
    ["ArrowUp", 1],
  ] as const) {
    await a.page.keyboard.press(key);
    assert.equal(await now("n"), String(want), key);
  }
  await says("1 0.5 ab one False");
  const number = a.page.getByRole("textbox", { name: "x, the number" });
  for (const [typed, want] of [
    ["0.33", "0.33"],
    ["1e9", "1.00"],
    ["nonsense", "1.00"],
  ]) {
    await number.fill(typed);
    await number.press("Enter");
    assert.equal(await number.inputValue(), want);
  }
  await a.page.getByRole("textbox", { name: "name", exact: true }).click();
  await a.page.keyboard.type(" # c");
  await a.page.getByRole("combobox", { name: "kind" }).selectOption({ label: "two" });
  await a.page.getByRole("checkbox", { name: "on" }).click();
  await says("1 1.0 ab # c two True");
  assert.match(readFileSync(file("keys.py"), "utf8"), /^# %%\nimport/, "nothing of it was written into the text");
  await a.page.getByRole("button", { name: "Wrong" }).click();
  await shown(a.page, a.page.locator(".results", { hasText: "ZeroDivisionError" }));
});

real("a slider waits while a cell runs, and stands still when the session is over", async () => {
  await open(
    "waits.py",
    `# %%
import time
from ipywidgets import interact
f = interact(lambda k: print("k is", k), k=(0, 9))
# %%
from tqdm.auto import trange
for i in trange(40, desc="Long"): time.sleep(.05)
`,
  );
  await all();
  await shown(a.page, a.page.getByRole("progressbar", { name: "Long" }));
  await slider("k").focus();
  const [was] = [Number(await now("k"))];
  await a.page.keyboard.press("ArrowRight");
  await shown(a.page, a.page.getByRole("status").filter({ hasText: "waits for the cell that runs" }));
  await says(`k is ${was}`);
  await says(`k is ${was + 1}`);
  await says(/Long.*100%.*40\/40/s);
  await a.page.locator("footer button", { hasText: /^\s*Python \d/ }).click();
  await a.page.getByRole("menuitem", { name: "Start afresh" }).click();
  await until(() => slider("k").getAttribute("aria-disabled"), "it is still");
  await slider("k").hover();
  await shown(a.page, a.page.getByText("It is as it was. Run the cell to use it"));
});

test("controls that somebody saved stand as they were, and an unknown one says what it is", async () => {
  const state = (model_name: string, s: object, model_module = "@jupyter-widgets/controls") => ({
    model_module,
    model_module_version: "1.5.0",
    model_name,
    state: s,
  });
  const states = {
    k: state("IntSliderModel", { description: "k", max: 10, value: 4 }),
    out: state("OutputModel", { outputs: [{ name: "stdout", output_type: "stream", text: ["k is 4\n"] }] }),
    box: state("VBoxModel", { children: ["IPY_MODEL_k", "IPY_MODEL_out"] }),
    a: state("HTMLModel", { value: "Downloading: 100%" }),
    b: state("FloatProgressModel", { bar_style: "success", max: 440, value: 440 }),
    c: state("HTMLModel", { value: " 440/440 [00:03&lt;00:00, 134B/s]" }),
    bar: state("HBoxModel", { children: ["IPY_MODEL_a", "IPY_MODEL_b", "IPY_MODEL_c"] }),
    map: state("LeafletMapModel", { _view_name: "LeafletMapView" }, "jupyter-leaflet"),
  };
  const code = (source: string, id: string) => ({
    cell_type: "code",
    execution_count: 1,
    metadata: {},
    outputs: [
      {
        data: { "application/vnd.jupyter.widget-view+json": { model_id: id }, "text/plain": ["Control()"] },
        metadata: {},
        output_type: "display_data",
      },
    ],
    source: [source],
  });
  const nb = {
    cells: [code("slider", "box"), code("bar", "bar"), code("map", "map"), code("gone", "gone")],
    metadata: { widgets: { "application/vnd.jupyter.widget-state+json": { state: states } } },
    nbformat: 4,
    nbformat_minor: 4,
  };
  const text = JSON.stringify(nb, null, 1);
  await open("saved.ipynb", text);
  await says("k is 4");
  assert.deepEqual([await now("k"), await slider("k").getAttribute("aria-disabled")], ["4", "true"]);
  await slider("k").press("ArrowRight");
  assert.equal(await now("k"), "4");
  await says(/Downloading.*100%.*440\/440.*134 B\/s/s);
  await says("LeafletMap comes from ipyleaflet. It cannot be drawn here.");
  await shown(a.page, a.page.getByText("A control that was not kept with the notebook. Run the cell to see it."));
  assert.equal(readFileSync(file("saved.ipynb"), "utf8"), text);
});

real("a cell that is taken out of the text while it prints", async () => {
  await open(
    "gone.py",
    "# %%\nimport time\nfor i in range(30): print(i, flush=True); time.sleep(.04)\n# %%\nprint('after')\n",
  );
  await a.page.locator(".view-line", { hasText: "import" }).click();
  await a.page.keyboard.press("Control+Enter");
  await shown(a.page, a.page.locator(".results", { hasText: "3" }));
  await a.page.locator(".view-line").first().click();
  for (let i = 0; i < 3; i++) await a.page.keyboard.press("Control+Shift+K");
  await a.page.waitForTimeout(500);
  assert.equal(await a.page.locator(".results").count(), 0);
  assert.deepEqual(a.errors, []);
});

real("two windows, one slider", async () => {
  await open("two.py", "# %%\nfrom ipywidgets import interact\nf = interact(lambda k: print('k is', k), k=(0, 9))\n");
  await all();
  await says("k is 4");
  const b = await openApp(d);
  try {
    b.page.setDefaultTimeout(8000 * patience);
    await b.go("/w/" + ws);
    await slider("k", b.page).waitFor();
    await slider("k", b.page).press("End");
    await says("k is 9");
    assert.equal(await now("k"), "9");
    await slider("k").press("Home");
    await says("k is 0", b.page);
    assert.equal(await now("k", b.page), "0");
    assert.deepEqual(b.errors, []);
  } finally {
    await b.browser.close();
  }
});

test("nothing went wrong on the way", () => assert.deepEqual(a.errors, []));
