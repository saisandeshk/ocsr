// The time machine: what it records must be what happened, and the program must not notice.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { check, find, record, recordPy, zig } from "./lib/record.ts";
import { NativeTimeline } from "../shared/trace/native.ts";
import { ObjectTimeline } from "../shared/trace/objects.ts";
import { exercises, root, startDesk, type Desk } from "./lib/desk.ts";

const text = (name: string) => readFileSync(join(root, "test/trace", name), "utf8");
const said = (t: any, error = false) =>
  t
    .printedBefore(Infinity)
    .filter((o: any) => o.error === error)
    .map((o: any) => o.text)
    .join("");

const has = (what: string) => spawnSync(what, ["--version"]).status === 0;
const avx = /\bavx2\b/.test(readFileSync("/proc/cpuinfo", "utf8"));
// Not every kernel says which pages of memory were written. Without that the recorder compares all of it, and says the same.
// A compiler that may use wide registers lays out frames in other ways. Some systems do so without being asked.
for (const [how, o, skip] of [
  ["", {}, false],
  [", also when the kernel does not help", { env: { OCSR_TRACE_UNMARKED: "1" } }, false],
  [", also with AVX", { options: { flags: "-march=x86-64-v3" } }, !avx],
] as const) {
  test("C: every kind of value reads as the program prints it" + how, { skip }, async () => {
    const { t } = await record({ "types.c": text("types.c") }, { args: ["first"], ...o });
    const c = check(t);
    assert.deepEqual(c.different, []);
    assert.ok(c.equal > 80, `${c.equal} values`);
    assert.equal(t.ending?.code, 0);
  });
  test("C++: containers, smart pointers, references, lambdas and templates too" + how, { skip }, async () => {
    const { t } = await record({ "types.cpp": text("types.cpp") }, o);
    const c = check(t);
    assert.deepEqual(c.different, []);
    assert.ok(c.equal > 40, `${c.equal} values`);
  });
  test(
    "C: every shape of a frame, for the function that runs and for those waiting for it" + how,
    { skip },
    async () => {
      const { t } = await record({ "frames.c": text("frames.c") }, o);
      const c = check(t);
      assert.deepEqual(c.different, []);
      assert.equal(c.equal, 28);
      const leaves = [...t.stops].map((n) => t.state(n)).filter((s) => s.frames[0].name === "leaf" && s.line === 10);
      const waiting = leaves.map((s) => [
        s.frames[1].name,
        ...["a", "n", "g", "s.part[4]", "wide[1]", "any[4]", "pages[1]", "many[3]", "all.part[3]", "names[7]"]
          .map((name) => [name, find(s, name, 1)])
          .filter(([, v]) => v)
          .map(([name, v]) => `${name}=${(v as any).num ?? (v as any).text}`),
        `${s.frames.length} frames`,
      ]);
      assert.deepEqual(
        waiting.map((w) => w.join(" ")),
        [
          "passed a=1 g=8 s.part[4]=50 3 frames",
          "rounded a=1 g=7 s.part[4]=50 wide[1]=2 3 frames",
          "counted n=5 g=7 wide[1]=7 any[4]=48 3 frames",
          "paged a=11 pages[1]=12 3 frames",
          "looped a=12 many[3]=12 3 frames",
          'zeroed a=13 all.part[3]=13 names[7]="hal" 3 frames',
        ],
      );
    },
  );
}
test("Rust: ownership, enums and the collections read the way Rust writes them", async (t_) => {
  const source = text("types.rs");
  let t;
  try {
    ({ t } = await record({ "types.rs": source }));
  } catch (e: any) {
    if (/not installed/.test(e.message)) return t_.skip("Rust is not here");
    throw e;
  }
  const at = source.split("\n").findIndex((l) => l.includes("println!")) + 1;
  const s = t.state(t.stops.find((k) => t.line(k) === at)!);
  const is = (name: string, text: string) => assert.equal(find(s, name, s.frames.length - 1)?.text, text, name);
  assert.equal(s.frames.at(-1)!.name, "main", "without the name of the crate");
  is("v", "[1, 2, 3]");
  is("name", '"ada"');
  is("part", '"da"');
  is("slice", "[2, 3]");
  is("shapes", "[Dot, Circle(2), Rect {w: 2, h: 5}]");
  is("ages", '{"bob": 7}');
  is("seen", "{4}");
  is("queue", "[1, 2, 3]");
  is("maybe", "Some(4)");
  is("nothing", "None");
  is("fine", "Ok(3)");
  is("pair", "(1, 'z', true)");
  is("nested", "[[1], [2, 3]]");
  const sorted = find(s, "sorted", s.frames.length - 1)!;
  assert.equal(sorted.total, 40);
  assert.deepEqual(
    sorted.items!.slice(0, 3).map((x) => x.text),
    ["0: 'a'", "1: 'b'", "2: 'c'"],
  );
  assert.equal(sorted.items!.at(-1)!.text, "39: 'n'");
  const list = find(s, "list", s.frames.length - 1)!;
  assert.equal(list.kind, "pointer");
  assert.equal(list.to?.state, "ok");
  assert.equal(find(s, "shared", s.frames.length - 1)?.to?.id, find(s, "again", s.frames.length - 1)?.to?.id);
});
/** What the first frame shows at the last stop on a line. */
const at = (t: any, line: number, name?: string) => {
  const n = [...t.stops].findLast((x: number) => t.line(x) === line && (!name || t.call(x).name === name));
  assert.ok(n !== undefined, `it never stood on line ${line}`);
  return Object.fromEntries(t.state(n).frames[0].vars.map((v: any) => [v.name, (v.set ? "" : "? ") + v.text]));
};
test("C++: pointers to members, enums of 64 bits, flags, packed fields and what a lambda has captured", async () => {
  const { t } = await record({
    "m.cpp": `#include <cstdint>
struct Shape { double w, h; double area() const { return w * h; } virtual double edge() { return w; } virtual ~Shape() {} };
enum class Big : uint64_t { First = 0x8000000000000001ull, Second = 0x8000000000000002ull };
enum Flags : unsigned { A = 1, B = 2, Top = 0x80000000u };
struct __attribute__((packed)) Tight { unsigned a : 3; unsigned long b : 40; int c : 21; };
int main() {
  double Shape::*part = &Shape::h, Shape::*none = nullptr;
  double (Shape::*what)() const = &Shape::area;
  double (Shape::*later)() = &Shape::edge;
  Big big = Big::Second;
  Flags flags = Flags(A | Top);
  Tight tight{5, 1ul << 39, -7};
  int near = 3, far = 4;
  auto both = [near, &far](int x) {
    int sum = near + far + x;
    return sum;
  };
  return part && what && later && !none && flags && big != Big::First && tight.a ? both(2) : 0;
}
`,
  });
  const main = at(t, 18);
  assert.equal(main.part, "&Shape::h");
  assert.equal(main.none, "NULL");
  assert.equal(main.what, "&Shape::area");
  assert.equal(main.later, "virtual function 1 of Shape");
  assert.equal(main.big, "Second");
  assert.equal(main.flags, "A | Top");
  assert.equal(main.tight, "{a: 5, b: 549755813888, c: -7}");
  assert.deepEqual(at(t, 15), { x: "2", near: "3", far: "4" });
});
test("C: what the library calls back stands in the right line, and room for an array is not yet a value", async () => {
  const { t } = await record({
    "q.c": `#include <stdlib.h>
static int less(const void *a, const void *b) {
  return *(const int *)a - *(const int *)b;
}
static int sorted(int n) {
  int row[n];
  for (int i = 0; i < n; i++)
    row[i] = n - i;
  qsort(row, n, sizeof row[0], less);
  return row[0];
}
int main(void) {
  return sorted(5);
}
`,
  });
  const first = [...t.stops].find((n) => t.line(n) === 7)!;
  assert.equal(find(t.state(first), "row").text, "[?, ?, ?, ?, ?]");
  const inside = [...t.stops].filter((n) => t.call(n).name === "less").map((n) => t.state(n).frames.map((f) => f.line));
  assert.ok(inside.length > 6);
  assert.ok(
    inside.every((lines) => lines.length === 3 && lines[1] === 9 && lines[2] === 13),
    JSON.stringify(inside),
  );
  assert.equal(t.calls.filter((c) => c.name === "sorted").length, 1);
});
test(
  "Rust: the right case of an enum, and what is handed over by a hidden pointer",
  { skip: !has("rustc") },
  async () => {
    const { t } = await record({
      "e.rs": `#[derive(Clone)]
enum Token { Number(f64), Name(String), Op { sign: char, power: u8 }, End }
fn weigh(token: Token, extra: String) -> usize {
    match &token {
        Token::Number(_) => 1,
        Token::Name(s) => s.len() + extra.len(),
        Token::Op { power, .. } => *power as usize,
        Token::End => 0,
    }
}
fn parse(text: &str) -> Result<i32, String> {
    let n: i32 = text.parse().map_err(|_| format!("bad {text}"))?;
    Ok(n)
}
fn main() {
    let small: i8 = -5;
    let all = vec![Token::Op { sign: '+', power: 2 }, Token::End, Token::Name(String::from("ab")), Token::Number(1.5)];
    let some = [1, 2, 3];
    let total: usize = all.iter().map(|t| weigh(t.clone(), String::from("xyz"))).sum();
    let bad = parse("1x");
    println!("{} {} {:?} {}", small, total, bad, some.len());
}
`,
    });
    const main = at(t, 21);
    assert.equal(main.small, "-5");
    assert.equal(main.all, `[Op {sign: '+', power: 2}, End, Name("ab"), Number(1.5)]`);
    assert.equal(main.bad, `Err("bad 1x")`);
    const inside = at(t, 6);
    assert.equal(inside.token, `Name("ab")`);
    assert.equal(inside.extra, `"xyz"`);
    assert.equal(find(t.state(t.stops.at(-1)!), "some").type, "[i32; 3]");
  },
);
test(
  "Zig: optionals, errors, tagged unions and what is undefined read the way Zig writes them",
  { skip: !zig },
  async () => {
    const { t } = await record(
      {
        "z.zig": `const std = @import("std");
const Token = union(enum) { number: f64, name: []const u8, op: struct { sign: u8, power: u4 }, end };
fn first(all: []const i32) error{Empty}!i32 {
    if (all.len == 0) return error.Empty;
    return all[0];
}
fn weigh(token: Token) usize {
    return switch (token) {
        .name => |s| s.len,
        else => 1,
    };
}
pub fn main() void {
    var numbers = [_]i32{ 4, 2 };
    var maybe: ?i32 = null;
    const nothing: ?*i32 = null;
    maybe = 5;
    const good = first(&numbers);
    const bad = first(numbers[0..0]);
    const text = "hello";
    var grid: [2][2]u8 = undefined;
    grid[0][0] = 7;
    var tokens = [_]Token{ .end, .{ .name = "abc" }, .{ .number = 1.5 } };
    var sum: usize = 0;
    for (&tokens) |t| sum += weigh(t);
    numbers[0] += 1;
    std.debug.print("{} {any} {any} {any} {any} {s} {any}\\n", .{ sum, maybe, nothing, good, bad, text, grid[0][0] });
}
`,
      },
      { options: { flags: "-fllvm" } },
    );
    const main = at(t, 27, "main");
    assert.equal(main.maybe, "5");
    assert.equal(main.good, "4");
    assert.equal(main.bad, "error.Empty");
    assert.equal(main.text, `"hello"`);
    assert.equal(main.grid, "[[7, ?], [?, ?]]");
    assert.equal(main.tokens, `[end, name("abc"), number(1.5)]`);
    assert.equal(at(t, 8).token, "number(1.5)");
  },
);
test("who wrote it: the line that stored a value, not the one before or after", async () => {
  const source = text("who.c");
  const lines = source.split("\n");
  const { t } = await record({ "who.c": source });
  const last = t.state(t.length - 1);
  const wrong: string[] = [];
  lines.forEach((l, i) => {
    const m = /\/\/ last: (.+)$/.exec(l);
    if (!m) return;
    for (const name of m[1].split(",").map((s) => s.trim())) {
      const v = find(last, name, last.frames.length - 1);
      const w = v && t.lastWrite(v.place, t.length - 1);
      if (w === null || w === undefined || t.line(w) !== i + 1)
        wrong.push(`${name}: line ${i + 1}, said ${w === null || w === undefined ? "nothing" : t.line(w)}`);
    }
  });
  assert.deepEqual(wrong, []);
});
test("a crash ends the recording at the crash, with the state that caused it", async () => {
  const { t } = await record({
    "a.c":
      '#include <stdio.h>\nstruct node { int value; struct node *next; };\nint main(void) {\n  struct node n = { 7, NULL }, *p = &n;\n  while (1) {\n    p = p->next;\n    printf("%d\\n", p->value);\n  }\n}\n',
  });
  const s = t.state(t.stops.at(-1)!);
  const crash = t.events.find((e) => e.kind === "crash");
  assert.equal(t.ending?.signal, "SIGSEGV");
  assert.match(crash!.text, /NULL/);
  assert.equal(s.line, 7);
  assert.equal(find(s, "p")?.text, "NULL");
});
test("the heap: what is freed shows as freed, and a pointer to it dangles", async () => {
  const { t } = await record({
    "a.c":
      "#include <stdlib.h>\nint main(void) {\n  int *a = malloc(3 * sizeof *a);\n  a[0] = 4;\n  a[1] = 5;\n  int *end = a + 3;\n  free(a);\n  a = NULL;\n  return end == NULL;\n}\n",
  });
  const at = (line: number) => t.state(t.stops.find((n) => t.line(n) === line)!);
  const held = at(6);
  const gone = at(8);
  const later = at(9);
  assert.equal(held.objects.find((o) => o.where === "heap")?.value.text, "[4, 5, ?]");
  assert.equal(find(at(7), "end")?.to?.state, "end");
  assert.equal(find(gone, "a")?.to?.state, "freed");
  assert.ok(gone.objects.some((o) => o.freed));
  assert.equal(find(later, "a")?.to?.state, "null");
  assert.equal(t.leaks().length, 0);
});
test("what was never freed is told by the line that asked for it, copies of texts and `new` included", async () => {
  const c = await record({
    "a.c":
      '#include <stdlib.h>\n#include <string.h>\nstruct item { char *name; };\nstatic struct item *make(const char *name) {\n  struct item *i = malloc(sizeof *i);\n  i->name = strdup(name);\n  return i;\n}\nint main(void) {\n  for (int k = 0; k < 3; k++)\n    free(make("pears"));\n  return 0;\n}\n',
  });
  assert.deepEqual(
    c.t.leaks().map(({ step, ...l }) => ({ ...l, text: c.t.line(step) })),
    [{ path: "a.c", line: 6, name: "make", count: 3, bytes: 18, text: 6 }],
  );
  const cpp = await record({
    "a.cpp":
      "#include <map>\n#include <string>\n#include <vector>\nstd::vector<std::string> all;\nint main() {\n  all.push_back(std::string(100, 'x'));\n  std::map<int, int> m{{1, 2}};\n  int *a = new int[4]{};\n  auto *s = new std::string(\"kept\");\n  delete[] a;\n  return s->empty();\n}\n",
  });
  assert.deepEqual(
    cpp.t.leaks().map((l) => [l.line, l.count]),
    [[9, 1]],
  );
});
test("a value's whole history, and the times a line ran", async () => {
  const { t } = await record({
    "a.c":
      "int main(void) {\n  int n = 5, f = 1;\n  while (n > 1) {\n    f *= n;\n    n--;\n  }\n  return f == 120 ? 0 : 1;\n}\n",
  });
  const s = t.state(t.length - 1);
  assert.deepEqual(
    t.writes(find(s, "f")!.place).map((w) => w.num),
    [1, 5, 20, 60, 120],
  );
  assert.equal(t.visits("a.c", 4).length, 4);
  assert.equal(t.ending?.code, 0);
});
test("deep recursion shows both ends of the stack", async () => {
  const { t } = await record({
    "a.c":
      "static int down(int n) {\n  if (!n) return 0;\n  return down(n - 1) + 1;\n}\nint main(void) {\n  return down(900) != 900;\n}\n",
  });
  const n = t.stops.find((k) => t.line(k) === 2 && find(t.state(k), "n")?.num === 0)!;
  const s = t.state(n);
  assert.equal(s.frames[0].vars[0].text, "0");
  assert.equal(s.frames.at(-1)?.name, "main");
  assert.equal(s.frames.length + s.gap!.count, 902);
});

