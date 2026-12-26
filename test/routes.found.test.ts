// What a reading of the routes' code has found. Every test here says how it should be, and fails until that is so.
// Each has a desk of its own: what is done already decides what a route shows.
import assert from "node:assert/strict";
import { before, test, type TestContext } from "node:test";
import { cpSync, mkdirSync, readdirSync, readFileSync, rmSync, symlinkSync, utimesSync, writeFileSync } from "node:fs";
import { spawn } from "node:child_process";
import { homedir } from "node:os";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { days, morning } from "../shared/days.ts";
import type { Atlas, Route, Workspace } from "../shared/types.ts";
import { openApp, ours, root, startDesk, type Desk } from "./lib/desk.ts";
import { record } from "./lib/record.ts";
import { scratch } from "./lib/scratch.ts";

type Change = Record<string, Record<string, boolean>>;
// Every desk and every browser listens for the end of this process.
process.setMaxListeners(100);
let here = false;
let atlas: Atlas;
before(async () => {
  const d = await startDesk();
  here = (await d.api("GET", "/content")).data.sources.every((x: any) => x.here);
  atlas = (await d.api("GET", "/atlas")).data;
  await d.stop();
});
const the = (id: string) => atlas.routes.find((r) => r.id === id)!;
const steps = (r: Route) => r.stages.flatMap((g) => g.steps);
/** All of a route is done, or its first stages. */
const through = (r: Route, stages = r.stages.length): Change =>
  Object.fromEntries(
    r.stages
      .slice(0, stages)
      .flatMap((g) => g.steps)
      .map((s) => [s.key, s.kind === "lesson" || s.kind === "link" ? { read: true } : { done: true }]),
  );

/** A desk on which this has been done already, and a window on it. */
async function evening(t: TestContext, marks: Change = {}, at = "#/") {
  const d = await startDesk();
  t.after(() => d.stop());
  if (Object.keys(marks).length) await d.api("PATCH", "/progress", marks);
  const a = await openApp(d);
  t.after(() => a.browser.close());
  // `errors` of openApp leaves out those of Svelte: see the test about them.
  const wrong: string[] = [];
  a.page.on("pageerror", (e) => wrong.push(e.message));
  if (at !== "#/") await a.go(at);
  return { d, ...a, p: a.page, wrong };
}
/** The workspace of a route, with its page in it, and what else is said. */
async function onRoute(d: Desk, r: Route, sources: object[] = []) {
  const page = { id: "page", kind: "route", ref: r.id, title: r.title };
  const o = { name: r.title, route: r.id, path: r.path, sources: [...sources, page] };
  return (await d.api("POST", "/workspaces", o)).data as Workspace;
}
const marksOf = async (d: Desk) => (await d.api("GET", "/progress")).data.marks;
const spaces = async (d: Desk) => (await d.api("GET", "/workspaces")).data as Workspace[];
const private_ = (t: TestContext) => (here ? false : (t.skip("the material is not here"), true));

test("days: a stretch and later its whole lesson, on one day, are told and break nothing", async (t) => {
  if (private_(t)) return;
  const s = the("unsure").stages[1].steps[0];
  const { p, wrong, go, d } = await evening(t, { [s.key]: { read: true }, [s.ref]: { read: true } });
  await d.api("POST", "/workspaces", { name: "Something" });
  await go("#/days");
  await p.waitForTimeout(600);
  assert.deepEqual(wrong, []);
  assert.ok(await p.getByRole("button", { name: s.title }).count(), "the day has the lesson in it");
});

test("a route that was never begun starts at its first step, whatever was read elsewhere before", async (t) => {
  if (private_(t)) return;
  const r = the("unsure");
  const old = r.stages[3].steps[0]; // opened long ago, from its station
  const { p } = await evening(t, { [old.ref]: { opened: true } }, "#/route/unsure");
  const next = p.locator(".do button");
  await next.waitFor();
  assert.ok((await next.innerText()).includes(steps(r)[0].title), "the button leads to the first step");
});

