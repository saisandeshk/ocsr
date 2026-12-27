// The tests we wrote for exercises are held to their own standard: the reference solution passes all of them, every
// typical mistake beside it (reference/wrong-*) is caught, and what the exercise begins with builds but does not pass.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { delimiter, extname, join, relative } from "node:path";
import { after, before, describe, it, test } from "node:test";
import { exercises, patience, root, startDesk, type Desk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

const all = join(root, "content/tests");
const found: string[] = [];
const only = process.env.ONLY;
// PART=2/3: every third exercise, from the second on. They take minutes, and the parts can run beside each other.
const [part, parts] = (process.env.PART ?? "1/1").split("/").map(Number);
const noRust = !process.env.PATH?.split(delimiter).some((d) => existsSync(join(d, "rustc"))) && "no rustc";
const look = (dir: string) => {
  for (const e of readdirSync(dir, { withFileTypes: true }))
    if (e.isDirectory()) {
      if (e.name === "reference") found.push(dir);
      else look(join(dir, e.name));
    }
};
if (existsSync(all)) look(all);
let d: Desk;
before(async () => {
  d = await startDesk();
  assert.ok(await exercises(d), "the exercises can be fetched");
});
after(() => d.stop());

/** Checks a text as the answer to an exercise, in a workspace of its own. */
async function check(ref: string, text: string, ext: string, beside: string[]) {
  const [, project, step] = ref.split("/");
  const ws = (await d.api("POST", "/workspaces", { name: ref })).data.id;
  const path = step ? `projects/${project}/${step}${ext}` : `projects/${project}/main${ext}`;
  for (const f of beside)
    await d.api("PUT", `/workspaces/${ws}/file/projects/${project}/${f.split("/").pop()}`, {
      text: readFileSync(f, "utf8"),
    });
  await d.api("PUT", `/workspaces/${ws}/file/${path}`, { text });
  const r = await d.api("POST", `/check/${ws}`, { path });
  assert.equal(r.status, 200, r.data.error);
  await d.api("DELETE", `/workspaces/${ws}`);
  return r.data;
}
const told = (r: any) =>
  r.broken
    ? `${r.broken} ${JSON.stringify(r.problems?.[0]?.message ?? "")}`
    : r.results
        .filter((x: any) => x.ok === false)
        .map((x: any) => `${x.name}: ${x.message ?? x.asserted ?? `${x.got} instead of ${x.want}`}`)
        .join("; ");

test("heap.h: a mistake with memory ends the test and says what it was", { skip: !!only }, () => {
  const dir = scratch("heap");
  const says: Record<string, [string, string]> = {
    past_the_end: [
      "char *p = malloc(5); p[5] = 1; free(p);",
      "Something was written behind the end of a block of 5 bytes.",
    ],
    twice: ["char *p = malloc(5), *volatile q = p; free(p); free(q);", "A block of 5 bytes was freed twice."],
    inside: [
      "char *volatile p = malloc(5); free(p + 1);",
      "free or realloc was given an address inside a block, not its start.",
    ],
    after_free: [
      "char *volatile p = malloc(5); free(p); p[1] = 1; heap_check();",
      "A block of 5 bytes was written to after it was freed.",
    ],
    stale: [
      "char *volatile p = malloc(4), *volatile old = p; p = realloc(p, 5); CHECK(p != old); CHECK_EQ((unsigned char)old[0], 0xDD);",
      "",
    ],
    all_is_well: [
      'long held = heap.held; void *p = aligned_alloc(64, 100), *q; CHECK_EQ((uintptr_t)p % 64, 0); CHECK(!posix_memalign(&q, 256, 1)); q = realloc(q, 9000); free(p); free(q); free(strdup("x")); p = calloc(3, 3); CHECK_MEM(p, "\\0\\0\\0\\0\\0\\0\\0\\0", 9); free(p); CHECK_EQ(heap.held, held); heap_check();',
      "",
    ],
    refused: [
      "heap.grants = 1; char *p = malloc(1); CHECK(p != NULL); CHECK(malloc(1) == NULL); CHECK(realloc(p, 2) == NULL); *p = 1; heap.grants = -1; free(p);",
      "",
    ],
    the_edge: ['char *p = at_the_edge("abc", 3); CHECK_MEM(p, "abc", 3); *(volatile char *)(p + 3);', "SIGSEGV"],
  };
  try {
    writeFileSync(
      join(dir, "t.c"),
      '#include "check.h"\n#include "heap.h"\n' +
        Object.entries(says)
          .map(([k, [code]]) => `TEST(${k}) { ${code} }\n`)
          .join(""),
    );
    execFileSync("gcc", [
      "-std=gnu17",
      "-Wall",
      "-Wextra",
      "-Wno-unused-function",
      "-Wno-unused-value",
      "-Wno-use-after-free",
      "-Wno-free-nonheap-object",
      "-Werror",
      "-I" + join(root, "native/include"),
      "-o",
      join(dir, "t"),
      join(dir, "t.c"),
      "-lm",
    ]);
    try {
      execFileSync(join(dir, "t"), { env: { CHECK_OUT: join(dir, "out") }, stdio: "ignore" });
    } catch {}
    const r = readFileSync(join(dir, "out"), "utf8")
      .trim()
      .split("\n")
      .slice(1)
      .map((l) => JSON.parse(l));
    assert.equal(r.length, Object.keys(says).length);
    for (const t of r) {
      const want = says[t.test][1];
      if (!want) assert.ok(t.ok, `${t.test}: ${JSON.stringify(t.why)} ${t.out}`);
      else if (want === "SIGSEGV") assert.equal(t.signal, 11);
      else {
        assert.equal(t.signal, 6, t.test);
        assert.equal(t.out.trim(), want);
      }
    }
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("check.rs: whatever goes wrong in Rust, each test says what it was", { skip: !!only || noRust }, async () => {
  const ref = "oser/rust-practice/longest";
  const good = readFileSync(join(all, ref, "reference/solution.rs"), "utf8");
  const begins = (body: string) =>
    `//! Mine.\nfn longest(text: &str) -> Option<&str> {\n    ${body}\n}\nfn main() {}\n`;
  const of = (text: string) => check(ref, text, ".rs", []);
  const [paths, syntax, missing, type, panics, exits, deep, endless] = await Promise.all(
    [
      good.replace("longest(&text)", "crate::longest(&text)"),
      good.replace("best.map", "best.mop"),
      "fn main() {}\n",
      "fn longest(text: &str) -> usize {\n    text.len()\n}\nfn main() {}\n",
      begins('println!("so far"); assert_eq!(text, "?"); None'),
      begins("std::process::exit(text.len() as i32 * 0)"),
      begins("if text.len() > 9000 { None } else { longest(text).or(Some(text)) }"),
      begins('while text == "fox" {} None'),
    ].map(of),
  );
  assert.equal(told(paths), "");
  assert.match(syntax.broken, /does not compile/);
  assert.equal(syntax.problems[0].path, "projects/rust-practice/longest.rs");
  assert.match(syntax.problems[0].message, /mop/);
  assert.match(missing.broken, /cannot find function `longest`/);
  assert.match(type.broken, /The tests cannot use your file yet: .*usize/);
  const [p] = panics.results;
  assert.deepEqual([p.error, p.own.line, p.out.trim()], ["Panic", 3, "so far"]);
  assert.match(p.message, /left: "a green fox"\n +right: "\?"/);
  assert.match(exits.results[0].message, /ended the program with status 0/);
  assert.equal(exits.results[0].ok, false);
  assert.equal(deep.results[0].error, "Stack overflow");
  assert.match(endless.results[1].message, /did not come to an end/);
});

describe("each exercise", { concurrency: 4 }, () => {
  for (const dir of found.sort().filter((_, i) => i % parts === part - 1)) {
    const ref = relative(all, dir);
    if (only && !ref.includes(only)) continue;
    it(ref, { skip: existsSync(join(dir, "tests.rs")) && noRust }, async (t) => {
      assert.ok(existsSync(join(dir, "about.md")), "about.md says what the tests expect");
      for (const code of readFileSync(join(dir, "about.md"), "utf8").matchAll(/^```[\s\S]*?^```/gm))
        for (const line of code[0].split("\n"))
          assert.ok(line.length <= 78, `about.md has a line that does not fit beside the editor: ${line}`);
      const files = readdirSync(join(dir, "reference"));
      const good = files.filter((f) => /^solution\.\w+$/.test(f));
      const beside = files.filter((f) => !/^(solution|wrong-)/.test(f)).map((f) => join(dir, "reference", f));
      assert.ok(good.length, "a reference solution");
      for (const f of good) {
        const ext = extname(f);
        const r = await check(ref, readFileSync(join(dir, "reference", f), "utf8"), ext, beside);
        if (r.missing?.includes("torch")) return t.skip("no PyTorch");
        assert.equal(told(r), "", `${f} passes`);
        assert.ok(r.total >= 3, `${r.total} tests are too few`);
        // One that trains a network takes some five seconds by itself, and several times that beside all the others.
        const trains =
          existsSync(join(dir, "tests.py")) && /^import torch/m.test(readFileSync(join(dir, "tests.py"), "utf8"));
        assert.ok(r.ms < (trains ? 45_000 : 15_000) * patience, `it takes ${Math.round(r.ms)} ms`);
        const wrong = files.filter((x) => x.startsWith("wrong-") && extname(x) === ext);
        assert.ok(wrong.length >= 2, "at least two typical mistakes to catch");
        await Promise.all(
          wrong.map(async (w) => {
            // A solution that is right passes every time. One that is wrong about time may slip through on a busy machine.
            for (let left = 2 * patience; ; left--) {
              const x = await check(ref, readFileSync(join(dir, "reference", w), "utf8"), ext, beside);
              assert.ok(!x.broken, `${w} builds: ${told(x)}`);
              if (x.passed < x.total) break;
              assert.ok(left, `${w} is caught`);
            }
          }),
        );
        const start = join(dir, "start" + ext);
        if (existsSync(start)) {
          for (const line of readFileSync(start, "utf8").split("\n"))
            assert.ok(line.length <= 104, `the starter has a line that is too long: ${line}`);
          const s = await check(ref, readFileSync(start, "utf8"), ext, beside);
          assert.ok(!s.broken, `the starter builds: ${told(s)}`);
          assert.ok(s.passed < s.total, "the starter does not pass yet");
        }
      }
    });
  }
});
