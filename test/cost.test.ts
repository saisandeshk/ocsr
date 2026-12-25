// What every line costs: the counter's files read right, each instruction with the line that is to blame, and sentences that
// say no more than the numbers do. The rounds with real programs need valgrind, on the machine or among what the desk has got.
import assert from "node:assert/strict";
import { existsSync, readdirSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { delimiter, join } from "node:path";
import { after, before, describe, test } from "node:test";
import { stripVTControlCharacters } from "node:util";
import { change, long, loops, parts, say, share, short, time, walks } from "../client/src/features/cost/say.ts";
import { head } from "../server/modules/cost/index.ts";
import { place, read } from "../server/modules/cost/callgrind.ts";
import { read as readSpots } from "../server/modules/cost/spots.ts";
import { FAR, NEAR, plain, REFS, TIMES, TURNS, WORK, WRONG, type Cost, type Sum } from "../shared/cost.ts";
import type { RunState } from "../shared/types.ts";
import { startDesk, type Desk } from "./lib/desk.ts";

/* ── Reading ─────────────────────────────────────────────────────────────── */

// By hand, with every way there is to be short: names by number, places by distance, zeros that are left out.
const file = `# callgrind format
version: 1
positions: instr line
events: Ir Dr Dw I1mr D1mr D1mw ILmr DLmr DLmw Bc Bcm Bi Bim
desc: D1 cache: 32768 B, 64 B, 8-way associative
desc: LL cache: 1048576 B, 64 B, 16-way associative
summary: 246 60 7

ob=(1) /tmp/x/a
fl=(1) /w/a.cpp
fn=(1) main
0x1000 10 2
+4 +1 3 1 0 5
cfn=(2) f(int)
calls=2 0x1100 4
* * 40 10 1
+4 * 1
cob=(2) /lib/libc.so.6
cfi=(2) /build/malloc.c
cfn=(3) malloc
calls=7 0x9000 50
+4 +2 100 20 2 0 3 1
fi=(3) /usr/include/vector
0x2000 77 50 10 1 0 4 0 0 1 0 20 5
+4 78 6
fe=(1)
-8 13 4

fn=(2)
0x1100 5 30 10 1 0 0 0 0 0 0 8 1 2 1
-4 -1 10

ob=(2)
fl=(2)
fn=(3)
0x9000 50 100 20 2 0 3 1
`;
const own = (f: string) => (f.startsWith("/w/") ? f.slice(3) : null);
const lines = (c: { files: Cost["files"] }, f = "a.cpp") => Object.fromEntries(c.files[f] ?? []) as Record<string, Sum>;

test("the counter's file: names by number, places by distance, and what is left out", () => {
  const c = place(read(file), own);
  assert.deepEqual(c.near, { size: 32768, line: 64, ways: 8 });
  assert.deepEqual(c.far, { size: 1048576, line: 64, ways: 16 });
  // Everything but the calls: 2 + 3 + 1 + 50 + 6 + 4 + 30 + 10 + 100.
  assert.equal(c.total[WORK], 206);
  assert.deepEqual(lines(c), {
    4: [10, 0, 0, 0, 0, 0],
    5: [30, 11, 0, 0, 10, 2],
    10: [2, 0, 0, 0, 0, 0],
    11: [4, 1, 0, 0, 0, 0],
    13: [4, 0, 0, 0, 0, 0],
  });
  assert.equal(c.outside[WORK], 156);
  assert.equal(c.outside[NEAR], 8);
  const [main, f] = ["main", "f(int)"].map((n) => c.fns.find((x) => x.name === n)!);
  assert.deepEqual([main.self[WORK], main.all[WORK], main.calls], [66, 206, 0]);
  assert.deepEqual([f.self[WORK], f.calls, f.line], [40, 2, 4]);
  const calls = c.calls.map((k) => [c.fns[k.from].name, c.fns[k.to].name, k.line, k.count, k.all[WORK]]);
  assert.deepEqual(calls, [
    ["main", "f(int)", 11, 2, 40],
    ["main", "malloc", 13, 7, 100],
  ]);
});

test("an instruction belongs to the reader's innermost line, whatever was put into what", () => {
  const spots = readSpots(`0x0000000000002000
std::vector<int>::push_back(int&&)
/usr/include/vector:77 (discriminator 2)
helper(int)
/w/a.cpp:21
main
/w/a.cpp:12 (discriminator 1)
0x0000000000002004
std::vector<int>::push_back(int&&)
/usr/include/vector:78
main
/w/a.cpp:12
0x0000000000001000
main
/w/a.cpp:10
0x0000000000003000
??
??:0
`);
  assert.deepEqual([...spots.keys()], [0x2000, 0x2004, 0x1000]);
  const c = place(read(file), own, { object: "/tmp/x/a", spots });
  const by = lines(c);
  assert.equal(by[21][WORK], 50, "what push_back does in helper is helper's");
  assert.equal(by[12][WORK], 6, "and what it does in main is main's");
  const f = (n: string) => c.fns.find((x) => plain(x.name) === n)!;
  assert.deepEqual(f("helper").into, ["main"]);
  assert.equal(f("helper").calls, 0);
  assert.equal(f("helper").self[WORK], 50);
  assert.equal(f("main").self[WORK], 16);
  assert.equal(f("main").all[WORK], 206, "with all that was put into it");
  const put = c.calls.filter((k) => !k.count).map((k) => [c.fns[k.from].name, c.fns[k.to].name, k.line, k.all[WORK]]);
  assert.deepEqual(put, [
    ["main", "helper(int)", 12, 50],
    ["main", "std::vector<int>::push_back(int&&)", 12, 6],
    ["helper(int)", "std::vector<int>::push_back(int&&)", 21, 50],
  ]);
  assert.equal(Object.values(by).reduce((n, s) => n + s[WORK], 0) + c.outside[WORK], c.total[WORK]);
});

test("names as one would say them", () => {
  for (const [name, said] of Object.entries({
    "std::vector<int, std::allocator<int> >::push_back(int&&)": "std::vector::push_back",
    "int& std::vector<int, std::allocator<int> >::emplace_back<int>(int&&)": "std::vector::emplace_back",
    "main::{lambda(int, int)#1}::operator()(int, int) const": "main’s lambda",
    "Point::operator<(Point const&) const": "Point::operator<",
    "std::ostream& std::operator<< <std::char_traits<char> >(std::ostream&, char const*)": "std::operator<<",
    "Grid::operator()(int, int)": "Grid::operator()",
    "std::unique_ptr<Node, std::default_delete<Node> >::operator->() const": "std::unique_ptr::operator->",
    "S::operator int() const": "S::operator int",
    "(anonymous namespace)::helper(int)": "helper",
    "product.constprop.0": "product",
    "fib'2": "fib",
    __memcpy_avx_unaligned_erms: "memcpy",
    "sieve::main::{closure#0}": "sieve::main’s closure",
    "<alloc::vec::Vec<bool>>::extend_with": "Vec::extend_with",
    "<alloc::vec::Vec<T,A> as core::ops::index::Index<I>>::index": "Vec::index",
    "matrix::product::h0123456789abcdef": "matrix::product",
    "sum.collatz": "sum.collatz",
  }))
    assert.equal(plain(name), said);
});

test("a function is where its name is", () => {
  const source = ["static int", "twice(int x)", "{", "  return 2 * x;", "}", "", "int main(void) {", "  twice(1);"];
  assert.equal(head(source, "twice", 3), 2);
  assert.equal(head(source, "main", 7), 7);
  assert.equal(head(source, "gone", 4), 4);
  assert.equal(head(["count:", "  ret", "main:", "  call count"], "count", 2), 1);
  assert.equal(head(["fn largest<T: Ord>(v: &[T]) -> &T {", "    let mut best"], "x::largest::<i32>", 2), 1);
});

/* ── Saying ──────────────────────────────────────────────────────────────── */

test("the loops around a line, and how they walk through a table", () => {
  const source = [
    "int main(void) {",
    "  for (int i = 0; i < N; i++)",
    "    for (int j = 0; j < N; j++) {",
    "      int t = 0;",
    "      for (size_t k = 0; k < N; k++)",
    "        t += a[i][k] * b[k][j];",
    "      c[i][j] = t;",
    "    }",
    "}",
    "void other(void) {",
    "  x[0][1] = 2;",
  ];
  assert.deepEqual(
    loops(source, 6).map((l) => l.moves),
    ["k", "j", "i"],
  );
  assert.deepEqual(
    loops(source, 7).map((l) => l.moves),
    ["j", "i"],
  );
  assert.deepEqual(loops(source, 11), []);
  assert.deepEqual(loops(["for x in items:", "    if x:", "        f(x)"], 3), [{ line: 1, moves: "x" }]);
  assert.deepEqual(walks(source[5], "k"), [
    { what: "a[i][k]", way: "along" },
    { what: "b[k][j]", way: "across" },
  ]);
  assert.deepEqual(walks("s += grid->cell[i + 1][j];", "i"), [{ what: "grid->cell[i + 1][j]", way: "across" }]);
  assert.deepEqual(walks("s += d[i][i];", "i"), [], "both at once is neither");
});

const some = (files: Cost["files"], more: Partial<Cost> = {}): Cost => ({
  id: "1",
  path: "a.c",
  lang: "c",
  kind: "counts",
  opt: "-O1",
  near: { size: 32768, line: 64, ways: 8 },
  total: Object.values(files)
    .flat()
    .reduce((t, [, s]) => t.map((n, i) => n + s[i]), [0, 0, 0, 0, 0, 0]),
  outside: [0, 0, 0, 0, 0, 0],
  files,
  fns: [],
  calls: [],
  ...more,
});
test("a line in words: how much, how often, and why", () => {
  const source = [
    "for (int k = 0; k < n; k++)",
    "  t += b[k][j];",
    "if (x[i] > 3)",
    "  n++;",
    "int unused = 3;",
    "f();",
  ];
  const s = (n: Partial<Record<number, number>>): Sum => Array.from({ length: 6 }, (_, i) => n[i] ?? 0);
  const c = some({
    "a.c": [
      [1, s({ [WORK]: 3000, [TURNS]: 1000 })],
      [2, s({ [WORK]: 4000, [REFS]: 2000, [NEAR]: 1000, [FAR]: 900 })],
      [3, s({ [WORK]: 3000, [REFS]: 1000, [TURNS]: 1000, [WRONG]: 480 })],
      [6, s({ [WORK]: 1 })],
    ],
  });
  const none = [0, 0, 0, 0, 0, 0];
  c.fns = [{ name: "f", path: "a.c", line: 1, self: none, all: none, calls: 1 }];
  assert.deepEqual(say(c, "a.c", 2, source), [
    "4,000 instructions, 40% of all: 4 in each of 1,000 turns.",
    "It missed the first cache 1,000 times: every time around.",
    "While `k` moves, `b[k][j]` goes from row to row: each step jumps over a whole row, to a line of the cache that is not there. Along a row, one line of 64 bytes would serve several steps.",
    "Most of these came from memory itself, which takes about a hundred cycles each time.",
  ]);
  assert.match(say(c, "a.c", 3, source).join(" "), /guessed 1,000 times which way this goes, and one in 2 was wrong/);
  assert.match(say(c, "a.c", 5, source)[0], /left nothing of this line/);
  assert.deepEqual(say({ ...c, opt: "-O0" }, "a.c", 5, source), []);
  assert.deepEqual(say(c, "a.c", 6, source), ["1 instruction."]);
  assert.deepEqual(parts("While `k` moves"), [
    { text: "While ", code: false },
    { text: "k", code: true },
    { text: " moves", code: false },
  ]);
});
test("numbers for a narrow column and for a sentence", () => {
  assert.deepEqual([0, 9999, 12_345, 1_234_567, 2.5e9].map(short), ["0", "9,999", "12.3 k", "1.23 M", "2.50 G"]);
  assert.deepEqual([999_999, 1_234_567, 3e9].map(long), ["999,999", "1.23 million", "3 billion"]);
  assert.deepEqual([412, 15_400, 2_000_000, 3.21e9].map(time), ["412 ns", "15.4 µs", "2 ms", "3.21 s"]);
  assert.deepEqual([share(1, 0), share(999, 1000), share(1, 3), share(1, 100)], ["", "100%", "33%", "1.0%"]);
  assert.deepEqual(change(100, 800), { text: "−88%", better: true });
  assert.deepEqual(change(150, 100), { text: "+50%", better: false });
  assert.deepEqual(change(1000, 100), { text: "×10", better: false });
  assert.deepEqual([change(1000, 1001), change(10, 20), change(5, undefined)], [null, null, null]);
});

/* ── For real ────────────────────────────────────────────────────────────── */

describe("programs", () => {
  let d: Desk;
  let w = "";
  let ws: WebSocket;
  let text = "";
  let state: RunState | null = null;
  let wake = () => {};
  const cache = process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache");
  const there = () =>
    [...(process.env.PATH ?? "").split(delimiter), join(cache, "tools/libs/usr/bin")].some((p) =>
      existsSync(join(p, "valgrind")),
    );
  before(async () => {
    d = await startDesk();
    w = (await d.api("POST", "/workspaces", { name: "Cost" })).data.id;
    ws = new WebSocket(`${d.base.replace("http", "ws")}/ws/run/${w}`, {
      headers: { Authorization: "Bearer " + d.key },
    } as any);
    ws.binaryType = "arraybuffer";
    ws.onmessage = (e) => {
      if (typeof e.data !== "string") {
        text += Buffer.from(e.data as ArrayBuffer);
        return ws.send(JSON.stringify({ drawn: (e.data as ArrayBuffer).byteLength }));
      }
      const m = JSON.parse(e.data);
      if (m.state) state = m.state;
      wake();
    };
    await new Promise((go) => (ws.onopen = go));
  });
  after(async () => {
    ws?.close();
    await d?.stop();
  });
  const until = async (ok: () => boolean) => {
    for (const end = Date.now() + 60_000; !ok();) {
      assert.ok(Date.now() < end, "it took too long: " + JSON.stringify(state) + text);
      await new Promise<void>((go) => {
        wake = go;
        setTimeout(go, 100);
      });
    }
  };
  const start = async (path: string, source: string, options: object = {}) => {
    writeFileSync(join(d.home, "workspaces", w, path), source);
    text = "";
    state = null;
    ws.send(
      JSON.stringify({ do: "run", request: { path, options: { count: "book", ...options } }, cols: 90, rows: 20 }),
    );
  };
  const count = async (path: string, source: string, options: object = {}) => {
    await start(path, source, options);
    await until(() => state?.phase === "done");
    assert.ok(state!.cost, `nothing was counted: ${state!.message} ${text}`);
    const c: Cost = (await d.api("GET", "/cost/" + state!.cost)).data;
    const by = (f = path) => Object.fromEntries(c.files[f] ?? []) as Record<string, Sum>;
    for (const k of c.kind === "counts" ? [WORK, REFS, NEAR, FAR, TURNS, WRONG] : [TIMES])
      assert.equal(
        Object.values(c.files)
          .flat()
          .reduce((n, [, s]) => n + s[k], 0) + c.outside[k],
        c.total[k],
        "nothing is lost, and nothing counts twice",
      );
    return { c, by, end: state! };
  };

  test("C: along a row and across, and a function that is put into another", async (t) => {
    if (!there()) return t.skip("valgrind is not here");
    const { c, by, end } = await count(
      "a.c",
      `#include <stdio.h>
enum { N = 256 };
int a[N][N];
static long along(void) {
  long s = 0;
  for (int i = 0; i < N; i++)
    for (int j = 0; j < N; j++)
      s += a[i][j];
  return s;
}
static long across(void) {
  long s = 0;
  for (int j = 0; j < N; j++)
    for (int i = 0; i < N; i++)
      s += a[i][j];
  return s;
}
int main(void) { printf("%ld\\n", along() + across()); }
`,
      { opt: "-O1" },
    );
    assert.ok(end.ok, text);
    assert.match(text, /^0\r?$/m);
    assert.ok(Math.abs(by()[8][NEAR] - 65536 / 16) < 8, `along a row one in sixteen: ${by()[8]}`);
    assert.ok(by()[15][NEAR] > 65536 * 0.98, `across, every one: ${by()[15]}`);
    const f = (n: string) => c.fns.find((x) => x.name === n)!;
    assert.deepEqual([f("across").into, f("across").line, f("along").line], [["main"], 11, 4]);
    assert.ok(f("main").all[WORK] > f("across").all[WORK] + f("along").all[WORK]);
  });

  test("C++: what the library does for a line counts for that line", async (t) => {
    if (!there()) return t.skip("valgrind is not here");
    const { c, by } = await count(
      "b.cpp",
      `#include <algorithm>
#include <cstdio>
#include <vector>
__attribute__((noinline)) long total(const std::vector<int> &v) {
  long s = 0;
  for (int x : v)
    s += x;
  return s;
}
int main() {
  std::vector<int> v;
  for (int i = 0; i < 20000; i++)
    v.push_back(i * 7919 % 10007);
  std::sort(v.begin(), v.end(), [](int a, int b) { return a > b; });
  printf("%ld\\n", total(v));
}
`,
      { opt: "-O2", flags: "-fno-tree-vectorize" }, // several at a time would be fewer turns
    );
    assert.ok(by()[13][WORK] >= 20000 * 5, `push_back is on its line: ${by()[13]}`);
    assert.ok(by()[6][TURNS] >= 20000 && by()[7][WORK] >= 20000, "a loop over a vector has its turns");
    assert.ok(by()[14][WRONG] > 5000, "and the comparisons of the sorting are the lambda's");
    const total = c.fns.find((x) => plain(x.name) === "total")!;
    assert.deepEqual(
      [total.path, total.line, total.calls],
      ["b.cpp", 4, 1],
      "it is the reader's, though it begins in <vector>",
    );
  });

  test("assembly: labels are functions", async (t) => {
    if (!there()) return t.skip("valgrind is not here");
    const { c, by } = await count(
      "c.s",
      "\t.globl main\n\t.text\nstep:\n\tinc %eax\n\tret\nmain:\n\tmov $1000, %ecx\n\txor %eax, %eax\n.again:\n\tcall step\n\tdec %ecx\n\tjnz .again\n\txor %eax, %eax\n\tret\n",
    );
    assert.deepEqual([by()[4][WORK], by()[12][TURNS]], [1000, 1000]);
    assert.deepEqual(
      c.fns
        .filter((x) => x.path)
        .map((x) => [x.name, x.line, x.calls])
        .sort(),
      [
        ["main", 6, 1],
        ["step", 3, 1000],
      ],
    );
  });

  test("a program that is stopped, and one that crashes, have cost something too", async (t) => {
    if (!there()) return t.skip("valgrind is not here");
    const crash = await count(
      "d.c",
      "int main(void) {\n  int *p = 0;\n  for (int i = 0; i < 1000; i++)\n    ;\n  return *p;\n}\n",
    );
    assert.equal(crash.end.signal, "SIGSEGV");
    assert.ok(crash.by()[3][TURNS] >= 1000);
    await start("e.c", "int main(void) {\n  volatile long n = 0;\n  for (;;)\n    n++;\n}\n");
    await until(() => state?.phase === "running");
    await new Promise((go) => setTimeout(go, 1200));
    ws.send(JSON.stringify({ do: "stop" }));
    await until(() => state?.phase === "done");
    assert.ok(state!.cost, JSON.stringify(state));
    const c: Cost = (await d.api("GET", "/cost/" + state!.cost)).data;
    assert.ok((Object.fromEntries(c.files["e.c"])[4]?.[WORK] ?? 0) > 1000);
  });

  test("Python: how often and how long, with generators, threads, an exception and a module", async () => {
    const { c, by, end } = await count(
      "f.py",
      `import threading
import time


def three():
    for i in range(3):
        yield i


def slow(n):
    time.sleep(n)


def main():
    for i in three():
        slow(0.01)
    t = threading.Thread(target=slow, args=(0.0,))
    t.start()
    t.join()
    raise SystemExit(3)


main()
`,
    );
    assert.equal(end.code, 3, text);
    assert.equal(c.kind, "times");
    assert.deepEqual([by()[7][TIMES], by()[11][TIMES], by()[16][TIMES], by()[15][TIMES]], [3, 4, 3, 4]);
    assert.ok(by()[11][1] > 30e6, "the time of what a library does counts for the line that asked for it");
    assert.ok(by()[16][1] < 5e6, "and the caller has its own");
    const f = (n: string) => c.fns.find((x) => x.name === n)!;
    assert.deepEqual([f("three").calls, f("slow").calls], [1, 4], "going on is no call");
    const link = c.calls.find((k) => c.fns[k.from].name === "main" && c.fns[k.to].name === "slow")!;
    assert.deepEqual([link.line, link.count], [16, 3]);
    // An exception reads as it would without the counter.
    const wrong = await count("g.py", "def f(x):\n    return 1 / x\n\n\nf(0)\n");
    assert.equal(wrong.end.code, 1);
    assert.match(stripVTControlCharacters(text), /line 5, in <module>[\s\S]*line 2, in f[\s\S]*ZeroDivisionError/);
    assert.doesNotMatch(text, /lines\.py|runpy/);
  });

  test("Python: one that does not end is stopped, and what it did is there", async () => {
    await start("h.py", "n = 0\nwhile True:\n    n += 1\n");
    await until(() => state?.phase === "running");
    await new Promise((go) => setTimeout(go, 800));
    ws.send(JSON.stringify({ do: "stop" }));
    await until(() => state?.phase === "done");
    assert.ok(state!.cost, JSON.stringify(state) + text);
    const c: Cost = (await d.api("GET", "/cost/" + state!.cost)).data;
    assert.ok(Object.fromEntries(c.files["h.py"])[3][TIMES] > 1000);
  });

  test("a result that is not there any more is said to be so", async () => {
    assert.equal((await d.api("GET", "/cost/..%2f..%2fetc")).status, 404);
    assert.equal((await d.api("GET", "/cost/0123")).status, 404);
    // Other tests count at the same time, into the same folder. What is there while they do is gone soon.
    const left = () => readdirSync(join(cache, "run/cost")).filter((f) => !f.endsWith(".json"));
    const mine = left();
    await until(() => !left().some((f) => mine.includes(f)));
  });
});
