// The labs of a course: found beside its lessons, worked on in one workspace, checked here and judged by the course's own program.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import type { LabState } from "../shared/labs.ts";
import { startDesk, type Desk } from "./lib/desk.ts";
import { withLabs } from "./lib/labs.ts";
import { homeWith } from "./lib/material.ts";
import { scratch } from "./lib/scratch.ts";

let d: Desk;
const ROW = "lab/computer-systems/01A";
const LIGHT = "lab/computer-systems/01B";
const MENDED = "def on(lamp):\n    return lamp == 'on'\n\n\ndef turn(lamp):\n    return 'off' if on(lamp) else 'on'\n";
before(async () => {
  d = await startDesk({
    home: homeWith(withLabs()),
    env: { OCSR_CACHE: scratch("ocsr-labs-cache"), OCSR_FETCH: "later" },
  });
});
after(() => d?.stop());
const state = async (ref: string, on = d): Promise<LabState> => {
  const r = await on.api("GET", "/lab/state?ref=" + ref);
  assert.equal(r.status, 200, JSON.stringify(r.data));
  return r.data;
};
const judged = async (ref: string, action: string, on = d) => {
  assert.equal((await on.api("POST", "/lab/do", { ref, action })).status, 200);
  for (let i = 0; i < 200; i++) {
    const s = await state(ref, on);
    if (!s.running) return s;
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error("It never came to an end.");
};
/** The command of a workspace, as somebody types it in a terminal there. */
const byHand = (dir: string, args: string) =>
  execFileSync("sh", [
    "-c",
    readFileSync(join(dir, ".ocsr/bin/lab"), "utf8").replace(
      /exec (.*) -m labkit "\$@"/,
      `exec $1 -c 'import sys; from labkit import cli; cli.main(sys.argv[1:])' ${args}`,
    ),
  ]);
const marks = async () => (await d.api("GET", "/progress")).data.marks;

test("they stand with their course, open from their lesson, and have pages of their own", async () => {
  const course = (await d.api("GET", "/atlas")).data.courses.find((c: any) => c.id === "computer-systems");
  assert.deepEqual(
    course.labs.map((x: any) => [x.id, x.kind, x.part, x.lesson, x.dir]),
    [
      ["01A", "build", 1, "computer-systems/a-row-of-lamps", undefined],
      ["01B", "metric", 1, "computer-systems/letters-in-a-row", undefined],
      ["01C", "fix", 1, "computer-systems/letters-in-a-row", undefined],
      ["01D", "build", 1, "computer-systems/letters-in-a-row", undefined],
      ["01E", "open", 1, "computer-systems/letters-in-a-row", undefined],
    ],
  );
  const { data: page } = await d.api("GET", "/doc/" + ROW);
  assert.deepEqual([page.kind, page.no, page.title, page.next.ref], ["lab", "Lab 1A", "A Row that Counts", LIGHT]);
  assert.deepEqual(
    page.toc.map((x: any) => x.title),
    ["The task", "About the hidden ones"],
    "its commands are buttons",
  );
  assert.match(page.html, /data-ref="computer-systems\/a-row-of-lamps"/);
  const { data: lesson } = await d.api("GET", "/doc/computer-systems/a-row-of-lamps");
  assert.match(
    lesson.html,
    /<h2 id="your-lab">Your lab<\/h2>[\s\S]*<a class="lab" data-ref="lab\/computer-systems\/01A"/,
  );
  assert.equal((await d.api("GET", "/doc/lab/computer-systems/ZZ")).status, 404);
});

test("starting one makes the workspace of the course, and what it says fails first and then passes", async () => {
  assert.deepEqual((await state(ROW)).begun, false);
  const { data: s } = await d.api("POST", "/lab/start", { ref: ROW });
  assert.equal(s.workspace, "lamps");
  assert.deepEqual(s.open, ["labs/01A/row.py"], "the one with the gap to fill, and none that its page is silent about");
  const dir = join(d.home, "workspaces/lamps");
  assert.ok(!existsSync(join(dir, "src")), "a course without a library that grows has no place for one");
  const file = join(dir, "labs/01A/row.py");
  const check = async () => (await d.api("POST", "/check/lamps", { path: "labs/01A/row.py" })).data;
  const what = (await d.api("GET", "/check/lamps?path=labs/01A/look.py")).data;
  assert.deepEqual(
    [what.ref, what.title, what.lab],
    [ROW, "Lab 1A, A Row that Counts", { ref: ROW, tests: true, under: "labs/01A", file: "labs/01A/row.py" }],
  );

  let r = await check();
  assert.deepEqual([r.passed, r.total], [1, 3]);
  const bad = r.results.find((x: any) => !x.ok);
  assert.deepEqual(
    [bad.name, bad.error, bad.own],
    ["No lamp at all", "NotImplementedError", { path: "labs/01A/row.py", line: 3 }],
  );
  writeFileSync(file, "def rows(n): return ''\n");
  assert.match((await check()).broken, /The tests ask for `row`, and `row` has no such name yet\./);
  writeFileSync(file, 'def row(n):\n    return "***" if n else ""\n');
  r = await check();
  assert.deepEqual([r.passed, r.total], [3, 3]);
  assert.ok(!(await marks())[ROW]?.passed, "the open tests alone do not pass a lab");

  // The hidden ones see that it was only made for the open ones.
  let now = await judged(ROW, "submit");
  assert.equal(now.passed, false);
  assert.deepEqual([now.attempts[0].status, now.attempts[0].counts.heldback?.failed], ["fail", 1]);
  assert.equal((await d.api("POST", "/lab/unlock", { ref: ROW })).status, 403);
  // Which of them it was is told after a second try with other code.
  const reveal = () => d.api("POST", "/lab/reveal", { ref: ROW });
  assert.match(now.names?.why ?? "", /change something/);
  assert.equal((await reveal()).status, 403);
  writeFileSync(file, 'def row(n):\n    return "***" if n > 0 else ""\n');
  now = await judged(ROW, "submit");
  assert.deepEqual(now.names, { why: null, seen: false });
  assert.deepEqual((await reveal()).data.names, ["tests/heldback/test_more.py::test_a_long_row[40]"]);
  assert.equal((await state(ROW)).names?.seen, true);
  writeFileSync(file, 'def row(n):\n    return "*" * n\n');
  now = await judged(ROW, "submit");
  assert.deepEqual([now.passed, now.open, now.attempts.length], [true, true, 3]);
  assert.equal((await reveal()).status, 403, "nothing fails any more");
  assert.ok((await marks())[ROW].passed);
  assert.deepEqual((await d.api("POST", "/lab/unlock", { ref: ROW })).data.files, [
    "labs/01A/solution/WHY.md",
    "labs/01A/solution/row.py",
  ]);

  // Begun again by the same button: what was written stays.
  await d.api("POST", "/lab/start", { ref: ROW });
  assert.match(readFileSync(file, "utf8"), /"\*" \* n/);
  assert.equal((await d.api("GET", "/workspaces")).data.filter((w: any) => w.labs).length, 1);
});

test("who asks while a lab is judged hears that it is, or how it ended, and nothing from before", async () => {
  await d.api("POST", "/lab/start", { ref: ROW });
  const had = (await state(ROW)).attempts.length;
  const slow = join(d.home, "workspaces/lamps/.lab/slow");
  writeFileSync(slow, "");
  for (let n = 1; n <= 2; n++) {
    assert.equal((await d.api("POST", "/lab/do", { ref: ROW, action: "submit" })).status, 200);
    // Four who ask again as soon as they have heard, so that some question is always under way when it ends.
    const asks = async (_: unknown, i: number) => {
      await new Promise((r) => setTimeout(r, i * 100));
      for (;;) {
        const s = await state(ROW);
        if (!s.running) return s.attempts.length;
      }
    };
    assert.deepEqual(await Promise.all([1, 2, 3, 4].map(asks)), Array(4).fill(had + n));
  }
  rmSync(slow);
});

test("one with a score is judged by its program alone, and its command works in a terminal", async () => {
  const { data: s } = await d.api("POST", "/lab/start", { ref: LIGHT });
  assert.deepEqual(s, { workspace: "lamps", open: ["labs/01B/solution.py"], forge: null });
  assert.equal((await d.api("POST", "/check/lamps", { path: s.open[0] })).status, 400);
  let now = await judged(LIGHT, "submit");
  assert.deepEqual(now.target, { metric: "light", threshold: 0.5, higher: true, families: [], gates: [] });
  assert.deepEqual(
    [now.attempts[0].visible, now.attempts[0].budgets, now.budgets],
    [0.2, { fit_seconds: 1.5 }, { fit_seconds: 3 }],
  );
  const dir = join(d.home, "workspaces/lamps");
  writeFileSync(join(dir, "labs/01B/solution.py"), "light = 'bright'\n");
  assert.equal((await judged(LIGHT, "submit")).passed, false, "the final score decides");
  // Passed by hand, it counts here too.
  const cli = readFileSync(join(dir, ".ocsr/bin/lab"), "utf8");
  assert.match(cli, /export LAB_HOME='.*\/workspaces\/lamps'\n/);
  byHand(dir, "final 01B");
  now = await state(LIGHT);
  assert.deepEqual([now.passed, now.used, now.finals], [true, 1, 2]);
  assert.ok((await marks())[LIGHT].passed);
});

test("a lab opens on what is written in it, in any language, and on what was written in last when somebody comes back", async () => {
  const start = async (id: string) =>
    (await d.api("POST", "/lab/start", { ref: "lab/computer-systems/" + id })).data.open as string[];
  // All at once, as from two windows: they take turns.
  assert.deepEqual(await Promise.all(["01C", "01D", "01E", "01D"].map(start)), [
    ["labs/01C/switch.py"],
    ["labs/01D/lamps.sql"],
    ["labs/01E/report.md", "labs/01E/notes.md"],
    ["labs/01D/lamps.sql"],
  ]);
  const at = (f: string) => join(d.home, "workspaces/lamps/labs", f);
  const more = (f: string, text: string) => writeFileSync(at(f), readFileSync(at(f), "utf8") + text);
  more("01D/ask.py", "# looked at\n");
  assert.deepEqual(await start("01D"), ["labs/01D/lamps.sql"], "what is given is not where one goes on");
  writeFileSync(at("01C/regression_tests/test_own.py"), "def test_one():\n    pass\n");
  assert.equal((await start("01C"))[0], "labs/01C/regression_tests/test_own.py");
  more("01C/switch.py", "\n");
  assert.equal((await start("01C"))[0], "labs/01C/switch.py");
  // The open test there asks through a helper of its own. It leads to the function behind that.
  const { data: r } = await d.api("POST", "/check/lamps", { path: "labs/01C" });
  assert.deepEqual([r.passed, r.total, r.results[0].from], [0, 1, { path: "labs/01C/switch.py", line: 1 }]);
});

for (const old of [false, true])
  test(`what keeps a lab from being passed comes with its reason${old ? ", as far as an older labkit has one" : ""}`, async () => {
    const e = await startDesk({
      home: homeWith(withLabs({ old })),
      env: { OCSR_CACHE: scratch("ocsr-labs-cache-2"), OCSR_FETCH: "later" },
    });
    try {
      const DARK = "lab/computer-systems/01C";
      const REPORT = "lab/computer-systems/01E";
      for (const ref of [DARK, LIGHT, REPORT]) assert.equal((await e.api("POST", "/lab/start", { ref })).status, 200);
      const dir = join(e.home, "workspaces/lamps");
      const write = (f: string, text: string) => writeFileSync(join(dir, "labs", f), text);

      // Tests of one's own are asked for before anything was tried, and counted as they are written.
      const folder = "labs/01C/regression_tests";
      assert.deepEqual((await state(DARK, e)).own, { need: 2, folder, written: 0, file: null });
      write("01C/switch.py", MENDED);
      write(
        "01C/regression_tests/test_own.py",
        "from switch import on, turn\n\n\ndef test_dark():\n    assert not on('off')\n\n\ndef test_turn():\n    assert turn('off') == 'on'\n",
      );
      assert.deepEqual((await state(DARK, e)).own, { need: 2, folder, written: 2, file: folder + "/test_own.py" });
      let s = await judged(DARK, "submit", e);
      assert.deepEqual([s.attempts[0].status, s.attempts[0].own, s.refused], ["fail", 1, undefined]);
      assert.deepEqual(s.attempts[0].idle, old ? {} : { "test_own.py::test_dark": "passes on the original too" });
      assert.match(s.said!, /regression tests: 1 fail on the original/);
      rmSync(join(dir, folder), { recursive: true });
      s = await judged(DARK, "submit", e);
      assert.equal(s.attempts[0].status, "error");
      assert.match(s.said!, /^error: no regression tests: /m);
      // Of one that was done in a terminal the desk has heard nothing. What was kept of it has to do.
      write("01C/switch.py", MENDED + "\n");
      try {
        byHand(dir, "submit 01C");
      } catch {}
      s = await state(DARK, e);
      assert.equal(s.attempts.length, 3);
      assert.match(s.said!, /^error: no regression tests: /m);

      // Refused, it leaves no attempt, and the one before says nothing about it.
      write("01B/solution.py", "light = 'dim'\n");
      for (const action of ["submit", "final", "final"]) s = await judged(LIGHT, action, e);
      assert.deepEqual([s.used, s.refused], [2, undefined]);
      s = await judged(LIGHT, "final", e);
      assert.deepEqual([s.attempts.length, s.refused, s.said], [3, true, "no finals left for 01B: this lab allows 2"]);
      assert.equal((await judged(LIGHT, "submit", e)).refused, undefined);

      // One's own scores are counted in their file.
      assert.deepEqual((await state(REPORT, e)).report, {
        file: "labs/01E/scores.toml",
        items: 2,
        scored: 0,
        points: 0,
        most: 4,
        line: 2.8,
      });
      write("01E/scores.toml", "\nR1 = 1\n");
      write("01E/report.md", "# Light\n");
      s = await judged(REPORT, "grade", e);
      assert.equal(s.report!.scored, 1);
      assert.deepEqual(s.attempts[0].checks, [
        { name: "a title", ok: true, says: "report.md begins with no title" },
        { name: "a report", ok: false, says: "it has less than six words" },
      ]);
      assert.deepEqual(s.attempts[0].problems, ["R2: not scored"]);
      assert.deepEqual(s.attempts[0].points, { got: 1, most: 4, line: 2.8 });

      // Stopped by hand: no judgment, and the next one can begin.
      write("01B/solution.py", "import time\ntime.sleep(60)  # forever\n");
      assert.equal((await e.api("POST", "/lab/do", { ref: LIGHT, action: "submit" })).status, 200);
      await e.api("POST", "/lab/stop", { ref: LIGHT });
      for (const end = Date.now() + 8000; (s = await state(LIGHT, e)).running && Date.now() < end;)
        await new Promise((r) => setTimeout(r, 50));
      assert.equal(s.running, undefined);
      write("01B/solution.py", "raise\n");
      s = await judged(LIGHT, "submit", e);
      assert.match(s.said!, /^error: fit failed: ValueError: no lamp/);
    } finally {
      await e.stop();
    }
  });

test("nothing that a lab has started runs on, not after its end and not after a stop", async () => {
  const at = scratch("ocsr-labs-left");
  const file = (ref: string, name: string) => join(d.home, "workspaces/lamps/labs", ref, name);
  /** Code that starts a program and forgets it. */
  const starts = (name: string) =>
    `import subprocess\np = subprocess.Popen(["sleep", "300"], start_new_session=True)\nopen(${JSON.stringify(join(at, name))}, "w").write(str(p.pid))\n`;
  const over = async (name: string) => {
    const pid = readFileSync(join(at, name), "utf8");
    for (const end = Date.now() + 4000; existsSync("/proc/" + pid); await new Promise((r) => setTimeout(r, 50)))
      assert.ok(Date.now() < end, `what it started runs on: ${name}`);
  };
  const row = 'def row(n):\n    return "*" * n\n';
  writeFileSync(file("01A", "row.py"), starts("checked") + row);
  const r = (await d.api("POST", "/check/lamps", { path: "labs/01A/row.py" })).data;
  assert.deepEqual([r.passed, r.total], [3, 3]);
  await over("checked");
  writeFileSync(file("01A", "row.py"), starts("submitted") + row);
  assert.equal((await judged(ROW, "submit")).attempts[0].status, "pass");
  await over("submitted");

  writeFileSync(file("01B", "solution.py"), starts("stopped") + "p.wait()  # forever\n");
  assert.equal((await d.api("POST", "/lab/do", { ref: LIGHT, action: "submit" })).status, 200);
  while (!existsSync(join(at, "stopped"))) await new Promise((r) => setTimeout(r, 50));
  await d.api("POST", "/lab/stop", { ref: LIGHT });
  await over("stopped");
  while ((await state(LIGHT)).running) await new Promise((r) => setTimeout(r, 50));
  rmSync(at, { recursive: true, force: true });
});