test("whoever goes from the first route to the next one it names skips nothing", async (t) => {
  if (private_(t)) return;
  const r = the("machine");
  const all = through(the("unsure"));
  // In the order in which they were done, as they would be: the desk remembers when each was opened.
  const { d, p, go } = await evening(t);
  for (const k of Object.keys(all)) await d.api("PATCH", "/progress", { [k]: { ...all[k], opened: true } });
  await go("#/route/machine");
  const next = p.locator(".do button");
  await next.waitFor();
  const first = steps(r).find((s) => !(s.key in all))!;
  assert.ok((await next.innerText()).includes(first.title), "the first step that is not done");
});

test("a step that is done because its whole lesson was read can be taken back", async (t) => {
  if (private_(t)) return;
  const s = the("unsure").stages[1].steps[0];
  const { p } = await evening(t, { ...through(the("unsure"), 1), [s.ref]: { read: true } }, "#/route/unsure");
  const tick = p.getByRole("button", { name: `Not done: ${s.title}` });
  await tick.click();
  await p.waitForTimeout(700);
  assert.equal(await tick.count(), 0, "after the click it is not done any more");
});

test("ticking a step does not move the page under the pointer", async (t) => {
  if (private_(t)) return;
  const r = the("machine");
  const { p, d, go } = await evening(t, through(r, 2));
  await go("#/w/" + (await onRoute(d, r)).id);
  const [one, two] = r.stages[2].steps;
  const tick = p.getByRole("button", { name: `Done: ${one.title}` });
  await tick.waitFor();
  await p.waitForTimeout(500);
  // The reader has scrolled to have all of the stage in view.
  await p.getByRole("button", { name: `Done: ${two.title}` }).evaluate((e) => e.scrollIntoView({ block: "end" }));
  await p.waitForTimeout(200);
  const y = () =>
    p
      .locator(".steps li", { hasText: one.title })
      .first()
      .evaluate((e) => e.getBoundingClientRect().top);
  const was = await y();
  await tick.click();
  await p.waitForTimeout(500);
  assert.ok(Math.abs((await y()) - was) < 4, `the step stood at ${was}, and stands at ${await y()} now`);
});

test("two quick clicks on “Done, go on” finish one step, not two", async (t) => {
  if (private_(t)) return;
  const r = the("machine");
  const { p, d } = await evening(t, through(r, 1), "#/route/machine");
  const [one, two] = r.stages[1].steps;
  await p.locator(".do button").click();
  const guide = p.getByRole("region", { name: "Your route" });
  await p.getByRole("heading", { level: 1, name: one.title }).waitFor();
  await guide.getByRole("button", { name: "Done, go on" }).dblclick();
  await p.waitForTimeout(900);
  const m = await marksOf(d);
  assert.ok(m[one.key]?.read);
  assert.ok(!m[two.key]?.read, `"${two.title}" is marked as read, and nobody has seen it`);
});

test("the rail of a finished route can be reached with the keyboard", async (t) => {
  if (private_(t)) return;
  const r = the("unsure");
  const { p, d, go } = await evening(t, through(r));
  await go("#/w/" + (await onRoute(d, r)).id);
  await p.getByRole("tree", { name: r.title }).waitFor();
  assert.equal(await p.locator('[role="tree"] [role="treeitem"][tabindex="0"]').count(), 1);
});

test("a chosen route can be changed or given up with the mouse", async (t) => {
  if (private_(t)) return;
  const { p, d, go } = await evening(t);
  await d.api("PATCH", "/prefs", { goal: "route/unsure" });
  const ways: string[] = [];
  for (const at of ["#/", "#/map", "#/route/unsure", "#/map?way=route/unsure"]) {
    await go(at);
    await p.waitForTimeout(400);
    for (const name of [/choose .*goal/i, /change .*goal/i, /another (goal|route)/i])
      if (await p.getByRole("button", { name }).count()) ways.push(at);
  }
  assert.ok(ways.length, "no screen has a button that leads to the question where one wants to get");
});