test("Python: every kind of value reads as the program prints it, and nothing of the program's is called or kept", async () => {
  const { t, dir } = await recordPy({ "kinds.py": text("kinds.py") });
  const c = check(t);
  const plain = spawnSync("python3", ["kinds.py"], { cwd: dir, encoding: "utf8" });
  assert.deepEqual(c.different, []);
  assert.ok(c.equal > 40, `${c.equal} values`);
  assert.equal(plain.stderr, "");
  assert.equal(said(t), plain.stdout);
  assert.equal(said(t, true), "");
});
test("Python: an exception nobody catches ends it where it was raised, and reads as it always does", async () => {
  const source =
    "def inner(d):\n    return d['nope']\n\ndef outer():\n    try:\n        inner({})\n    except IndexError:\n        pass\n\nouter()\n";
  const { t, dir } = await recordPy({ "a.py": source });
  const plain = spawnSync("python3", [join(dir, "a.py")], { cwd: dir, encoding: "utf8" });
  assert.equal(said(t, true), plain.stderr);
  assert.equal(t.ending?.code, 1);
  const crash = t.events.find((e) => e.kind === "crash")!;
  const s = t.state(crash.step);
  assert.deepEqual(
    s.frames.map((f) => f.name),
    ["inner", "outer", "top level"],
  );
  assert.equal(s.line, 2);
  assert.equal(crash.text, "KeyError: 'nope'");
  assert.ok(t.stops.includes(crash.step));
});
test("Python: two names for one list, generators, and who changed it", async () => {
  const { t } = await recordPy({
    "a.py": "def three():\n    yield 1\n    yield 2\n\na = [3, 1, 2]\nb = a\nb.sort()\nx = sum(three())\na[0] = 9\n",
  });
  const s = t.state(t.length - 1);
  assert.equal(find(s, "a")?.to?.id, find(s, "b")?.to?.id);
  assert.ok(s.objects.find((o) => o.id === find(s, "a")?.to?.id)?.shared);
  assert.equal(find(s, "x")?.num, 3);
  assert.equal(t.line(t.lastWrite(find(s, "a[0]")!.place, t.length - 1)!), 9);
  assert.equal(t.line(t.lastWrite(find(s, "a[1]")!.place, t.length - 1)!), 7);
  assert.ok(t.calls.filter((c) => c.name === "three").length >= 3, "each time it goes on is a call");
});
test("Python: input, arguments, exit codes, and files next to the program", async () => {
  const { t } = await recordPy(
    {
      "main.py":
        "import sys\nfrom helper import twice\nname = input('Who? ')\nprint(twice(name), sys.argv[1:], file=sys.stderr)\nsys.exit(3)\n",
      "helper.py": "def twice(s):\n    out = s * 2\n    return out\n",
    },
    { stdin: "Ada\n", args: ["-x", "y"] },
  );
  assert.equal(said(t), "Who? ");
  assert.equal(said(t, true), "AdaAda ['-x', 'y']\n");
  assert.equal(t.ending?.code, 3);
  assert.deepEqual(t.files, ["main.py", "helper.py"]);
  assert.ok(t.visits("helper.py", 2).length === 1);
});

