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
  assert.deepEqual(a.errors, []);
});