test("the front page does not say the route's name twice", async (t) => {
  if (private_(t)) return;
  const r = the("unsure");
  const { p, d } = await evening(t);
  await onRoute(d, r);
  await p.reload();
  const card = p.getByRole("region", { name: "Continue" });
  await card.waitFor();
  assert.equal((await card.innerText()).split(r.title).length - 1, 1, await card.innerText());
});

test("what was built on a route is opened again where it was built", async (t) => {
  if (private_(t)) return;
  const r = the("unsure");
  const { p, d, go } = await evening(t);
  const w = await onRoute(d, r, [
    { id: "x", kind: "exercise", ref: "desk/words/count", title: "Count the words of a book" },
  ]);
  await d.api("PUT", `/workspaces/${w.id}/file/projects/words/count.py`, { text: "# mine\n" });
  await d.api("PATCH", "/progress", { "desk/words/count": { passed: true } });
  await go("#/days");
  await p
    .getByRole("button", { name: /Count the words of a book/ })
    .first()
    .click();
  await p.getByRole("heading", { level: 1, name: "Count the words of a book" }).waitFor();
  await p.waitForTimeout(500);
  assert.match(p.url(), new RegExp(`#/w/${w.id}$`));
  assert.equal((await spaces(d)).length, 1, "no other workspace was made, in which the file is missing");
});

test("a lesson that takes the tab of the one before leaves a way back to it", async (t) => {
  if (private_(t)) return;
  const topic = atlas.topics["c-programming"];
  const [one, two] = topic.parts[0].lessons;
  const { p, d } = await evening(t, { [one.ref]: { read: true } });
  const { data: w } = await d.api("POST", "/workspaces", {
    name: topic.title,
    topic: topic.id,
    path: topic.paths[0],
    sources: [{ id: "l", kind: "lesson", ref: one.ref, title: one.title, at: { a: "picture-it", n: 2, f: 0 } }],
  });
  await p.evaluate(() => (location.hash = "#/topic/c-programming"));
  await p.locator(".do button.next").click();
  await p.getByRole("heading", { level: 1, name: two.title }).waitFor();
  const now = (await d.api("GET", "/workspaces/" + w.id)).data as Workspace;
  assert.ok(
    now.sources.some((s) => s.ref === one.ref) || now.sources[0].trail?.some((x) => x.ref === one.ref),
    `neither a tab nor the trail knows of ${one.ref}: ${JSON.stringify(now.sources)}`,
  );
});

test("whoever comes back behind the end of a stretch finds the same line again", async (t) => {
  if (private_(t)) return;
  const r = the("unsure");
  const s = r.stages[1].steps[0];
  const { p, d, go } = await evening(t, through(r, 1));
  const w = await onRoute(d, r, [
    { id: "l", kind: "lesson", ref: s.ref, title: s.title, at: { a: s.until, n: 6, f: 0.2 } },
  ]);
  const seen: number[] = [];
  for (let i = 0; i < 4; i++) {
    await go("#/w/" + w.id);
    await p.getByRole("complementary", { name: "Your route goes on from here" }).waitFor({ state: "attached" });
    await p.waitForTimeout(1200);
    seen.push(Math.round(await p.locator(".reader .view").evaluate((v) => v.scrollTop)));
    await go("#/");
    await p.waitForTimeout(300);
  }
  assert.ok(Math.abs(seen[3] - seen[0]) < 30, `nobody scrolled, and it stood at ${seen.join(", then at ")}`);
});

