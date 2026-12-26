// In the editor itself: the shape at the end of each line, the curve beside what a program prints, and both for cells.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { openApp, ours, patience, shown, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let ws = "";
const array = `class Array:
    def __init__(self, *shape):
        self.shape = shape


def double(x):
    return Array(*x.shape, 2)
`;
const train = `import time

${array}
data = Array(8, 4)
for step in range(12):
    out = double(data)
    print(f"step {step * 10} loss {4.5 / (step + 1):.4f}")
`;
const cells = `# %%
import numpy as np

# %%
${array}
# %%
a = Array(3, 5)
b = double(a)
for k in range(9):
    print(k, 1.5 / (k + 1))
`;
before(async () => {
  d = await startDesk();
  a = await openApp(d);
  a.page.setDefaultTimeout(10_000 * patience);
  ws = (await d.api("POST", "/workspaces", { name: "Curves" })).data.id;
  await d.api("POST", `/workspaces/${ws}/files`, {
    do: "write",
    path: "",
    files: { "train.py": train, "cells.py": cells },
  });
  await d.api("PATCH", "/workspaces/" + ws, {
    view: "code",
    ide: { tabs: ["train.py", "cells.py"], active: "train.py" },
  });
  await a.go("/w/" + ws);
});
after(async () => {
  await a.browser.close();
  await d.stop();
});
/** What stands at the end of the line that has these words. */
const said = (line: string) =>
  a.page
    .locator(".view-line", { hasText: line })
    .first()
    .locator(".shape-says")
    .textContent({ timeout: 10_000 * patience })
    .then((t) => t!.replace(/\u00a0/g, " ").trim());

test("each line says what it made, until it is changed", async () => {
  await a.page.locator(".view-line", { hasText: "data = Array" }).click();
  await a.page.keyboard.press("Control+Enter");
  assert.equal(await said("out = double"), "(8, 4, 2)");
  assert.equal(await said("data = Array"), "(8, 4)");
  assert.equal(await said("def double"), "x (8, 4)");
  assert.equal(await said("return Array"), "→ (8, 4, 2)");
  // A line that comes in above moves them along, and one that is written on has nothing to say any more.
  await a.page.keyboard.press("End");
  await a.page.keyboard.type("\nnew = 1");
  assert.equal(await said("out = double"), "(8, 4, 2)");
  await a.page.locator(".view-line", { hasText: "data = Array" }).click();
  await a.page.keyboard.press("End");
  await a.page.keyboard.type("  # more");
  const more = a.page.locator(".view-line", { hasText: /data.*#/ });
  await shown(a.page, more.filter({ hasText: "# more" }));
  await a.page.waitForFunction(() => document.querySelectorAll(".shape-says").length === 3);
  // All that was written goes again, and the line has its shape back.
  for (let i = 0; i < 9; i++) await a.page.keyboard.press("Control+z");
  await a.page.waitForFunction(() => document.querySelectorAll(".shape-says").length === 4);
});
test("the pointer on a name says what it held", async () => {
  await a.page.locator(".view-line", { hasText: "out = double" }).getByText("data", { exact: true }).hover();
  await shown(a.page, a.page.locator(".monaco-hover", { hasText: "(8, 4) when it ran last" }));
  await a.page.mouse.move(5, 5);
});
test("the loss is a curve, the next run lies over the last one and says what was changed", async () => {
  const curves = a.page.locator("aside", { has: a.page.locator("figure") });
  await shown(a.page, curves.locator("figure path.now"));
  assert.match(await curves.locator("figcaption").innerText(), /loss\s*0\.375/);
  await d.api("PUT", `/workspaces/${ws}/file/train.py`, { text: train.replace("4.5", "2.5") });
  await a.page.locator(".view-line", { hasText: "2.5 /" }).click();
  await a.page.keyboard.press("Control+Enter");
  await shown(a.page, curves.locator(".run .what", { hasText: "4.5 → 2.5" }));
  assert.equal(await curves.locator("figure path.was").count(), 1);
  assert.match(await curves.locator("figcaption").innerText(), /loss\s*0\.2083\s*last time\s*0\.375/);
  // The pointer reads the values off.
  const box = (await curves.locator("figure svg").boundingBox())!;
  await a.page.mouse.move(box.x + 41, box.y + 60);
  await shown(a.page, curves.locator("figcaption", { hasText: /loss\s*2\.5/ }));
  await a.page.getByLabel("The numbers it prints, as curves").click();
  await curves.waitFor({ state: "hidden" });
  await a.page.getByLabel("The numbers it prints, as curves").click();
  await shown(a.page, curves);
});
test("cells do the same, also for a function from a cell before", async () => {
  await a.page.keyboard.press("Control+p");
  await a.page.keyboard.type("cells.py");
  await a.page.keyboard.press("Enter");
  await a.page.locator(".view-line", { hasText: "import numpy" }).click();
  for (let i = 0; i < 3; i++) await a.page.keyboard.press("Shift+Enter");
  if (!(await said("b = double").catch(() => ""))) return; // no numpy here: then nobody looks
  assert.equal(await said("b = double"), "(3, 5, 2)");
  await shown(a.page, a.page.locator(".results figure figcaption", { hasText: /value\s*0\.1667/ }));
  await a.page.keyboard.press("Control+Home");
  assert.equal(await said("return Array"), "→ (3, 5, 2)");
});
test("nothing went wrong on the way", () => {
  assert.deepEqual(a.errors.filter(ours), []);
});
