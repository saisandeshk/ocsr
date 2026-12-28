import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { Results } from "../server/modules/practice/kept.ts";
import { Store } from "../server/store.ts";
import { asks, differ, type Checked, type Kept } from "../shared/practice.ts";
import { patience, startDesk, root, type Desk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

const which = (tool: string) => (process.env.PATH ?? "").split(":").some((p) => existsSync(join(p, tool)));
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

test("where a number has to be about right, only what is far off is a difference", () => {
  const marked = (l: [string, boolean][]) => l.filter((p) => p[1]).map((p) => p[0]);
  const d = differ("[-3.0000000000010772, -0.9998999, 9.9e-05]", "about [-3.0, 2.0, 1.0]");
  assert.deepEqual(
    [marked(d.a), marked(d.b)],
    [
      ["-0.9998999", "9.9e-05"],
      ["2.0", "1.0"],
    ],
  );
  assert.equal(d.b.map((p) => p[0]).join(""), "about [-3.0, 2.0, 1.0]");
  assert.deepEqual(marked(differ("2.0001", "about 2.0").a), ["2.0001"], "when that is all there is, it is told");
  const n = differ("[nan,  0.]", "about [1.0, 0.0]");
  assert.deepEqual([marked(n.a), marked(n.b)], [["nan"], ["1.0"]], "numpy fills its columns with spaces");
});
test("a test that asks for more than 0.15 does not say that it expects 0.15", () => {
  assert.deepEqual(["==", undefined, ">", "<=", "!=", "in"].map(asks), [
    "Expected",
    "Expected",
    "More than",
    "At most",
    "Not",
    "In",
  ]);
});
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
  assert.ok(none.total >= 5);
  await write({
    [`${dir}/solution.py`]:
      "import numpy as np\n\ndef mse_loss(input, target, reduction='mean'):\n    e = (input - target) ** 2\n    return float(e.mean())\n",
  });
  const half = await check(`${dir}/solution.py`);
  const sum = half.results.find((r) => /^The sum/.test(r.name))!;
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
test("a problem with cases speaks Python, and leads into the tests and not into what runs them", async (t) => {
  if (!here) return t.skip();
  const dir = "practice/sheet-top-characters";
  const doc = (await d.api("GET", "/doc/trentorch/sheet-top-characters")).data;
  await write(Object.fromEntries(doc.files.map((f: any) => [`${dir}/${f.path}`, f.text])));
  await write({ [`${dir}/solution.py`]: "def top_characters(s, k):\n    return None\n" });
  const bad = (await check(`${dir}/solution.py`)).results.find((r) => r.ok === false && r.at)!;
  assert.equal(bad.got, "None");
  assert.match(bad.want!, /^\[\['\w', \d+\]/);
  assert.equal(bad.at?.path, `${dir}/tests.py`);
});
test("whoever is stuck in an exercise can see a solution, in the language it was written in", async (t) => {
  if (!here) return t.skip();
  await write({ "projects/words/count.py": "def words(text):\n    return []\n" });
  assert.equal((await d.api("GET", `/check/${w}?path=projects/words/count.py`)).data.solution, true);
  const own = (await d.api("GET", "/doc/desk/words/count/solution")).data.files;
  assert.deepEqual(
    own.map((f: any) => f.path),
    ["count.py"],
  );
  assert.match(own[0].text, /re\.findall/);
  const oser = (await d.api("GET", "/doc/oser/lru-cache/hash-table/solution")).data.files;
  assert.equal(oser[0].path, "hash-table.c");
  // One that is checked by its output alone, and for which we have written none.
  assert.equal((await d.api("GET", "/doc/oser/unix/cat/solution")).status, 404);
});
test("a small array stands in the call as one would type it, and the rows of a larger one under each other", async (t) => {
  if (!here) return t.skip();
  const loader = (await d.api("GET", "/doc/trentorch/linear-regression-mse-loss")).data.files.find(
    (f: any) => f.path === "_load.py",
  );
  if (!loader) return t.skip();
  await write({
    "rows/_load.py": loader.text,
    "rows/solution.py": "def twice(k, a):\n    return a\n",
    "rows/tests.py":
      "import numpy as np\nfrom _load import load_solution\ntwice = load_solution(__file__).twice\n\ndef test_small():\n    assert twice(7, np.eye(2)).sum() == 4\n\ndef test_large():\n    assert twice(7, a=np.arange(70.).reshape(7, 10)).sum() == 4\n\ndef test_many():\n    assert twice(1, [np.eye(2), np.zeros(3)]) is None\n",
  });
  const { results } = await check("rows/solution.py");
  const [small, large, many] = results.map((r) => r.call!);
  assert.equal(small, "twice(7, [[1., 0.], [0., 1.]])");
  const lines = large.split("\n");
  assert.deepEqual([lines[0], lines[1], lines.at(-1)], ["twice(", "  k=7,", ")"]);
  assert.match(lines[2], /^  a=\[\[ ?0\.,/);
  assert.equal(lines[3].indexOf("["), lines[2].indexOf("[") + 1);
  // The weights of a network: each array has a place of its own.
  assert.equal(many, "twice(1, [[[1., 0.], [0., 1.]], [0., 0., 0.]])");
  assert.equal(results[2].returned, "[\n  [[1., 0.],\n   [0., 1.]]   float64, shape (2, 2),\n  [0., 0., 0.],\n]");
});
test("what a test replaces in a solution is there again for the next one", async (t) => {
  if (!here) return t.skip();
  const loader = (await d.api("GET", "/doc/trentorch/linear-regression-mse-loss")).data.files.find(
    (f: any) => f.path === "_load.py",
  );
  if (!loader) return t.skip();
  await write({
    "patched/_load.py": loader.text,
    "patched/solution.py": "from math import floor\n\nRATE = 2\n\ndef down(x):\n    return floor(x) * RATE\n",
    "patched/tests.py":
      "from _load import load_solution\nsolution = load_solution(__file__)\n\ndef test_with_others(monkeypatch):\n    monkeypatch.setattr(solution, 'floor', lambda x: 5)\n    monkeypatch.setattr(solution, 'RATE', 10)\n    monkeypatch.setattr(solution, 'NEW', 1, raising=False)\n    assert solution.down(1.5) == 50\n\ndef test_as_it_was():\n    assert solution.down(1.5) == 2 and vars(solution)['RATE'] == 2 and not hasattr(solution, 'NEW')\n",
  });
  const r = await check("patched/solution.py");
  assert.deepEqual([r.passed, r.total], [2, 2], JSON.stringify(r.results));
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
  const broken = await check("mine/broken.py");
  assert.match(broken.broken!, /^`broken\.py` cannot be loaded yet\. SyntaxError: [^\n]+$/);
  assert.deepEqual([broken.problems![0].path, broken.problems![0].line], ["mine/broken.py", 1]);
  await write({ "mine/broken.py": "import math\n\nlimit = maths.inf\n" });
  const stops = await check("mine/broken.py");
  assert.match(stops.broken!, /NameError: name 'maths' is not defined/);
  assert.equal(stops.problems![0].line, 3);
  await write({ "mine/broken.py": "def g(): pass\n", "mine/test_broken.py": "from broken import f\n" });
  assert.equal((await check("mine/broken.py")).broken, "The tests ask for `f`, and `broken.py` has no such name.");
});
test("what a check said is kept with the text it was about", async () => {
  const kept = async (path: string) => (await d.api("GET", `/check/${w}?path=${path}`)).data.last as Kept | undefined;
  const code = "def half(x):\n    return x // 2\n";
  await write({
    "kept/half.py": code,
    "kept/test_half.py": "from half import half\n\ndef test_of_three():\n    assert half(3) == 1.5\n",
  });
  assert.equal(await kept("kept/half.py"), undefined, "it was never checked");
  const said = await check("kept/half.py");
  assert.equal(said.passed, 0);
  const last = (await kept("kept/half.py"))!;
  assert.equal(last.code, code);
  assert.ok(Date.now() - last.at < 120_000);
  assert.deepEqual([last.result.passed, last.result.total], [0, 1]);
  assert.deepEqual(
    last.result.results.map((r) => [r.name, r.got, r.want]),
    said.results.map((r) => [r.name, r.got, r.want]),
  );
  await write({ "kept/half.py": code.replace("//", "/") });
  assert.equal((await kept("kept/half.py"))!.code, code, "it says which text it was about, not what stands there now");
  await check("kept/half.py");
  const now = (await kept("kept/half.py"))!;
  assert.deepEqual([now.result.passed, now.code], [1, code.replace("//", "/")]);
});
test("little is kept of a check that said much, and only of so many exercises", () => {
  const store = new Store(":memory:");
  const results = new Results(store);
  const r = (n: number, text: string): Checked => ({
    path: "a.py",
    kind: "tests",
    ms: 1,
    passed: 0,
    total: n,
    results: Array.from({ length: n }, (_, i) => ({ id: `t${i}`, name: `t${i}`, ok: false, got: text })),
  });
  results.keep("w", "a.py", r(3, "x".repeat(1e6)), "a");
  const a = results.last("w", "a.py", {})!;
  assert.equal(a.result.results.length, 3);
  assert.equal(a.result.results[0].got!.length, 4001, "a long text is cut, and shows that it was");
  results.keep("w", "a.py", r(5000, "x".repeat(1000)), "b");
  assert.equal(
    results.last("w", "a.py", {}),
    undefined,
    "what is far too large is not kept, and what was known is not true any more",
  );
  assert.equal(results.last("w", "a.py", { ref: "another/exercise" }), undefined);
  for (let i = 0; i < 1000; i++) results.keep("w", `f${i}.py`, r(1, "no"), "c");
  const { n } = store.db.prepare("select count(*) n from checks").get() as { n: number };
  assert.ok(n >= 400 && n < 700, `${n} are kept`);
  assert.ok(results.last("w", "f999.py", {}), "the newest is one of them");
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
  const dir = scratch("check");
  try {
    writeFileSync(
      join(dir, "t.c"),
      '#include "check.h"\nTEST(numbers_agree) { CHECK_EQ(2 + 2, 4); CHECK_EQ(2u, 2u); CHECK_NEAR(0.1 + 0.2, 0.3, 1e-12); }\nTEST(they_do_not) { printf("look\\n"); CHECK_EQ(2 + 2, 5); }\nTEST(words) { CHECK_STR("cat", "hat"); }\nTEST(it_crashes) { volatile int *p = 0; *p = 1; }\nTEST_WITHIN(it_hangs, 0.3) { for (;;) ; }\nTEST(a_condition) { int x = 3; CHECK(x > 5); }\nTEST(places) { int row[3] = { 0 }, *none = NULL; CHECK_EQ(none, &row[2]); }\nTEST(other_places) { int row[3] = { 0 }; CHECK_EQ(&row[1], &row[2]); }\nTEST(no_place) { int row[3] = { 0 }; CHECK_EQ(&row[1], NULL); }\n',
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
    assert.equal(r[0].count, 9);
    const by = Object.fromEntries(r.slice(1).map((x) => [x.test, x]));
    assert.equal(by.numbers_agree.ok, true);
    assert.deepEqual([by.they_do_not.why.got, by.they_do_not.why.want, by.they_do_not.out], ["4", "5", "look\n"]);
    assert.equal(by.words.why.got, "cat");
    assert.equal(by.it_crashes.signal, 11);
    assert.equal(by.it_hangs.late, true);
    assert.equal(by.a_condition.why.asserted, "x > 5");
    // An address is another one every time. What the test wrote is what one can look for.
    assert.deepEqual(by.places.why, { line: 8, asserted: "none", op: "==", got: "NULL", want: "&row[2]" });
    assert.match(by.other_places.why.got, /^0x[0-9a-f]+$/);
    assert.match(by.other_places.why.want, /^&row\[2\] \(0x[0-9a-f]+\)$/);
    assert.equal(by.no_place.why.want, "NULL");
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
test("a solution that takes more and more memory is stopped, and so is what it starts; the next one is checked as ever", async () => {
  const d = await startDesk({ env: { OCSR_ROOM: "500000" } }); // kilobytes
  try {
    const { id } = (await d.api("POST", "/workspaces", { name: "Room" })).data;
    const put = (file: string, text: string) => d.api("PUT", `/workspaces/${id}/file/${file}`, { text });
    const check = async (text: string) => {
      await put("many.py", text);
      return (await d.api("POST", "/check/" + id, { path: "many.py" })).data as Checked;
    };
    await put(
      "test_many.py",
      "from many import many\n\n\ndef test_first():\n    assert True\n\n\ndef test_many():\n    assert many(3) == 3\n",
    );
    const grow = `import time

rows = []


def many(n):
    while True:
        rows.append("x" * (1 << 20) + str(len(rows)))
        time.sleep(0.001)
`;
    await put("grow.py", grow + "\n\nmany(1)\n");
    const starts = `import pathlib
import subprocess
import sys


def many(n):
    return subprocess.run([sys.executable, pathlib.Path(__file__).with_name("grow.py")]).returncode
`;
    for (const text of [grow, starts]) {
      const r = await check(text);
      assert.deepEqual([r.passed, r.total], [1, 2]);
      assert.match(r.results.at(-1)!.message!, /more memory than there is.*grows without end/);
    }
    const fine = await check("def many(n):\n    return n\n");
    assert.deepEqual([fine.passed, fine.total], [2, 2]);
  } finally {
    await d.stop();
  }
});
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

  const dir = scratch("ocsr-spin");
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
const told = (c: Checked) =>
  Object.fromEntries(
    c.results.map((r) => [r.name, r.ok === null ? "skipped" : r.ok ? "ok" : (r.want ?? r.error ?? "")]),
  );
test("tests in Rust: of a package, of a loose file and its modules, and one that ends the program", async (t) => {
  if (!which("cargo")) return t.skip("no cargo");
  const bank = `pub fn sum(a: i32, b: i32) -> i32 {
    a + b
}
pub fn nth(v: &[i32], i: usize) -> i32 {
    v[i]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn small_numbers() {
        assert_eq!(sum(1, 2), 3);
    }
    #[test]
    fn wrong_sum() {
        println!("about to");
        assert_eq!(sum(1, 2), 4, "adding");
    }
    #[test]
    fn past_the_end() {
        nth(&[1], 3);
    }
    #[test]
    #[ignore]
    fn later() {}
    #[test]
    fn leaves() {
        std::process::exit(3);
    }
}
`;
  const main = 'mod bank;\n\nfn main() {\n    println!("{} {}", bank::sum(1, 2), bank::nth(&[1], 0));\n}\n';
  await write({
    "pkg/Cargo.toml": '[package]\nname = "pkg"\nversion = "0.1.0"\nedition = "2024"\n',
    "pkg/src/main.rs": main,
    // Here the others have their answers when it ends the program, there they do not.
    "pkg/src/bank.rs": bank.replace(
      "std::process::exit(3)",
      "std::thread::sleep(std::time::Duration::from_millis(400)); std::process::exit(3)",
    ),
    "loose/main.rs": main,
    "loose/bank.rs": bank,
    "alone.rs": "fn main() {}\n",
  });
  assert.equal((await d.api("GET", `/check/${w}?path=alone.rs`)).data, null);
  assert.equal((await d.api("GET", `/check/${w}?path=pkg/src/main.rs`)).data.langs, true);
  for (const path of ["pkg/src/main.rs", "loose/bank.rs"]) {
    const c = await check(path);
    assert.deepEqual(told(c), {
      "Small numbers": "ok",
      "Wrong sum": "4",
      "Past the end": "Panic",
      Later: "skipped",
      Leaves: "",
    });
    const by = (name: string) => c.results.find((r) => r.name === name)!;
    const file = path.replace("main", "bank");
    assert.deepEqual([by("Wrong sum").got, by("Wrong sum").message, by("Wrong sum").out], ["3", "adding", "about to"]);
    assert.deepEqual(by("Wrong sum").at, { path: file, line: 19 });
    assert.deepEqual(by("Past the end").own, { path: file, line: 5 });
    assert.deepEqual(by("Past the end").at, { path: file, line: 22 });
    assert.match(by("Leaves").message!, /status 3/);
  }
  await write({ "loose/bank.rs": bank.replace("a + b", "a + c") });
  const broken = await check("loose/bank.rs");
  assert.equal(broken.broken, "It does not compile yet.");
  assert.equal(broken.problems![0].line, 2);
});
test("tests in Go: a table, a panic, one that is skipped, and an error in the code", async () => {
  await write({
    "go/sum.go": "package main\n\nfunc Sum(a, b int) int { return a + b }\n\nfunc main() { println(Sum(1, 2)) }\n",
    "go/other.go": "package main\n\nfunc main() {}\n",
    "go/sum_test.go": `package main

import "testing"

func TestSumOfTwo(t *testing.T) {
	for _, c := range []struct {
		name string
		a, b, want int
	}{{"small", 1, 2, 3}, {"below zero", -1, -2, -4}} {
		t.Run(c.name, func(t *testing.T) {
			if got := Sum(c.a, c.b); got != c.want {
				t.Errorf("Sum(%d, %d) = %d; want %d", c.a, c.b, got, c.want)
			}
		})
	}
}

func TestSkip(t *testing.T) { t.Skip("later") }

func TestPanics(t *testing.T) {
	var a []int
	_ = a[Sum(1, 2)]
}
`,
  });
  const c = await check("go/sum.go");
  assert.deepEqual(told(c), {
    "Sum of two: small": "ok",
    "Sum of two: below zero": "-4",
    Skip: "skipped",
    Panics: "Panic",
  });
  const wrong = c.results[1];
  assert.deepEqual([wrong.call, wrong.got, wrong.at], ["Sum(-1, -2)", "-3", { path: "go/sum_test.go", line: 12 }]);
  assert.equal(c.results[3].at!.line, 22);
  await write({ "go/sum.go": "package main\n\nfunc Sum(a, b int) int { return a + c }\n" });
  const broken = await check("go/sum_test.go");
  assert.equal(broken.broken, "It does not compile yet.");
  assert.equal(broken.problems![0].path, "go/sum.go");
});
test("tests in Zig: values, texts, one that is skipped, and a panic that leaves the rest undone", async () => {
  const f = (body: string) =>
    `const std = @import("std");\n\npub fn add(a: i32, b: i32) i32 {\n    return a + b;\n}\n${body}`;
  await write({
    "z.zig": f(`
test "small numbers" {
    try std.testing.expectEqual(3, add(1, 2));
}

test "wrong" {
    std.debug.print("hello\\n", .{});
    try std.testing.expectEqual(@as(i32, 5), add(1, 2));
}

test "later" {
    return error.SkipZigTest;
}

test add {
    try std.testing.expect(add(1, 1) == 3);
}

test "text" {
    try std.testing.expectEqualStrings("abc", "abd");
}

test "crash" {
    var i: usize = 2;
    _ = &i;
    const a = [_]i32{ 1, 2 };
    try std.testing.expectEqual(3, a[i]);
}

test "after" {}
`),
  });
  const c = await check("z.zig");
  assert.deepEqual(told(c), {
    "Small numbers": "ok",
    Wrong: "5",
    Later: "skipped",
    Add: "",
    Text: "abc",
    Crash: "Panic",
    "1 more": "skipped",
  });
  assert.deepEqual([c.results[1].got, c.results[1].out, c.results[1].at], ["3", "hello", { path: "z.zig", line: 13 }]);
  assert.equal(c.results[4].got, "abd");
  assert.equal(c.results[5].at!.line, 32);
  assert.deepEqual([c.passed, c.total], [1, 6]);
});