for (const [front, sources] of [
  ["a lesson", (r: Route) => [{ id: "l", kind: "lesson", ref: r.stages[1].steps[0].ref, title: "A lesson" }]],
  ["an exercise", () => [{ id: "x", kind: "exercise", ref: "desk/words/count", title: "Count the words of a book" }]],
] as [string, (r: Route) => object[]][])
  test(`a page that is loaded anew in a route's workspace, with ${front} in front, still knows the route`, async (t) => {
    if (private_(t)) return;
    const r = the("unsure");
    const { p, d, go } = await evening(t);
    await go("#/w/" + (await onRoute(d, r, sources(r))).id);
    const there = async () => {
      await p.getByRole("tab").first().waitFor();
      await p.waitForTimeout(2500);
      return {
        rail: await p.getByRole("tree", { name: r.title }).count(),
        guide: await p.getByRole("region", { name: "Your route" }).count(),
      };
    };
    assert.deepEqual(await there(), { rail: 1, guide: 1 }, "before");
    await p.reload();
    assert.deepEqual(await there(), { rail: 1, guide: 1 }, "after");
  });

test("a click on a step does not take the goal away without a word", async (t) => {
  if (private_(t)) return;
  const { p, d, go } = await evening(t);
  await d.api("PATCH", "/prefs", { goal: "llm" });
  await p.reload();
  await go("#/route/unsure");
  await p.locator(".steps .step").nth(1).click();
  await p.waitForTimeout(1000);
  const { goal } = (await d.api("GET", "/prefs")).data;
  const said: string[] = await p.evaluate(() => (window as any).messages);
  assert.ok(goal === "llm" || said.some((x) => /goal/i.test(x)), `the goal is ${goal} now, and nothing was said`);
});

test("a video watched on one day and finished on the next is one video", async (t) => {
  if (private_(t)) return;
  const r = the("unsure");
  const { p, d, go } = await evening(t);
  const v = steps(r).find((s) => s.kind === "link" && /youtu/.test(s.url!))!;
  const w = await onRoute(d, r, [{ id: "v", kind: "video", url: v.url, title: v.title }]);
  const db = new DatabaseSync(join(d.home, "desk.db"));
  const before = days(morning(), -1);
  const what = JSON.stringify({ kind: "video", url: v.url, title: v.title });
  db.prepare("insert or replace into seen values (?,?,?,?,?,?)").run(
    before,
    Math.round(w.created),
    "v",
    what,
    before + 36e5,
    before + 72e5,
  );
  db.close();
  await d.api("PATCH", "/progress", { [v.key]: { read: true } });
  await go("#/days");
  await p.getByText(/watched \d+ video/i).waitFor();
  assert.match(await p.locator("main").innerText(), /watched 1 video\b/i);
});

test("the tests hear of an error of Svelte in the window", () => {
  // In the built client this is all that is left of its message. The stack begins with it.
  const e = new Error("https://svelte.dev/e/each_key_duplicate");
  assert.ok(ours(e), "it is taken for one of YouTube, and no test of a window fails for it");
});

test("the time machine takes n for a number in isprime(n)", async () => {
  const { t } = await record({
    "a.c": `#include <stdio.h>
int isprime(int n) {
  for (int d = 2; d * d <= n; d++)
    if (n % d == 0) return 0;
  return 1;
}
int main(void) {
  int found = 0;
  for (int n = 95; n < 102; n++)
    if (isprime(n)) found++;
  return found;
}
`,
  });
  const said = new Set<string>();
  for (let i = 0; i < t.length; i++)
    for (const f of t.state(i).frames)
      for (const v of f.vars) if (v.means) said.add(`${v.name} = ${v.text} ${v.means}`);
  assert.deepEqual([...said], []);
});

/* ── The files themselves ─────────────────────────────────────────────────── */

