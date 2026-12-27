// The panel with the tests: what a check said is still there after the desk was started again, as what it is.
import assert from "node:assert/strict";
import { rmSync } from "node:fs";
import { after, before, test } from "node:test";
import { openApp, patience, shown, startDesk, type Desk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

const home = scratch("ocsr-kept");
let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let ws = "";
const stack = `class Array:
    def __init__(self, *shape):
        self.shape = shape


def double(x):
    axis = 1
    out = Array(*x.shape, axis)
    return out


def total(xs):
    return sum(xs)
`;
const tests = `from stack import Array, double, total


def test_double_adds_an_axis():
    assert double(Array(3, 5)).shape == (3, 5, 2)


def test_total():
    assert total([1, 2]) == 3
`;
const says = () => a.page.locator(".tests [role=status]");
const open = async () => {
  await a.go("/w/" + ws);
  await shown(a.page, a.page.locator(".monaco-editor .view-line", { hasText: "def double" }));
};
before(async () => {
  d = await startDesk({ home });
  a = await openApp(d);
  a.page.setDefaultTimeout(15_000 * patience);
  ws = (await d.api("POST", "/workspaces", { name: "Kept" })).data.id;
  await d.api("POST", `/workspaces/${ws}/files`, {
    do: "write",
    path: "",
    files: { "mine/stack.py": stack, "mine/test_stack.py": tests },
    keep: false,
  });
  await d.api("PATCH", "/workspaces/" + ws, {
    view: "code",
    ide: { tabs: ["mine/stack.py"], active: "mine/stack.py" },
  });
});
after(async () => {
  await a?.browser.close();
  await d?.stop();
  rmSync(home, { recursive: true, force: true });
});

test("a check is there again after the desk was started anew, and steps back while the code is another", async () => {
  const { page } = a;
  await open();
  await page.keyboard.press("Alt+t");
  await shown(page, says().filter({ hasText: /^\s*1 of 2 pass\s*$/ }));
  // What is open is written down a moment later.
  for (let i = 0; i < 50 && (await d.api("GET", "/workspaces/" + ws)).data.ide.panel !== "tests"; i++)
    await page.waitForTimeout(50);
  await d.stop();
  d = await startDesk({ home });
  await a.browser.close();
  a = await openApp(d);
  a.page.setDefaultTimeout(15_000 * patience);
  await open();
  const { page: again } = a;
  await shown(again, says().filter({ hasText: /1 of 2 passed (at \d\d:\d\d|yesterday)/ }));
  assert.equal(await again.locator(".tests .test.bad").count(), 1, "the test that failed is there with what it said");
  assert.match(await again.locator(".tests .test.bad").innerText(), /yours\s+\(3, 5, 1\)\s+expected\s+\(3, 5, 2\)/i);
  await shown(again, again.locator(".shape-says", { hasText: "(3, 5, 1)" }).first());

  // Somebody writes: that was about another text. Taken back, it holds as before.
  await again.locator(".monaco-editor .view-line", { hasText: "axis = 1" }).click();
  await again.keyboard.press("End");
  await again.keyboard.type(" + 1");
  await shown(again, says().filter({ hasText: "1 of 2 passed before your last change" }));
  assert.equal(await again.locator(".tests .lamp.bad").count(), 0, "its lamp is out");
  for (let i = 0; i < 4; i++) await again.keyboard.press("Backspace");
  await shown(again, says().filter({ hasText: /1 of 2 passed (at|yesterday)/ }));

  await again.keyboard.type(" + 1");
  await again.getByRole("button", { name: "Check again", exact: true }).click();
  await shown(again, says().filter({ hasText: /^\s*All 2 pass\s*$/ }));

  // Over to the front page and back: the same files are open, and nothing is said twice.
  const back = again.locator(".monaco-editor .view-line", { hasText: "return out" }).locator(".shape-says");
  await shown(again, back.filter({ hasText: "(3, 5, 2)" }));
  await a.go("/");
  await open();
  await shown(again, says().filter({ hasText: /^\s*All 2 pass\s*$/ }));
  await again.waitForTimeout(300);
  assert.equal(await back.count(), 1);
  assert.deepEqual(a.errors, []);
});

const letters = `#include <stdio.h>

int main(void) {
    int all = 0;
    al = 1;
    lines = 2;
    return all;
}
`;
test("code that does not compile: the first thing the compiler says, in the words of the editor, leads to its line", async () => {
  const { page } = a;
  const path = "projects/words/letters.c";
  const { id } = (await d.api("POST", "/workspaces", { name: "Letters" })).data;
  await d.api("PUT", `/workspaces/${id}/file/${path}`, { text: letters });
  await d.api("PATCH", "/workspaces/" + id, { view: "code", ide: { tabs: [path], active: path } });
  await a.go("/w/" + id);
  await shown(page, page.locator(".monaco-editor .view-line", { hasText: "lines = 2" }));
  await page.keyboard.press("Alt+t");
  await shown(page, says().filter({ hasText: /^\s*Cannot be tested yet\s*$/ }));
  const wrong = page.locator(".tests .wrong");
  await shown(page, wrong.filter({ hasText: "letters.c:5" }));
  // A language server that comes to the same a moment later may have other words for it. Both places have them then.
  const line = (s: string) =>
    s
      .replace(/\s+/g, " ")
      .replace(/ ?letters\.c:5 ?$/, "")
      .trim();
  const words = async () => {
    const row = page.locator(".problems .item.error .say").first();
    return [line((await wrong.textContent())!), line((await row.textContent())!)];
  };
  await page.getByRole("button", { name: "Show the problems" }).click();
  for (let i = 0; i < 40 && new Set(await words()).size > 1; i++) await page.waitForTimeout(100);
  const [here, there] = await words();
  assert.equal(here, there);
  assert.match(here, /\bal\b/);
  await page.getByRole("tab", { name: /^Tests/ }).click();
  await page.locator(".monaco-editor .view-line", { hasText: "return all" }).click();
  await wrong.click();
  await shown(page, page.locator(".monaco-editor .active-line-number", { hasText: /^5$/ }));
  assert.deepEqual(a.errors, []);
});
