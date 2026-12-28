// Formulas that are wider than their line (client/src/features/lesson/room.ts), in the pane and in the window as wide as they are.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import type { Atlas } from "../shared/types.ts";
import { openApp, startDesk, type Desk } from "./lib/desk.ts";

// One of its formulas is almost twice as wide as the text: two chains of numbers behind each other.
const LESSON = "mathematics-for-llms/kl-divergence";
let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let here = false;
before(async () => {
  d = await startDesk();
  const atlas = (await d.api("GET", "/atlas")).data as Atlas;
  here = atlas.courses.some((c) => LESSON.startsWith(c.id + "/"));
  if (here) a = await openApp(d);
});
after(async () => {
  await a?.browser.close();
  await d.stop();
});

/** What became of the formulas on the page. `over`: what sticks out without saying so. */
const formulas = () =>
  a.page.evaluate(() => {
    const all = [...document.querySelectorAll<HTMLElement>(".lesson .math-block")].filter((x) => x.clientWidth);
    const text = document.querySelector(".lesson")!.getBoundingClientRect();
    return {
      all: all.length,
      over: all.filter((x) => x.scrollWidth > x.clientWidth + 1 && !x.classList.contains("fades")).length,
      outside: all.filter((x) => x.getBoundingClientRect().right > text.right + 1).length,
      small: all.map((x) => Number(x.style.getPropertyValue("--fit") || 1)).filter((x) => x < 1),
      broken: all.filter((x) => x.classList.contains("broken")).length,
    };
  });
const settled = async (what: (f: Awaited<ReturnType<typeof formulas>>) => boolean) => {
  for (let i = 0; i < 60; i++) {
    const f = await formulas();
    if (what(f)) return f;
    await a.page.waitForTimeout(100);
  }
  return formulas();
};

test("a formula wider than its line gets more room, smaller letters or a second line", async (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const id = (await d.api("POST", "/workspaces", { name: "Formulas" })).data.id;
  await d.api("PATCH", "/workspaces/" + id, {
    active: "s1",
    sources: [{ id: "s1", kind: "lesson", ref: LESSON, title: "KL Divergence" }],
    view: "read",
  });
  await a.go("#/w/" + id);
  await a.page.locator(".lesson .math-block").first().waitFor();
  const f = await settled((f) => f.all > 3 && !f.over && f.broken > 0);
  assert.equal(f.over, 0, "something is cut off, and nothing says so");
  assert.equal(f.outside, 0);
  assert.ok(f.broken > 0, "the long chain goes on in the next line");
  assert.ok(
    f.small.every((x) => x >= 0.8),
    f.small.join(),
  );
});

test("in a narrow window they are fitted again, and back in a wide one they are as before", async (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const wide = await formulas();
  const size = a.page.viewportSize()!;
  await a.page.setViewportSize({ width: 620, height: size.height });
  const narrow = await settled((f) => !f.over && f.small.length + f.broken > wide.small.length + wide.broken);
  assert.equal(narrow.over, 0);
  assert.equal(narrow.outside, 0);
  assert.ok(narrow.small.length + narrow.broken > wide.small.length + wide.broken, "more of them had to be fitted");
  await a.page.setViewportSize(size);
  const again = await settled((f) => f.small.join() === wide.small.join() && f.broken === wide.broken);
  assert.deepEqual(again, wide);
});
