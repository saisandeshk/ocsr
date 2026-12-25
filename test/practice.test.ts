import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { differ, type Checked } from "../shared/practice.ts";
import { patience, startDesk, root, type Desk } from "./lib/desk.ts";

let d: Desk;
let w = "";
let here = false;
const write = (files: Record<string, string>) =>
  d.api("POST", `/workspaces/${w}/files`, { do: "write", path: "", files, keep: false });
const check = async (path: string, cases?: unknown[]) =>
  (await d.api("POST", "/check/" + w, { path, cases })).data as Checked;
before(async () => {
  d = await startDesk();
  w = (await d.api("POST", "/workspaces", { name: "Practice" })).data.id;
  here = (await d.api("GET", "/content")).data.sources.every((x: any) => x.here);
});
after(() => d.stop());

test("differences are told word by word", () => {
  const x = differ("the 3 cats", "the 4 cats");
  assert.deepEqual(
    x.a.filter((p) => p[1]),
    [["3", true]],
  );
  assert.deepEqual(
    x.b.filter((p) => p[1]),
    [["4", true]],
  );
});
test("a problem: untouched it fails, half right it says what is wrong, solved it is done", async (t) => {
  if (!here) return t.skip();
  const ref = "trentorch/linear-regression-mse-loss";
  const dir = "practice/linear-regression-mse-loss";
  const doc = (await d.api("GET", "/doc/" + ref)).data;
  await write(Object.fromEntries(doc.files.map((f: any) => [`${dir}/${f.path}`, f.text])));
  assert.equal((await d.api("GET", `/check/${w}?path=${dir}/solution.py`)).data.ref, ref);
  const none = await check(`${dir}/solution.py`);
  assert.equal(none.passed < none.total, true);
  assert.ok(none.total >= 10);
  await write({
    [`${dir}/solution.py`]:
      "import numpy as np\n\ndef mse_loss(input, target, reduction='mean'):\n    e = (input - target) ** 2\n    return float(e.mean())\n",
  });
  const half = await check(`${dir}/solution.py`);
  const sum = half.results.find((r) => /^Sum reduction/.test(r.name))!;
  assert.equal(sum.ok, false);
  assert.match(sum.call!, /^mse_loss\(\[1\., 2\., 3\.\]/);
  assert.match(sum.got!, /^4\.66/);
  assert.equal(sum.want, "14.0");
  assert.equal(sum.at!.path, `${dir}/tests.py`);
  const sol = (await d.api("GET", `/doc/${ref}/solution`)).data.files[0].text;
  await write({ [`${dir}/solution.py`]: sol });
  const all = await check(`${dir}/solution.py`);
  assert.equal(all.passed, all.total);
  assert.ok((await d.api("GET", "/progress")).data.marks[ref].passed);
});
test("a mistake in your own code is shown in your own code, and an endless loop ends", async () => {
  await write({
    "mine/stack.py": "def push(s, x):\n    return s.append(y)\n",
    "mine/test_stack.py":
      "from stack import push\n\ndef test_push_returns_the_stack():\n    assert push([1], 2) == [1, 2]\n",
  });
  const r = await check("mine/stack.py");
  assert.equal(r.results[0].error, "NameError");
  assert.deepEqual(r.results[0].own, { path: "mine/stack.py", line: 2 });
  assert.equal((await check("mine/test_stack.py")).total, 1);
  await write({ "mine/broken.py": "def f(:\n", "mine/test_broken.py": "import broken\n" });
  assert.match((await check("mine/broken.py")).broken!, /SyntaxError|invalid syntax/);
});
test("a program is held against its cases: output, status, files", async (t) => {
  await write({
    "projects/unix/cat.c":
      "#include <stdio.h>\nint main(void) { int c; while ((c = getchar()) != EOF) putchar(c); return 0; }\n",
  });
  if (here) {
    const r = await check("projects/unix/cat.c");
    assert.equal(r.ref, "oser/unix/cat");
    assert.equal(r.passed, r.total);
    assert.ok(r.total >= 3);
  } else t.diagnostic("the exercises are not here");
  await write({ "twice.py": "n = int(input())\nprint(2 * n)\n" });
  const r = await check("twice.py", [
    { stdin: "4\n", stdout: "8\n" },
    { stdin: "4\n", stdout: "8" },
    { stdin: "x\n", stdout: "8\n" },
  ]);
  assert.equal(r.passed, 1);
  assert.match(r.results[1].message!, /end of the output|line break/);
  assert.equal(r.results[2].ok, false);
  if (process.platform === "linux") {
    // One byte: a crash in a case leaves no core and starts no crash reporter.
    await write({ "core.py": "import resource\nprint(resource.getrlimit(resource.RLIMIT_CORE)[0])\n" });
    assert.equal((await check("core.py", [{ stdout: "1\n" }])).passed, 1);
  }
  await write({ "no.c": "int main(void) { return x; }\n" });
  const bad = await check("no.c", [{ stdout: "" }]);
  assert.ok(bad.broken);
  assert.equal(bad.problems![0].line, 1);
});
test("check.h: tests for C fail one by one, and a crash is only one of them", () => {
  const dir = mkdtempSync(join(tmpdir(), "check-"));
  try {
    writeFileSync(
      join(dir, "t.c"),
      '#include "check.h"\nTEST(numbers_agree) { CHECK_EQ(2 + 2, 4); CHECK_EQ(2u, 2u); CHECK_NEAR(0.1 + 0.2, 0.3, 1e-12); }\nTEST(they_do_not) { printf("look\\n"); CHECK_EQ(2 + 2, 5); }\nTEST(words) { CHECK_STR("cat", "hat"); }\nTEST(it_crashes) { volatile int *p = 0; *p = 1; }\nTEST_WITHIN(it_hangs, 0.3) { for (;;) ; }\nTEST(a_condition) { int x = 3; CHECK(x > 5); }\n',
    );
    mkdirSync(join(dir, "o"));
    execFileSync("gcc", [
      "-Wall",
      "-Wextra",
      "-Werror",
      "-Wno-unused-function",
      "-I" + join(root, "native/include"),
      "-o",
      join(dir, "t"),
      join(dir, "t.c"),
      "-lm",
    ]);
    try {
      execFileSync(join(dir, "t"), { env: { CHECK_OUT: join(dir, "out") } });
      assert.fail("it should not succeed");
    } catch (e: any) {
      assert.equal(e.status, 1);
    }
    const r = readFileSync(join(dir, "out"), "utf8")
      .trim()
      .split("\n")
      .map((l) => JSON.parse(l));
    assert.equal(r[0].count, 6);
    const by = Object.fromEntries(r.slice(1).map((x) => [x.test, x]));
    assert.equal(by.numbers_agree.ok, true);
    assert.deepEqual([by.they_do_not.why.got, by.they_do_not.why.want, by.they_do_not.out], ["4", "5", "look\n"]);
    assert.equal(by.words.why.got, "cat");
    assert.equal(by.it_crashes.signal, 11);
    assert.equal(by.it_hangs.late, true);
    assert.equal(by.a_condition.why.asserted, "x > 5");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
/** The processes that carry this in their surroundings, other than one. */
const holding = (mark: string, but: number) =>
  readdirSync("/proc").filter((p) => {
    try {
      return /^\d+$/.test(p) && Number(p) !== but && readFileSync(`/proc/${p}/environ`, "utf8").includes(mark);
    } catch {
      return false;
    }
  });
/** Seconds of the processor it has used, in hundredths. Nothing when it is gone by now. */
const used = (p: string) => {
  try {
    return Number(readFileSync(`/proc/${p}/stat`, "utf8").split(") ")[1].split(" ")[11]);
  } catch {
    return 0;
  }
};
async function until(what: string, f: () => boolean, ms = 15_000) {
  for (const end = Date.now() + ms * patience; !f(); await new Promise((r) => setTimeout(r, 100)))
    assert.ok(Date.now() < end, "waited in vain: " + what);
}
test("whoever runs a test may be killed: the test does not run on by itself", async (t) => {
  const own = await startDesk();
  t.after(own.stop);
  const id = (await own.api("POST", "/workspaces", { name: "Killed" })).data.id;
  const spin = "def test_spin():\n    while True:\n        pass\n";
  await own.api("POST", `/workspaces/${id}/files`, { do: "write", path: "", files: { "test_spin.py": spin } });
  const asked = own.api("POST", "/check/" + id, { path: "test_spin.py" }).catch(() => {});
  await until("the test in Python runs", () => holding(own.home, own.pid).some((p) => used(p) > 60));
  process.kill(own.pid, "SIGKILL");
  await asked;
  await until("nothing of it is left", () => !holding(own.home, own.pid).length);

  const dir = mkdtempSync(join(tmpdir(), "ocsr-spin-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  writeFileSync(join(dir, "t.c"), '#include "check.h"\nTEST_WITHIN(spins, 60) { for (volatile int i = 0;; i++) {} }\n');
  execFileSync("gcc", ["-w", "-I" + join(root, "native/include"), join(dir, "t.c"), "-lm", "-o", join(dir, "t")]);
  const p = spawn(join(dir, "t"), { stdio: "ignore" });
  const child = () => readFileSync(`/proc/${p.pid}/task/${p.pid}/children`, "utf8").trim();
  await until("the test in C runs", () => !!child() && used(child()) > 10);
  const it = child();
  p.kill("SIGKILL");
  await until("nothing of it is left", () => !existsSync("/proc/" + it));
});