let d: Desk;
let ws = "";
before(async () => {
  d = await startDesk();
  ws = (await d.api("POST", "/workspaces", { name: "Recording" })).data.id;
});
after(() => d.stop());
async function ask(path: string, request: object = {}, test?: object) {
  const s = new WebSocket(`${d.base.replace("http", "ws")}/ws/trace/${ws}`, {
    headers: { Authorization: "Bearer " + d.key },
  } as any);
  const got: any[] = [];
  s.binaryType = "arraybuffer";
  await new Promise((ok, no) => {
    s.onopen = ok;
    s.onerror = no;
  });
  const done = new Promise<void>((ok) => {
    s.onmessage = (e) => {
      const m =
        typeof e.data === "string"
          ? JSON.parse(e.data)
          : { say: "bytes", n: e.data.byteLength, d: new Uint8Array(e.data) };
      got.push(m);
      if (m.say === "end" || m.say === "failed") ok();
    };
  });
  s.send(JSON.stringify({ do: "record", request: { path, ...request }, test }));
  await done;
  s.close();
  return got;
}
test("over the wire: a compiled program, a Python program, one that does not build, one it cannot record", async () => {
  for (const [name, body] of [
    ["a.c", "int main(void) {\n  int x = 1;\n  return x;\n}\n"],
    ["a.py", "x = 1\n"],
    ["bad.c", "int main(void) { return y; }\n"],
    ["a.sql", "select 1;"],
  ])
    await d.api("PUT", `/workspaces/${ws}/file/${name}`, { text: body });
  const c = await ask("a.c");
  assert.deepEqual([...new Set(c.map((m) => m.say))], ["building", "native", "bytes", "end"]);
  assert.equal(c[1].sources["a.c"].split("\n").length, 5);
  const p = await ask("a.py");
  assert.deepEqual([...new Set(p.map((m) => m.say))], ["building", "python", "lines", "end"]);
  // A part of a package, which speaks to it with dots.
  await d.api("POST", `/workspaces/${ws}/files`, {
    do: "write",
    path: "",
    files: { "pay/__init__.py": "", "pay/money.py": "two = 2\n", "pay/till.py": "from .money import two\nx = two\n" },
  });
  const part = (await ask("pay/till.py")).at(-1);
  assert.deepEqual([part.say, part.code], ["end", 0], JSON.stringify(part));
  const b = await ask("bad.c");
  assert.equal(b.at(-1).say, "failed");
  assert.match(b.at(-1).log, /y.*undeclared/);
  const q = await ask("a.sql");
  assert.match(q.at(-1).message, /records C/);
});

