// Values that were once shown wrong, each kind with a small program. What a program can say about itself is in
// trace.test.ts, and trace.gdb.test.ts holds larger ones against gdb; here is what neither can tell.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { root } from "./lib/desk.ts";
import { find, record, tested, zig } from "./lib/record.ts";
import { scratch } from "./lib/scratch.ts";
import { flagsFor } from "../server/modules/trace/native.ts";
import type { State, Timeline, Value } from "../shared/trace/timeline.ts";

/** What a reader sees of a variable: its value, and for a pointer what it leads to. */
function reads(s: State, name: string): string {
  const v = find(s, name);
  if (!v) return "not there";
  if (!v.set && !v.items) return "?";
  if (v.kind !== "pointer" || /^["&N]/.test(v.text)) return v.text;
  const o = s.objects.find((o) => o.id === v.to?.id);
  const part = (x: Value | undefined): Value | undefined =>
    x && (x.place === v.to?.into ? x : x.items?.map(part).find(Boolean));
  const it =
    part(o?.value) ?? o?.value ?? s.frames[0].vars.concat(s.globals).find((x) => x.place.startsWith(v.to?.id + "/"));
  return (
    (v.to?.state === "ok" ? "" : v.to?.state + " ") + (!it ? "" : it.set || it.items ? it.text : "?") || "somewhere"
  );
}
/** The variables of the function that runs, the last time a line is about to run. */
function at(t: Timeline, line: number, names: string) {
  const n = [...t.stops].findLast((n) => t.line(n) === line);
  assert.ok(n !== undefined, `line ${line} never ran`);
  const s = t.state(n);
  return Object.fromEntries(names.split(" ").map((name) => [name, reads(s, name)]));
}
const has = (what: string) => spawnSync(what, ["--version"]).status === 0;

test("C: what has no name: compound literals, constants, room on the stack; and a variable that is gone", async () => {
  const { t } = await record({
    "a.c": `struct P { int x, y; };
static int sum(const int *a, int n) {
  int s = 0;
  for (int i = 0; i < n; i++) s += a[i];
  return s;
}
static int *lost(void) {
  int here[3] = {7, 8, 9};
  int *p = here;
  return p;
}
int main(void) {
  int *p = (int[]){1, 2, 3};
  struct P *q = &(struct P){4, 5};
  const char *t = "text";
  int s = sum((int[]){10, 20}, 2);
  int *room = __builtin_alloca(12);
  room[0] = 1;
  int *gone = lost();
  int *wild = (int *)0x1234567890;
  void *code = __builtin_extract_return_addr(__builtin_return_address(0));
  int (*f)(const int *, int) = sum;
  return gone == p || !code || wild == room || !f || s + q->y - 35 + (*t != 't');
}
`,
  });
  assert.deepEqual(at(t, 5, "a s"), { a: "10", s: "30" });
  assert.deepEqual(at(t, 23, "p q t gone room wild code f s"), {
    p: "1",
    q: "{x: 4, y: 5}",
    t: '"text"',
    gone: "gone ",
    room: "1",
    wild: "wild ",
    code: "somewhere", // in the library that called main
    f: "&sum",
    s: "30",
  });
  assert.equal(t.ending?.code, 0);
});

test("C: what the libraries, the arguments and the surroundings hold", async () => {
  const { t } = await record(
    {
      "a.c": `#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv, char **envp) {
  FILE *f = stdout;
  char *home = getenv("OCSR_SAID");
  char *why = strerror(ENOENT);
  int *e = &errno;
  char *first = envp[0];
  char *word = strtok(argv[1], ",");
  word = strtok(NULL, ",");
  argv[1] = "other";
  return !f || !home || !why || !e || !first || !word;
}
`,
    },
    { args: ["one,two"], env: { OCSR_SAID: "yes" } },
  );
  const s = at(t, 14, "f home why e first word argc");
  assert.match(s.first, /^"\w+=/);
  delete s.first;
  assert.deepEqual(s, {
    f: "somewhere",
    home: '"yes"',
    why: "somewhere",
    e: "somewhere",
    word: '"two"',
    argc: "2",
  });
  const last = t.state(t.length - 1);
  assert.ok(
    last.objects.some((o) => o.value.items?.[1]?.text === '"other"'),
    "argv[1] as it is now",
  );
  assert.equal(t.ending?.code, 0);
});

test("C: an open file is an open file, and not what the library keeps in it", async () => {
  const { t } = await record({
    "a.c": `#include <dirent.h>
#include <stdio.h>
struct log { FILE *out; int lines; };
int main(void) {
  FILE *f = fopen("a.c", "r");
  DIR *d = opendir(".");
  FILE *say = stdout;
  struct log l = { f, 2 };
  int c = getc(f);
  closedir(d);
  fclose(f);
  return c == '#' && say && l.lines;
}
`,
  });
  const values = (line: number) => {
    let n = 0;
    for (let i = 0; i < t.length; i++) if (t.state(i).line === line) n = i;
    const s = t.state(n);
    const all = Object.fromEntries(s.frames[0].vars.map((v) => [v.name, v]));
    return { all, objects: s.objects };
  };
  const open = values(9);
  assert.equal(open.all.f.text, "an open file, descriptor 3");
  assert.equal(open.all.d.text, "an open folder");
  assert.equal(open.all.say.text, "an open file");
  assert.equal(open.all.l.text, "{out: an open file, descriptor 3, lines: 2}");
  assert.deepEqual(open.objects, [], "nothing of its insides is drawn");
  const shut = values(12);
  assert.equal(shut.all.f.to?.state, "freed", "a file that was closed is gone, and the pointer is still there");
  assert.deepEqual(shut.objects, []);
});

test("C: a number that the program takes for a character says which one it is", async () => {
  const { t } = await record(
    {
      "a.c": `#include <ctype.h>
#include <stdio.h>
int main(void) {
  int c, letters = 0, up = 65, n = 100;
  while ((c = getchar()) != EOF)
    if (isalpha(c))
      letters++;
  up = up == 'A' ? 'B' : 0;
  return n + letters + c + up;
}
`,
    },
    { stdin: "d\n" },
  );
  const means = (name: string) =>
    [
      ...new Set(
        Array.from({ length: t.length }, (_, i) => t.state(i).frames[0]?.vars.find((v) => v.name === name)?.means),
      ),
    ]
      .filter(Boolean)
      .join(" ");
  assert.equal(means("c"), "'d' '\\n' EOF");
  assert.equal(means("up"), "'A' 'B'");
  assert.equal(means("n"), "", "100 is a number here");
  assert.equal(means("letters"), "");
});

test("C: a text is shown as far as it is known", async () => {
  const { t } = await record({
    "a.c": `#include <stdlib.h>
#include <string.h>
int main(void) {
  char *p = malloc(8);
  p[0] = 'a';
  p[1] = 'b';
  memcpy(p, "seventeen", 8);
  char buf[6];
  buf[0] = 'x';
  buf[1] = 0;
  char full[3] = "abc";
  return full[0] != 'a';
}
`,
  });
  assert.equal(at(t, 5, "p").p, "?");
  assert.equal(at(t, 7, "p").p, '"ab"…');
  assert.deepEqual(at(t, 12, "p buf full"), { p: '"seventee"…', buf: '"x"', full: '"abc"' });
});

test("C: memory that comes back is new, in the heap and from the system", async () => {
  const { t } = await record({
    "a.c": `#define _GNU_SOURCE
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
enum { SIZE = 100000, PAGE = 4096, RW = PROT_READ | PROT_WRITE };
int main(void) {
  char *p = malloc(SIZE), *q = malloc(SIZE);
  memset(p, 7, SIZE);
  memset(q, 7, SIZE);
  free(q);
  free(p);
  char *c = calloc(SIZE, 1), *far = c + 90000;
  int *m = mmap(NULL, PAGE, RW, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
  *m = 9;
  madvise(m, PAGE, MADV_DONTNEED);
  int *shared = mmap(NULL, PAGE, RW, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
  if (!fork()) _exit(*shared = 5);
  wait(NULL);
  char *held = mmap(NULL, 1 << 20, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
  mprotect(held, PAGE, RW);
  held[0] = 'h';
  long *end = sbrk(2 * sizeof *end);
  end[1] = 4;
  long *more = sbrk(sizeof *more);
  return *far + *m + *shared + *more + (int)end[1] - 9 + held[1];
}
`,
  });
  assert.deepEqual(at(t, 27, "far m shared held end more"), {
    far: '""',
    m: "0",
    shared: "5",
    held: '"h"',
    end: "0",
    more: "0",
  });
  assert.equal(at(t, 17, "m").m, "9");
  assert.equal(t.ending?.code, 0);
});

test("C: a block of what may run again starts with nothing in it, and a number keeps all its digits", async () => {
  const { t } = await record({
    "a.c": `int main(void) {
  int sum = 0;
  for (int i = 0; i < 2; i++) {
    int x;
    if (i) x = 3;
    sum += i;
  }
  float f = 0.1f;
  double d = 0.1, e = 1e300;
  long double l = 0.1L;
  __int128 big = (__int128)1 << 100;
  _Bool yes = 2;
  return sum != 1 || !yes || f == d || l == d || big < e - 1e301;
}
`,
  });
  assert.equal(at(t, 5, "x").x, "?", "what the turn before has left is not a value");
  const s = at(t, 13, "f d e l big yes");
  assert.deepEqual(s, {
    f: "0.1",
    d: "0.1",
    e: "1e+300",
    l: "0.1",
    big: "1267650600228229401496703205376",
    yes: "true",
  });
});

test("C: what the compiler took away is said to be so, and never guessed", { skip: !has("gcc") }, async () => {
  const { t } = await record(
    {
      "a.c": `#pragma GCC optimize("O2")
#include <stdio.h>
__attribute__((noipa)) static int twice(int n) {
  int unused = n * 7;
  int m = n * 2;
  printf("%d\\n", m);
  return m;
}
int main(int argc, char **argv) {
  int a = twice(argc);
  int b = twice(a + 1);
  return a + b - 8;
}
`,
    },
    {},
  );
  const seen = [...t.stops].map((n) => t.state(n)).filter((s) => s.frames[0].name === "twice");
  const said = new Set(seen.flatMap((s) => s.frames[0].vars.filter((v) => v.name === "unused").map((v) => v.text)));
  for (const text of said) assert.match(text, /optimised|^(7|21)$/);
  const values = seen.flatMap((s) => s.frames[0].vars.filter((v) => v.name === "n" && v.kind === "number"));
  assert.ok(values.length > 0);
  for (const v of values) assert.match(v.text, /^(1|3)$/);
});

test("flags that would blind the time machine are left out, the others stay", () => {
  assert.equal(flagsFor("c", "-O2 -g3 -Wall -s -static -march=native"), "-g3 -Wall -march=native");
  assert.equal(flagsFor("c", "-fsanitize=address,undefined"), "-fsanitize=undefined");
  assert.equal(flagsFor("cpp", "-fsanitize=thread"), "");
  assert.equal(flagsFor("zig", "-OReleaseFast"), "-fllvm");
});

test("C++: temporaries, bits, wide texts, what was caught, and a coroutine", { skip: !has("g++") }, async () => {
  const { t } = await record(
    {
      "a.cpp": `#include <bitset>
#include <coroutine>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>
struct P { int x, y; };
struct Gen {
  struct promise_type {
    int now = 0;
    Gen get_return_object() { return {std::coroutine_handle<promise_type>::from_promise(*this)}; }
    std::suspend_always initial_suspend() { return {}; }
    std::suspend_always final_suspend() noexcept { return {}; }
    std::suspend_always yield_value(int v) { now = v; return {}; }
    void return_void() {}
    void unhandled_exception() {}
  };
  std::coroutine_handle<promise_type> h;
};
static Gen upTo(int most) {
  for (int i = 1; i <= most; i++) {
    int square = i * i;
    co_yield square;
  }
}
static std::string_view lost() {
  std::string here = "a text that is long enough to be on the heap";
  std::string_view v = here;
  return v;
}
int main() {
  const std::string &name = std::string("temporary");
  const P &p = P{1, 2};
  std::vector<bool> flags{true, false, true};
  std::bitset<4> set("0101");
  std::u16string wide = u"g\\u00fcn";
  auto view = lost();
  int code = 0;
  try {
    throw std::runtime_error("oops");
  } catch (const std::exception &e) {
    code = e.what()[0];
  }
  Gen g = upTo(3);
  g.h.resume();
  g.h.resume();
  int two = g.h.promise().now;
  g.h.destroy();
  return code - 'o' + two - 4 + p.x - 1 + (name.size() != 9) + !flags[0] + !set[0] + (wide.size() != 3) + (view.size() != 44);
}
`,
    },
    { options: { std: "c++20", flags: "-std=c++20" } },
  );
  assert.equal(at(t, 38, "view").view, "freed");
  const s = at(t, 49, "name p flags set wide two code");
  assert.deepEqual(s, {
    name: '"temporary"',
    p: "{x: 1, y: 2}",
    flags: "[true, false, true]",
    set: "[true, false, true, false]",
    wide: '"gün"',
    two: "4",
    code: "111",
  });
  assert.deepEqual(at(t, 23, "most i square"), { most: "3", i: "2", square: "4" });
  assert.equal(t.ending?.code, 0);
});

test("C++: an object that is made where another one was has nothing of that one", { skip: !has("g++") }, async () => {
  const { t } = await record({
    "a.cpp": `#include <new>
#include <vector>
struct Named { char letter; Named(char c) : letter(c) {} };
struct Cell : Named {
  int count = 3;
  std::vector<int> all;
  int *where;
  Cell(int n)
      : Named('a' + n),
        all(n, 1),
        where(nullptr) {
    count += n;
  }
};
struct Plain { int left, right; std::vector<int> more; Plain() = default; };
union Slot { char room; Cell cell; Slot() {} ~Slot() {} };
static Slot kept;
int main() {
  Slot here, *heap = new Slot;
  int sum = 0;
  for (Slot *at : {&here, &here, heap, heap, &kept, &kept}) {
    Cell *c = new (at) Cell(2);
    sum += c->count;
    c->~Cell();
  }
  Plain *p = new Plain();
  sum += p->left;
  delete p;
  delete heap;
  return sum - 30;
}
`,
  });
  const seen = [...t.stops].filter((n) => t.line(n) === 10).map((n) => reads(t.state(n), "this"));
  const fresh = "{letter: 'c', count: 3, all: ?, where: ?}";
  const zero = "{letter: 'c', count: 3, all: [], where: NULL}"; // what is static is cleared before the program begins
  const slot = (cell: string) => `{room: 'c', cell: ${cell}}`;
  assert.deepEqual(seen, [slot(fresh), slot(fresh), fresh, fresh, slot(zero), slot(fresh)]);
  assert.equal(at(t, 28, "p").p, "{left: 0, right: 0, more: []}"); // the compiler clears it, and then calls what it has written
  assert.equal(t.ending?.code, 0);
});

test("C++: one test of an exercise, where main and malloc are not the reader's", { skip: !has("g++") }, async () => {
  const at_ = join(root, "test/trace/tested");
  const text = readFileSync(join(at_, "reference/solution.cpp"), "utf8");
  const files = { "solution.cpp": text };
  const { end, ...made } = await tested(join(at_, "tests.cpp"), "everything", files);
  const { t } = await record(files, made);
  end();
  const line = (mark: string) => text.split("\n").findIndex((l) => l.includes("// w:" + mark)) + 1;
  // Its memory lies in a frame of the test's, where an earlier shelf has left what looks like a vector.
  const before = [...t.stops].filter((n) => t.line(n) === line("before")).map((n) => reads(t.state(n), "this"));
  assert.deepEqual(before, Array(2).fill("{count: 0, all: ?, name: ?}"));
  assert.equal(
    at(t, line("made"), "this").this,
    '{count: 0, all: [], name: "a shelf with a name that needs room of its own"}',
  );
  assert.deepEqual(at(t, line("many"), "out sum"), { out: "[0, 10, 20]", sum: "1" });
  assert.deepEqual(at(t, line("ends"), "from e"), { from: "1", e: "{first: 2, last: 3}" });
  assert.deepEqual(at(t, line("each"), "all total change"), { all: "3", total: "18", change: "&triple" });
  assert.deepEqual(at(t, line("label"), "more made room"), {
    more: '"Label"',
    made: "7",
    room: "{first: ?, last: 7}",
  });
});

test("C: a test that starts the program in a process of its own is recorded there", { skip: !has("gcc") }, async () => {
  const dir = scratch("ocsr-own-process");
  writeFileSync(
    join(dir, "tests.c"),
    `#include "check.h"
TEST(once) { struct check_ran r = check_program("3\\n", 2); CHECK_STR(r.out, "9\\n"); }
TEST(another_first) { if (!fork()) _exit(0); wait(NULL); struct check_ran r = check_program("4\\n", 2); CHECK_STR(r.out, "16\\n"); }
TEST(it_crashes) { check_program("5\\n", 2); }
`,
  );
  const files = {
    "square.c": `#include <stdio.h>
#include <stdlib.h>
int main(void) {
    int *n = malloc(sizeof *n), *none = NULL;
    if (scanf("%d", n) != 1) return 1;
    if (*n == 5) *none = 1;
    printf("%d\\n", *n * *n);
    free(n);
    return 0;
}
`,
  };
  const told: Record<string, unknown> = {};
  for (const id of ["once", "another_first", "it_crashes"]) {
    const { end, ...made } = await tested(join(dir, "tests.c"), id, files);
    const { t } = await record(files, made);
    end();
    told[id] = [t.line(t.length - 1), t.state(t.length - 1).frames.map((f) => f.name), t.printedBefore(Infinity).map((o) => o.text).join(""), t.ending?.ok, t.ending?.signal]; // prettier-ignore
  }
  assert.deepEqual(told, {
    once: [10, ["main"], "9\n", true, undefined],
    another_first: [10, ["main"], "16\n", true, undefined],
    it_crashes: [6, ["main"], "", false, "SIGSEGV"],
  });
});

test(
  "C++: what shows a part of a mapped file has nothing to show before that is read",
  { skip: !has("g++") },
  async () => {
    const { t } = await record({
      "a.cpp": `#include <fcntl.h>
#include <span>
#include <string_view>
#include <sys/mman.h>
#include <unistd.h>
int main() {
    int fd = open("a.bin", O_RDWR | O_CREAT | O_TRUNC, 0644);
    if (write(fd, "Hi there", 8) != 8) return 1;
    const char *p = (const char *)mmap(nullptr, 8, PROT_READ, MAP_PRIVATE, fd, 0);
    std::string_view text{p, 2};
    std::span<const unsigned char> bytes{(const unsigned char *)p, 3};
    int first = 0;
    first = p[0];
    munmap((void *)p, 8);
    return first != 'H';
}
`,
    });
    assert.deepEqual(at(t, 13, "text bytes"), { text: "not read yet", bytes: "not read yet" });
    assert.deepEqual(at(t, 14, "text bytes"), { text: '"Hi"', bytes: "[72, 105, 32]" });
  },
);

test("C++: an object that is made where one of an earlier block was is there", { skip: !has("g++") }, async () => {
  const { t } = await record({
    "a.cpp": `#include <optional>
#include <vector>
struct leaf {
    std::vector<int> all;
    int next;
};
struct node {
    int first;
    std::vector<int> rest;
};
std::optional<leaf> last(int n) {
    if (n < 2) return {};
    return leaf{{n}, n};
}
std::optional<node> read(int n) {
    node made{n, {n, n + 1}};
    return made;
}
int walk() {
    int at = 0;
    for (int i = 0; i < 5; i++) {
        if (auto l = last(at)) return l->next;
        auto it = read(at);
        if (!it) return 1;
        at = it->rest.back();
    }
    return 0;
}
int main() { return walk() - 2; }
`,
  });
  const states = [...t.stops].flatMap((n) => {
    const [f] = t.state(n).frames;
    return f?.name === "node::node" ? (f.vars.find((v) => v.name === "this")?.to?.state ?? "") : [];
  });
  assert.deepEqual(states, ["ok", "ok"]);
});

test("Rust: references to what has no name, and a variable without a value", { skip: !has("rustc") }, async () => {
  const { t } = await record({
    "a.rs": `struct P { x: i32, y: i32 }
fn main() {
    let n = 3;
    let p = &P { x: n, y: 2 };
    let words = &vec!["a", "b"];
    let part = &[n, 5, 6][1..];
    let fixed = &[1, 2, 3];
    let mut sum = 0;
    for i in 0..2 {
        let late;
        if i == 1 {
            late = n + 4;
            sum += late;
        }
    }
    println!("{} {} {} {}", p.x + p.y, words.len(), part[0] + fixed[0], sum);
}
`,
  });
  assert.deepEqual(at(t, 16, "words part sum"), { words: '["a", "b"]', part: "[5, 6]", sum: "7" });
  assert.equal(at(t, 12, "late").late, "?");
  assert.equal(at(t, 13, "late").late, "7");
  assert.equal(find(t.state([...t.stops].findLast((n) => t.line(n) === 16)!), "p->y")?.text, "2");
});

test("Zig: what is missing, what is empty, and the pages of its allocators", { skip: !zig }, async () => {
  const { t } = await record({
    "a.zig": `const std = @import("std");
const Node = struct { value: u32, next: ?*Node = null };
pub fn main() !void {
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena.deinit();
    const gpa = arena.allocator();
    var sum: usize = 0;
    for ([_]i32{ 0, 1 }) |x| {
        const text: ?[]const u8 = if (x == 0) null else "";
        const list: ?[]const i32 = if (x == 0) &.{} else null;
        const first = try gpa.create(Node);
        first.* = .{ .value = 0 };
        const second = try gpa.create(Node);
        second.* = .{ .value = 0, .next = first };
        const bytes = try gpa.alloc(u16, 3);
        @memset(bytes, 0);
        sum += bytes.len + second.value + @intFromBool(text == null) + @intFromBool(list == null);
    }
    std.debug.print("{d}\\n", .{sum});
}
`,
  });
  const line = [...t.stops].filter((n) => t.line(n) === 17);
  const seen = line.map((n) =>
    ["text", "list", "bytes", "first.value"].map((name) => reads(t.state(n), name)).join(" "),
  );
  assert.deepEqual([...new Set(seen)], ["null [] [0, 0, 0] 0", '"" null [0, 0, 0] 0']);
});

// Names, values, which names lead to one object, the order of steps, what calls give back, exceptions, output and exit code.
for (const file of ["programs/flow.py", "programs/things.py", "programs/counts.py", "kinds.py"])
  test(`Python: ${file} is recorded as a second, plain tracer sees it`, async () => {
    const { against } = await import("./trace/against-settrace.ts");
    const source = readFileSync(join(root, "test/trace", file), "utf8");
    const r = await against(file, { "main.py": source }, { limit: 4000 });
    assert.equal(r.problem, undefined);
    assert.ok(r.events > 60 && r.values > 350, `${r.events} events, ${r.values} values`);
    assert.deepEqual(r.differences, []);
  });
