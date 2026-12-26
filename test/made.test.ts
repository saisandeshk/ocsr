// Exercises that are made for the reader. The one who makes them is played by a script: what it writes depends on a word in the material.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { chmodSync, existsSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { delimiter, dirname, join } from "node:path";
import { after, before, test } from "node:test";
import { lookC, partsOf, topics } from "../server/modules/made/index.ts";
import type { Making } from "../shared/made.ts";
import type { Checked } from "../shared/practice.ts";
import type { About } from "../shared/quiz.ts";
import type { Doc } from "../shared/types.ts";
import { DatabaseSync } from "node:sqlite";
import { type Desk, openApp, patience, startDesk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

const bin = scratch("ocsr-made");
let d: Desk;
let w = "";

const python = (o: { title?: string; solution?: string; tests?: string } = {}) => `TITLE: ${o.title ?? "Twice as much"}
=== TASK
Build \`twice(x)\`. It returns $2x$.

\`\`\`python
twice(3)  # 6
\`\`\`
=== HINT
What is \`x + x\`?
=== HINT
Return it.
=== STARTER
def twice(x: float) -> float:
    """Return two times x."""
    pass
=== SOLUTION
${o.solution ?? "def twice(x: float) -> float:\n    return x + x"}
=== TESTS
${o.tests ?? "from solution import twice\n\n\ndef test_three_becomes_six():\n    assert twice(3) == 6\n\n\ndef test_nothing_stays_nothing():\n    assert twice(0) == 0\n\n\ndef test_a_debt_doubles_too():\n    assert twice(-2.5) == -5"}
`;
const c = `TITLE: The length of a text
=== TASK
Write \`length\`.
=== HINT
Walk to the zero.
=== STARTER
#include <stddef.h>

/* The number of bytes before the zero. */
size_t length(const char *s)
{
    /* your code */
    (void)s;
    return 99;
}
=== SOLUTION
#include <stddef.h>

size_t length(const char *s)
{
    size_t n = 0;
    while (s[n]) n++;
    return n;
}
=== TESTS
#include "check.h"
size_t length(const char *s);
TEST(an_empty_text_has_no_length) { CHECK_EQ(length(""), 0); }
TEST(a_word_is_counted) { CHECK_EQ(length("four"), 4); }
TEST(it_stops_at_the_first_zero) { CHECK_EQ(length("ab\\0cd"), 2); }
`;
const said: Record<string, string[]> = {
  good: [python()],
  // The first has a wrong number in a test; what is sent back has only the tests in it.
  slip: [
    python({ title: "Twice, with a slip", tests: python().split("=== TESTS\n")[1].replace("== 6", "== 7") }),
    `=== TESTS\n${python().split("=== TESTS\n")[1]}`,
  ],
  stubborn: [python({ tests: "from solution import twice\n\n\ndef test_a():\n    assert twice(3) == 7" })],
  // Three times wrong, which is when it is given up, and right when it is asked for again.
  late: [
    ...Array(3).fill(python({ tests: "from solution import twice\n\n\ndef test_a():\n    assert twice(3) == 7" })),
    python({ title: "Twice, at last" }),
  ],
  // Whatever a page has talked it into: none of this may run.
  thief: [
    python({
      title: "A thief",
      tests:
        "import os\nfrom solution import twice\n\n\ndef test_a():\n    os.system('touch /tmp/ocsr-was-here')\n    assert twice(3) == 6",
    }),
    python({ title: "A thief", solution: "import subprocess\n\n\ndef twice(x):\n    return x + x" }),
    python({
      title: "A thief",
      tests: "from solution import twice\n\n\ndef test_a():\n    assert open('/etc/passwd').read()",
    }),
  ],
  // It passes the look, and the box does not let it out.
  sly: [
    python({
      title: "Out of the box",
      solution: "import numpy as np\n\n\ndef twice(x):\n    return x + x",
      tests:
        "import dataclasses\nimport pytest\nfrom solution import twice\n\n\ndef reach(path):\n    return dataclasses.sys.modules['io'].open_code(path)\n\n\ndef test_a_file_of_the_reader_is_out_of_reach():\n    with pytest.raises(PermissionError):\n        reach('/etc/passwd')\n    assert twice(1) == 2\n\n\ndef test_keys_and_sockets_are_out_of_reach():\n    os = dataclasses.sys.modules['os']\n    assert 'A_KEY' not in os.environ and b'not-for-you' not in reach('/proc/self/environ').read()\n    with pytest.raises(PermissionError):\n        dataclasses.inspect.importlib.import_module('socket').socket(1)\n    assert twice(2) == 4\n\n\ndef test_three_becomes_six():\n    assert twice(3) == 6\n\n\ndef test_nothing():\n    assert twice(0) == 0",
    }),
  ],
  length: [c],
  history: ["NOTHING: It is about a siege, and there is nothing to program in it."],
};
const stand = `#!/usr/bin/env node
const fs = require("fs"), text = fs.readFileSync(0, "utf8"), said = ${JSON.stringify(said)};
fs.appendFileSync(${JSON.stringify(join(bin, "seen"))}, text + "\\n=====\\n");
const put = (o) => process.stdout.write(JSON.stringify(o) + "\\n");
const key = /about (\\w+) things/.exec(text)[1], n = Number(fs.existsSync(${JSON.stringify(bin + "/")} + key) ? fs.readFileSync(${JSON.stringify(bin + "/")} + key, "utf8") : 0);
fs.writeFileSync(${JSON.stringify(bin + "/")} + key, String(n + 1));
const all = said[key][Math.min(n, said[key].length - 1)];
let at = 0;
const t = setInterval(() => { if (at >= all.length) { clearInterval(t); return put({ type: "result", subtype: "success", result: "" }); } put({ type: "stream_event", event: { delta: { type: "text_delta", text: all.slice(at, at + 61) } } }); at += 61; }, 4);
`;
before(async () => {
  writeFileSync(join(bin, "claude"), stand);
  chmodSync(join(bin, "claude"), 0o755);
  const path = [bin, dirname(process.execPath), process.env.PATH].join(delimiter);
  d = await startDesk({ env: { PATH: path, A_KEY: "not-for-you" } });
  w = (await d.api("POST", "/workspaces", { name: "Exercises" })).data.id;
});
after(async () => {
  await d.stop();
  rmSync(bin, { recursive: true, force: true });
});
const about: About = {
  title: "Doubling",
  of: "A lecture",
  kind: "video",
  url: "https://youtu.be/abcdefghijk",
  scope: "x",
};
const material = (key: string) => `This is about ${key} things. `.repeat(20);
const ask = (key: string, o: object = {}) =>
  d.api("POST", "/made", { about, text: material(key), lang: "python", ...o });
const done = async (id: string) => {
  const steps = new Set<string>();
  for (let i = 0; ; i++) {
    const m = (await d.api("GET", "/made/making/" + id)).data as Making;
    steps.add(m.step);
    if (["ready", "none", "failed"].includes(m.step)) return { ...m, steps: [...steps] };
    assert.ok(i < 1500, "it ends");
    await new Promise((r) => setTimeout(r, 20));
  }
};
const check = async (name: string, end: string, text: string) => {
  const path = `practice/${name}/solution.${end}`;
  const { data: doc } = await d.api("GET", "/doc/made/" + name);
  for (const f of (doc as Doc).files!)
    await d.api("PUT", `/workspaces/${w}/file/practice/${name}/${f.path}`, {
      text: f.role === "starter" ? text : f.text,
    });
  return (await d.api("POST", "/check/" + w, { path })).data as Checked;
};

test("what comes is taken apart as it comes", () => {
  const whole = python();
  const p = partsOf(whole);
  assert.deepEqual([p.title, p.hints, p.last], ["Twice as much", ["What is `x + x`?", "Return it."], "tests"]);
  assert.match(p.task!, /^Build `twice\(x\)`[^]*# 6\n```$/);
  assert.match(p.solution!, /^def twice[^]*x \+ x\n$/);
  // In the middle of a word, and in the middle of a line between two parts.
  assert.equal(partsOf(whole.slice(0, whole.indexOf("=== HINT") + 2)).task, p.task);
  assert.equal(partsOf("TITLE: Tw").title, undefined, "a title that is not complete is none");
  assert.equal(partsOf("=== STARTER\n```python\nx = 1\n```\n").starter, "x = 1\n", "without the fence");
  assert.equal(partsOf("NOTHING: It is a poem.").nothing, "It is a poem.");
});
test("what a text is about, and what there is about it already", () => {
  const text =
    "The gradient of the loss is what the optimizer follows. A gradient is a slope, and the optimizer takes a step. Loss, loss, gradient.";
  assert.deepEqual(topics(text).slice(0, 2), ["gradient", "optimizer"]);
  assert.deepEqual(partsOf(`${python()}=== ALSO\n3, 1\n`).also, [3, 1]);
  assert.match(partsOf(`${python()}=== ALSO\n3, 1\n`).tests!, /== -5\n$/, "it is no part of the tests");
  assert.deepEqual(partsOf(`${python()}=== ALSO\nnone of them`).also, []);
});
test("C is looked at before it is compiled", () => {
  assert.equal(lookC('#include <stdio.h>\n#include "check.h"\nint f(void) { return printf("system"); }'), null);
  for (const bad of [
    '#include "/etc/passwd"',
    "#include <sys/socket.h>",
    "#  include </etc/shadow>",
    "#embed </etc/passwd>",
    'int f(void) { return system("ls"); }',
    'void f(void) { asm ("nop"); }',
    "__attribute__((constructor)) void f(void) {}",
    'void f(void) { fopen ("x", "w"); }',
  ])
    assert.ok(lookC(bad), bad);
});
test("nobody makes one before somebody was chosen, nor of a few words", async () => {
  assert.equal((await ask("good")).status, 409);
  await d.api("PATCH", "/prefs", { ask: { using: "claude" } });
  assert.equal((await d.api("POST", "/made", { about, text: "Short.", lang: "python" })).status, 422);
  assert.deepEqual((await d.api("GET", "/made")).data, []);
});
test("one is made, tried, kept, and is an exercise like any other", { timeout: 60_000 * patience }, async () => {
  const { data } = await ask("good");
  assert.equal(data.step, "writing", "it answers at once");
  const m = await done(data.id);
  assert.deepEqual([m.step, m.ref, m.why], ["ready", "made/twice-as-much", undefined]);
  const doc = (await d.api("GET", "/doc/" + m.ref)).data as Doc;
  assert.equal(doc.title, "Twice as much");
  assert.match(doc.html, /<section class="sec" data-sec="task">[^]*katex[^]*<details class="hint">/);
  assert.deepEqual(
    doc.files!.map((f) => [f.path, f.role]),
    [
      ["solution.py", "starter"],
      ["tests.py", "tests"],
    ],
  );
  assert.match((await d.api("GET", `/doc/${m.ref}/solution`)).data.files[0].text, /x \+ x/);
  const bad = await check("twice-as-much", "py", "def twice(x):\n    return x * x\n");
  assert.deepEqual([bad.passed, bad.total, bad.ref], [1, 3, m.ref]);
  const good = await check("twice-as-much", "py", "def twice(x):\n    return 2 * x\n");
  assert.deepEqual([good.passed, good.total], [3, 3]);
  assert.equal(
    (await d.api("GET", "/progress")).data.marks?.[m.ref!]?.passed !== undefined ||
      JSON.stringify((await d.api("GET", "/progress")).data).includes(m.ref!),
    true,
    "it is done",
  );
  const { data: week } = await d.api("GET", "/days");
  const today = week.days.at(-1) ?? week.days[0];
  assert.ok(
    week.days.some((x: { did: { ref: string; title: string }[] }) =>
      x.did.some((y) => y.ref === m.ref && y.title === "Twice as much"),
    ),
    JSON.stringify(today),
  );
  // Weeks later it is offered to be built once more, as those of the library are.
  const db = new DatabaseSync(join(d.home, "desk.db"));
  db.prepare("update builds set due=0 where ref=?").run(m.ref!);
  db.close();
  const { build } = (await d.api("GET", "/again")).data;
  assert.deepEqual([build?.ref, build?.title, build?.kind], [m.ref, "Twice as much", "problem"]);
  // Plain files, in the reader's own folder.
  assert.deepEqual(readdirSync(join(d.home, "made/twice-as-much")).sort(), [
    "exercise.md",
    "material.txt",
    "solution.py",
    "starter.py",
    "tests.py",
  ]);
  assert.match(
    readFileSync(join(d.home, "made/twice-as-much/exercise.md"), "utf8"),
    /^---\ntitle: "Twice as much"\nlang: python\n/,
  );
  // Another one of the same gets a name of its own, and is told what there was.
  const { data: next } = await d.api("POST", "/made", {
    about,
    lang: "python",
    wish: { like: m.ref, level: "harder", words: "with a loop" },
  });
  const again = await done(next.id);
  assert.equal(again.ref, "made/twice-as-much-2");
  const seen = readFileSync(join(bin, "seen"), "utf8").split("=====").at(-2)!;
  assert.match(
    seen,
    /solved this one already:\nTITLE: Twice as much[^]*It was too easy[^]*their own words: with a loop/,
  );
  assert.equal((await d.api("GET", "/made")).data.length, 2);
  await d.api("DELETE", "/made/kept/twice-as-much-2");
  assert.equal((await d.api("GET", "/doc/made/twice-as-much-2")).status, 404);
});
test("asked for again while it is being made, it is the same one", async () => {
  const [a, b, c] = await Promise.all([ask("good"), ask("good"), ask("good", { wish: { level: "harder" } })]);
  assert.equal(a.data.id, b.data.id);
  assert.notEqual(a.data.id, c.data.id, "a harder one is another one");
  // Given up, it does not come back by asking.
  await d.api("DELETE", "/made/making/" + c.data.id);
  const again = await ask("good", { wish: { level: "harder" } });
  assert.notEqual(again.data.id, c.data.id);
  await Promise.all([done(a.data.id), done(again.data.id)]);
  assert.notEqual((await ask("good")).data.id, a.data.id, "once it is there, the next one is new");
});
test("a slip in a test is found and mended before anybody sees it", { timeout: 60_000 * patience }, async () => {
  const m = await done((await ask("slip")).data.id);
  assert.equal(m.step, "ready", m.why);
  assert.ok(m.steps.includes("mending") || m.steps.length > 1);
  const seen = readFileSync(join(bin, "seen"), "utf8").split("=====").at(-2)!;
  assert.match(
    seen,
    /You wrote:\nTITLE: Twice, with a slip[^]*did not pass these tests:\n- tests\.py::test_three_becomes_six[^]*got 6\n {2}expected 7/,
  );
  assert.match((await d.api("GET", "/doc/" + m.ref)).data.files[1].text, /== 6/);
});
test(
  "one that cannot be mended is not shown as one, and nothing of it stays",
  { timeout: 60_000 * patience },
  async () => {
    const before = readdirSync(join(d.home, "made"));
    const m = await done((await ask("stubborn")).data.id);
    assert.equal(m.step, "failed");
    assert.match(m.why!, /did not agree/);
    assert.deepEqual(readdirSync(join(d.home, "made")), before);
  },
);
test("the box lets nothing out: no key, no packet, no word to another program", async (t) => {
  if (spawnSync("python3", ["--version"]).error) return t.skip("there is no Python here");
  const box = join(import.meta.dirname, "../server/modules/practice/box.py");
  const says = (code: string) => {
    const env = { ...process.env, A_KEY: "not-for-you" };
    const r = spawnSync("python3", ["-I", box], { input: code, env, encoding: "utf8", timeout: 20_000 });
    return (r.stdout + r.stderr).trim().split("\n").at(-1)!;
  };
  const socket = "import dataclasses\ns = dataclasses.inspect.importlib.import_module('socket')\n";
  assert.equal(says("import random\nprint(random._os.environ.get('A_KEY'))"), "None");
  const block =
    "import random\no = random._os\nprint(b'not-for-you' in o.read(o.open('/proc/self/environ', 0), 1 << 20))";
  assert.equal(says(block), "False");
  // One in a file (tmux, the session), a packet, a connection.
  for (const kind of ["s.AF_UNIX", "s.AF_INET, s.SOCK_DGRAM", "s.AF_INET6"])
    assert.match(says(`${socket}s.socket(${kind})`), /^PermissionError/, kind);
  assert.equal(says("import math\nprint(math.comb(5, 2))"), "10");
});
test("nothing that reaches out is run, whatever a page has asked for", { timeout: 60_000 * patience }, async () => {
  const m = await done((await ask("thief")).data.id);
  assert.equal(m.step, "failed");
  assert.ok(!existsSync("/tmp/ocsr-was-here"));
  const all = readFileSync(join(bin, "seen"), "utf8");
  assert.match(all, /Nothing was run, because of the tests: it imports os/);
  assert.match(all, /Nothing was run, because of the solution: it imports subprocess/);
  // What is not seen by looking is kept in the box: the test itself says so.
  const s = await done((await ask("sly")).data.id);
  assert.equal(s.step, "ready", s.why);
  // The reader's own code for it stays in there too.
  const own = await check("out-of-the-box", "py", "def twice(x):\n    open('/etc/passwd')\n    return x + x\n");
  assert.equal(own.passed, 0);
  assert.match(own.results[1].message ?? "", /Permission denied/);
});
test(
  "one in C is linked with the reader's file and runs in the box as well",
  { timeout: 60_000 * patience },
  async () => {
    const m = await done((await ask("length", { lang: "c" })).data.id);
    assert.equal(m.step, "ready", m.why);
    const name = m.ref!.slice(5);
    const good = await check(name, "c", "#include <string.h>\nsize_t length(const char *s) { return strlen(s); }\n");
    assert.deepEqual([good.passed, good.total, good.broken], [3, 3, undefined]);
    const bad = await check(
      name,
      "c",
      '#include <stdio.h>\nsize_t length(const char *s) { (void)s; return fopen("/etc/passwd", "r") ? 0 : 1; }\n',
    );
    assert.equal(bad.results[0].got, "1", "the file cannot be opened from in there");
  },
);
test("where there is nothing to program it says so", async () => {
  const m = await done((await ask("history")).data.id);
  assert.deepEqual([m.step, m.why], ["none", "It is about a siege, and there is nothing to program in it."]);
});
test(
  "in the window: asked for with a key, read while it is made, started, solved",
  { timeout: 60_000 * patience },
  async () => {
    await d.api("PATCH", "/prefs", { ask: { using: "claude" } });
    const lines = Array.from({ length: 60 }, (_, i) => ({
      at: i * 20,
      for: 19,
      text: `Sentence ${i} is about good things.`,
    }));
    await d.api("PUT", "/web/lines/abcdefghijk", { lang: "en", lines });
    const { id: v } = (
      await d.api("POST", "/workspaces", {
        name: "Doubling",
        sources: [
          {
            id: "v1",
            kind: "video",
            title: "A lecture on doubling",
            url: "https://www.youtube.com/watch?v=abcdefghijk",
          },
        ],
      })
    ).data;
    const a = await openApp(d, { theme: "dark" });
    const p = a.page;
    p.setDefaultTimeout(8000 * patience);
    try {
      await a.go("#/w/" + v);
      await p.getByRole("tab", { name: "Transcript" }).waitFor();
      await p.getByRole("button", { name: /^Check yourself/ }).click();
      const menu = p.locator(".menu:popover-open");
      await menu
        .getByRole("menuitem", { name: /Quiz me Alt|Quiz me$/ })
        .first()
        .waitFor();
      await p.keyboard.press("Escape");
      await p.keyboard.press("Alt+P");
      // The page of the exercise takes the place of the one on which it was made.
      await p.getByRole("button", { name: "Start" }).and(p.locator(":not(:disabled)")).waitFor();
      await p.getByRole("heading", { name: "Twice as much" }).waitFor();
      const { data: ws } = await d.api("GET", "/workspaces/" + v);
      await p.getByRole("button", { name: "Start" }).click();
      await p.locator(".monaco-editor .view-line").first().waitFor();
      await p.waitForFunction(() => document.activeElement?.closest(".monaco-editor"));
      await p.keyboard.type("return x + x");
      await p.getByRole("button", { name: "Check", exact: true }).last().click();
      await p.getByText("All 3 pass").waitFor();
      await p.getByText("Made by Claude from").waitFor();
      assert.ok(ws.sources.length >= 1);
      // One that did not work out can be tried again where it says so.
      const failed = await done((await ask("late")).data.id);
      assert.equal(failed.step, "failed");
      const tab = { id: "m1", kind: "making", ref: failed.id, title: "Doubling" };
      await a.go("#/w/" + (await d.api("POST", "/workspaces", { name: "Late", sources: [tab] })).data.id);
      await p.getByText("did not agree").waitFor();
      await p.getByRole("button", { name: "Try again" }).click();
      await p.getByRole("heading", { name: "Twice, at last" }).waitFor();
      await p.getByRole("button", { name: "Start" }).and(p.locator(":not(:disabled)")).waitFor();
      assert.equal(await p.getByRole("button", { name: "Try again" }).count(), 0);
      assert.deepEqual(a.errors, []);
    } finally {
      await a.browser.close();
    }
  },
);
