// Building something again: solved once, it comes back weeks later from its empty starter, and ends beside the first one.
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { after, before, test } from "node:test";
import type { Rebuild } from "../shared/review.ts";
import { type Desk, openApp, patience, root, startDesk } from "./lib/desk.ts";

const ref = "oser/lru-cache/hash-table";
const path = "projects/lru-cache/hash-table.c";
const own = join(root, "content/tests", ref);
const solution = readFileSync(join(own, "reference/solution.c"), "utf8");
const starter = readFileSync(join(own, "start.c"), "utf8");
const DAY = 86_400_000;
let d: Desk;
let w = "";
let here = false;
before(async () => {
  d = await startDesk({ env: { OCSR_CACHE: join(homedir(), ".cache/ocsr-work/cache") } });
  here = (await d.api("GET", "/doc/" + ref)).status === 200;
  if (!here) return;
  w = (await d.api("POST", "/workspaces", { name: "Hash tables" })).data.id;
  await d.api("PUT", `/workspaces/${w}/file/${path}`, { text: solution });
});
after(() => d.stop());
const check = () => d.api("POST", "/check/" + w, { path });
const offered = async () => (await d.api("GET", "/again")).data.build as Rebuild | null;
/** So many days go by. */
const later = (days: number) => {
  const db = new DatabaseSync(join(d.home, "desk.db"));
  db.prepare("update builds set last=last-?, due=due-?").run(days * DAY, days * DAY);
  db.close();
};

test("what was solved comes back after days, then weeks, then months, one a day at most", async (t) => {
  if (!here) return t.skip("the exercises are not on this machine");
  const first = (await check()).data;
  assert.equal(first.passed, first.total);
  assert.equal(first.again, undefined, "the first time is not again");
  assert.equal(await offered(), null);
  await check();
  later(11);
  assert.equal(await offered(), null);
  later(2);
  const b = (await offered())!;
  assert.deepEqual([b.ref, b.workspace, b.path, b.times, b.begun], [ref, w, path, 1, false]);
  assert.equal((await check()).data.again, undefined, "passing without having begun anew does not count");
  await d.api("POST", "/again", { ref, do: "later" });
  assert.equal(await offered(), null);
  later(4);
  await d.api("POST", "/again", { ref, do: "begin" });
  later(9);
  assert.equal((await offered())!.begun, true, "what was begun goes on");
  assert.equal((await check()).data.again.in, "5 weeks");
  later(36);
  assert.equal((await offered())!.times, 2);
  await d.api("POST", "/again", { ref, do: "never" });
  later(900);
  assert.equal(await offered(), null);
  assert.equal((await d.api("POST", "/again", { ref: "nope", do: "begin" })).status, 404);
});

test("in the window: from the front page to the comparison", { timeout: 60_000 * patience }, async (t) => {
  if (!here || !existsSync(join(root, "client/dist/index.html"))) return t.skip();
  const db = new DatabaseSync(join(d.home, "desk.db"));
  db.prepare("update builds set times=1, due=?, last=?, begun=null").run(Date.now() - DAY, Date.now() - 13 * DAY);
  db.close();
  const a = await openApp(d, { theme: "dark" });
  const p = a.page;
  p.setDefaultTimeout(12_000 * patience);
  try {
    await p.getByRole("button", { name: /Build .*[Hh]ash.* again solved on \d+ \w+/ }).click();
    await p.waitForFunction((id) => location.hash === "#/w/" + id, w);
    await p.locator(".monaco-editor .view-line").first().waitFor();
    const text = async () => (await d.api("GET", `/workspaces/${w}/file/${path}`)).data.text as string;
    assert.equal(await text(), starter, "it begins from the empty starter");
    assert.ok(await p.locator('[role="tab"]', { hasText: /hash table/i }).count(), "its statement is in front");
    assert.equal((await offered())!.begun, true);
    await d.api("PUT", `/workspaces/${w}/file/${path}`, { text: "// again,\n" + solution });
    await p.waitForFunction(() =>
      document.querySelector(".monaco-editor .view-lines")?.textContent?.includes("again,"),
    );
    await p.keyboard.press("Alt+t");
    const toast = p.locator(".toast", { hasText: "Built again" });
    await toast.waitFor();
    assert.match(await toast.innerText(), /comes back in 5 weeks/);
    await toast.getByRole("button", { name: "Then and now" }).click();
    await p.getByRole("tab", { name: "Then and now" }).waitFor();
    await p
      .getByText(/The one from \d+ \w+/)
      .first()
      .waitFor();
    assert.equal(await offered(), null, "one a day");
    assert.deepEqual(a.errors, []);
  } finally {
    await a.browser.close();
  }
});