/** What came over the wire, as a timeline. */
function timeline(got: any[]) {
  const first = got.find((m) => m.say === "native" || m.say === "python");
  assert.ok(first, JSON.stringify(got.at(-1)));
  if (first.say === "python") {
    const t = new ObjectTimeline(first.sources);
    for (const m of got)
      if (m.say === "lines") t.add(m.text);
      else if (m.say === "end") t.end(m.code, m.signal);
    return t;
  }
  const t = new NativeTimeline(first.program, first.sources);
  for (const m of got) if (m.say === "bytes") t.add(m.d);
  return t;
}
test("a test in C runs alone and is followed through the reader's own functions; so is a case with its input", async () => {
  assert.ok(await exercises(d), "the exercises can be fetched");
  const path = "projects/lru-cache/hash-table.c";
  await d.api("PUT", `/workspaces/${ws}/file/${path}`, {
    text: readFileSync(
      join(root, "content/tests/oser/lru-cache/hash-table/reference/wrong-keeps-the-pointer.c"),
      "utf8",
    ),
  });
  const t = timeline(await ask(path, {}, { id: "the_table_keeps_a_copy_of_each_word" }));
  const names = t.calls.map((c) => c.name);
  assert.deepEqual(names.filter((n) => /^counts_/.test(n)).slice(0, 4), [
    "counts_new",
    "counts_add",
    "counts_add",
    "counts_get",
  ]);
  assert.ok(!names.some((n) => /check|main/.test(n)), names.join());
  const c = timeline(await ask(path, {}, { id: "0" }));
  assert.equal(said(c).split("\n").at(-2), "2 distinct");
  assert.ok(c.calls.some((x) => x.name === "main"));
});
test("a test in Python runs alone: only the solution is followed, and what went wrong in it ends the recording", async () => {
  const folder = "practice/mean";
  await d.api("PUT", `/workspaces/${ws}/file/${folder}/solution.py`, {
    text: "def mean(xs):\n    total = 0\n    for x in xs:\n        total += x\n    return total / len(xs)\n",
  });
  await d.api("PUT", `/workspaces/${ws}/file/${folder}/tests.py`, {
    text: "from solution import mean\n\ndef test_01_two():\n    assert mean([1, 3]) == 2\n\ndef test_02_nothing():\n    assert mean([]) == 0\n",
  });
  const got = await ask(`${folder}/solution.py`, {}, { id: "tests.py::test_01_two" });
  if (got.at(-1).message?.includes("not installed")) return;
  const t = timeline(got);
  assert.deepEqual(
    t.calls.map((c) => c.name),
    ["top level", "mean"],
  );
  assert.equal(find(t.state(t.stops.at(-1)!), "total")?.num, 4);
  assert.ok(!t.events.some((e) => e.kind === "crash"));
  const bad = timeline(await ask(`${folder}/solution.py`, {}, { id: "tests.py::test_02_nothing" }));
  assert.match(bad.events.find((e) => e.kind === "crash")!.text, /ZeroDivisionError/);

  // In a project: what it needs lies in the folders above.
  const files = {
    "shop/conftest.py": "import pytest\n\n@pytest.fixture\ndef three(): return 3\n",
    "shop/pay/money.py": "def add(a, b):\n    return a + b\n",
    "shop/tests/test_money.py": "from pay.money import add\n\ndef test_add(three):\n    assert add(1, 2) == three\n",
  };
  await d.api("POST", `/workspaces/${ws}/files`, { do: "write", path: "", files });
  const part = timeline(await ask("shop/tests/test_money.py", {}, { id: "test_money.py::test_add" }));
  assert.deepEqual(part.calls.map((c) => c.name).slice(-2), ["test_add", "add"]);
});