/** A cache with the material in it and nothing worked out yet, so that no other desk's index is pushed out. */
function cacheIn(dir: string) {
  const shared = join(process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache"), "content");
  mkdirSync(join(dir, "cache/content"), { recursive: true });
  for (const f of readdirSync(shared).filter((f) => !/\.json/.test(f)))
    symlinkSync(join(shared, f), join(dir, "cache/content", f));
  return join(dir, "cache");
}

test("a stage gives nothing that cannot be made on this desk", async (t) => {
  if (private_(t)) return;
  const dir = scratch("ocsr-found");
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const home = join(dir, "home");
  mkdirSync(home);
  const none = { path: join(dir, "nowhere") };
  writeFileSync(join(home, "config.json"), JSON.stringify({ sources: { oser: none, trentorch: none } }));
  const d = await startDesk({ home, env: { OCSR_CACHE: cacheIn(dir) } });
  t.after(() => d.stop());
  const now = (await d.api("GET", "/atlas")).data as Atlas;
  const makes = (s: { kind: string; title: string }) =>
    s.kind === "exercise" || s.kind === "problem" || /Milestone|Capstone/.test(s.title);
  assert.deepEqual(
    now.routes.flatMap((r) => r.stages.filter((g) => !g.steps.some(makes)).map((g) => `${r.id}: ${g.title}`)),
    [],
  );
});

/** A copy of the server's folders, so that a route file can be broken without touching ours. */
function copy(t: TestContext) {
  const dir = scratch("ocsr-found");
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  for (const f of ["server", "shared", "content", "native"]) cpSync(join(root, f), join(dir, f), { recursive: true });
  for (const f of ["node_modules", "client", "package.json"]) symlinkSync(join(root, f), join(dir, f));
  mkdirSync(join(dir, "home"));
  cacheIn(dir);
  return dir;
}
/** Starts the server of a copy, asks it for the map, and ends it. */
async function mapOf(dir: string) {
  const port = 20_000 + Math.floor(Math.random() * 20_000);
  const p = spawn(process.execPath, [join(dir, "server/main.ts")], {
    env: {
      ...process.env,
      OCSR_CACHE: join(dir, "cache"),
      OCSR_FETCH: "later",
      OCSR_HOME: join(dir, "home"),
      OCSR_PORT: String(port),
    },
    stdio: ["ignore", "pipe", "pipe"],
  });
  let log = "";
  for (const s of [p.stdout, p.stderr]) s.on("data", (x) => (log += x));
  try {
    const t0 = performance.now();
    while (!(await fetch(`http://127.0.0.1:${port}/health`).catch(() => null))?.ok) {
      assert.ok(p.exitCode === null && performance.now() - t0 < 60_000, "it did not start:\n" + log);
      await new Promise((r) => setTimeout(r, 50));
    }
    const { key } = JSON.parse(readFileSync(join(dir, "home/config.json"), "utf8"));
    const r = await fetch(`http://127.0.0.1:${port}/api/atlas`, { headers: { Authorization: "Bearer " + key } });
    return (await r.json()) as Atlas;
  } finally {
    p.kill();
    await new Promise((r) => (p.exitCode !== null || p.signalCode ? r(0) : p.once("exit", r)));
  }
}
const ids = (a: Atlas) => a.routes.map((r) => r.id);

test("one route file that cannot be read takes only its own route away", async (t) => {
  if (private_(t)) return;
  const dir = copy(t);
  writeFileSync(join(dir, "content/routes/04-fast.yaml"), "title: [half\n");
  assert.deepEqual(
    ids(await mapOf(dir)),
    ids(atlas).filter((x) => x !== "fast"),
  );
});

test("a step without `do` takes no other route away", async (t) => {
  if (private_(t)) return;
  const dir = copy(t);
  writeFileSync(
    join(dir, "content/routes/08-half.yaml"),
    `title: Half\ntext: a\ngives: b\npath: core\nstages:\n  - title: One\n    text: a\n    gives: b\n    steps:\n      - ref: desk/words/count\n        topic: python-programming\n`,
  );
  const left = ids(await mapOf(dir));
  assert.deepEqual(
    ids(atlas).filter((x) => !left.includes(x)),
    [],
  );
});

test("the desk's own exercises under another date are the same exercises", async (t) => {
  if (private_(t)) return;
  const dir = copy(t);
  const worked = () => readdirSync(join(dir, "cache/content")).filter((f) => /^index-.*\.json$/.test(f));
  await mapOf(dir);
  const was = worked();
  utimesSync(join(dir, "content/exercises/words/README.md"), 1, 1);
  await mapOf(dir);
  assert.deepEqual(worked(), was, "everything was read and worked out once more");
});
