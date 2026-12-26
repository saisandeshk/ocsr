// The picture of memory, without a screen: what is drawn, and that it stays put while someone is looking.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { layout, wire, type Layout } from "../client/src/features/trace/layout.ts";
import { scene, uses, type Scene } from "../client/src/features/trace/scene.ts";
import type { Timeline } from "../shared/trace/timeline.ts";
import { find, record, recordPy } from "./lib/record.ts";
import { root } from "./lib/desk.ts";

const text = (name: string) => readFileSync(join(root, "test/trace/classics", name), "utf8");
const c = async (name: string) => (await record({ [name]: text(name) })).t;
/** Every moment drawn in turn, as someone stepping through would see it. */
function* film(t: Timeline, width = 700) {
  const u = uses(t);
  let old: Layout | null = null;
  for (const n of t.stops) {
    const state = t.state(n);
    const s: Scene = scene(state, new Set(), u);
    old = layout(s, width, old);
    yield { n, state, s, l: old };
  }
}
const words = (s: Scene, id: string) =>
  s.boxes
    .get(id)!
    .cells.filter((x) => !x.head)
    .map((x) => (x.port ? "•" : x.text || "∅"))
    .join(" ");

test("a list being reversed: the nodes stay, the arrows turn", async () => {
  const t = await c("reverse.c");
  const inside = [...film(t)].filter((f) => f.state.frames[0].name === "reverse" && f.s.boxes.size === 5);
  assert.ok(inside.length > 15);
  const places = new Set(
    inside.map((f) =>
      [...f.l.at]
        .map(([id, p]) => `${id}@${p.x},${p.y}`)
        .sort()
        .join(" "),
    ),
  );
  assert.equal(places.size, 1, "nothing moved while only arrows changed");
  const first = inside[0];
  const last = inside.at(-1)!;
  assert.equal(first.l.flipped.size, 0);
  assert.equal(last.l.flipped.size, 4, "four arrows point the other way");
  for (const f of inside) {
    assert.ok([...f.s.boxes.values()].every((b) => b.kind === "node"));
    for (const a of f.s.arrows) assert.match(wire(a, f.s, f.l), /^M[-\d. ]+C[-\d. ]+$/);
  }
});
test("a variable that has no value yet is in the picture, and says so", async () => {
  const { t } = await record({
    "plain.c": "int main(void)\n{\n    int total;\n    int n = 3;\n    total = n;\n    return total - n;\n}\n",
  });
  const plain = [...film(t)].map((f) => words(f.s, "f0"));
  assert.ok(plain.includes("not set yet 3"), plain.join(" / "));
  assert.equal(plain.at(-1), "3 3");
  const { t: shaped } = await record({
    "shaped.c":
      "int main(void)\n{\n    int a[3] = {1, 2, 3};\n    int *p;\n    a[0] = 2;\n    p = a;\n    return *p - 2;\n}\n",
  });
  const beside = [...film(shaped)].map((f) => f.s.loose.map((x) => `${x.name} ${x.text}`).join());
  assert.ok(beside.includes("p not set yet"), beside.join(" / "));
  assert.equal(beside.at(-1), "", "it leads to the array then, and is drawn there");
});
test("Rust: a tree of cases is drawn as a tree, a list of cases as a list, and what is empty takes no room", async (t_) => {
  if (spawnSync("rustc", ["--version"]).status) return t_.skip("Rust is not here");
  const { t } = await record({
    "cases.rs": `enum Tree { Leaf, Node(Box<Tree>, i32, Box<Tree>) }
enum List { Nil, Cons(i32, Box<List>) }
fn grow(tree: Tree, v: i32) -> Tree {
    match tree {
        Tree::Leaf => Tree::Node(Box::new(Tree::Leaf), v, Box::new(Tree::Leaf)),
        Tree::Node(l, k, r) if v < k => Tree::Node(Box::new(grow(*l, v)), k, r),
        Tree::Node(l, k, r) => Tree::Node(l, k, Box::new(grow(*r, v))),
    }
}
fn main() {
    let mut tree = Tree::Leaf;
    for v in [5, 2, 8, 6] { tree = grow(tree, v); }
    let list = List::Cons(1, Box::new(List::Cons(2, Box::new(List::Nil))));
    let ends = matches!(tree, Tree::Leaf) || matches!(list, List::Nil);
    println!("{ends}");
}
`,
  });
  const f = [...film(t)].findLast((x) => x.state.line === 15)!;
  const of = (kind: string) => [...f.s.boxes.values()].filter((b) => b.kind === kind);
  assert.deepEqual(
    of("tree")
      .map((b) => words(f.s, b.id))
      .sort(),
    ["2", "5", "6", "8"],
  );
  assert.deepEqual(
    of("node")
      .map((b) => words(f.s, b.id))
      .sort(),
    ["1 •", "2 ∅"],
  );
  assert.equal(f.s.boxes.size, 6, "no boxes for Leaf and Nil");
  const root = of("tree").find((b) => words(f.s, b.id) === "5")!;
  assert.deepEqual(
    root.below.map((x) => [words(f.s, x.to), x.side]),
    [
      ["2", -1],
      ["8", 1],
    ],
  );
});
test("a tree grows downwards, smaller keys to the left, and a leaf is a node like any other", async () => {
  const t = await c("tree.c");
  const f = [...film(t)].findLast((x) => find(x.state, "root")?.to?.id && x.state.frames.length === 1)!;
  assert.equal([...f.s.boxes.values()].filter((b) => b.kind === "tree").length, 8);
  const key = (id: string) => Number(f.s.boxes.get(id)!.cells[0].text);
  const x = (id: string) => f.l.at.get(id)!.x + f.s.boxes.get(id)!.w / 2;
  const y = (id: string) => f.l.at.get(id)!.y;
  for (const a of f.s.arrows.filter((a) => a.kind === "below")) {
    assert.ok(y(a.to) > y(a.from));
    assert.equal(key(a.to) < key(a.from), x(a.to) < x(a.from));
  }
  const boxes = [...f.s.boxes.keys()];
  for (const p of boxes)
    for (const q of boxes)
      if (p < q) {
        const a = f.l.at.get(p)!;
        const b = f.l.at.get(q)!;
        const m = f.s.boxes.get(p)!;
        const n = f.s.boxes.get(q)!;
        assert.ok(
          a.x + m.w <= b.x || b.x + n.w <= a.x || a.y + m.h <= b.y || b.y + n.h <= a.y,
          "no box covers another",
        );
      }
});
test("a hash table is a column with its chains beside it", async () => {
  const t = await c("hash.c");
  const f = [...film(t)].at(-1)!;
  const table = [...f.s.boxes.values()].find((b) => b.cells.some((x) => x.text === "buckets[0]"))!;
  assert.ok(table);
  assert.equal(
    f.s.arrows.filter((a) => a.from === table.id).length + table.cells.filter((x) => x.tone === "none").length,
    7,
    "a row for each bucket",
  );
  assert.ok([...f.s.boxes.values()].filter((b) => b.kind === "node").every((b) => f.l.at.get(b.id)!.x > table.w));
});
test("index variables stand under their cells, a pointer to the whole array above it", async () => {
  const t = await c("quicksort.c");
  const f = [...film(t)].find(
    (x) => x.state.frames[0].name === "quicksort" && find(x.state, "j")?.num === 2 && find(x.state, "j")?.set,
  )!;
  const tag = (name: string) => f.s.tags.find((x) => x.name === name && x.current)!;
  for (const name of ["i", "j", "hi", "lo"]) {
    const v = find(f.state, name)!;
    if (v.set) assert.equal(tag(name)?.cell, String(v.num), name);
  }
  assert.equal(tag("a").under, false);
  assert.equal(tag("a").cell, undefined);
  const swap = [...film(t)].find((x) => x.state.frames[0].name === "swap" && find(x.state, "b")?.to?.into)!;
  assert.ok(swap.s.tags.find((x) => x.name === "b")!.under, "here a and b mean one element each");
});
test("a table fills up; rows and columns are named by the variables that index them", async () => {
  const t = await c("table.c");
  const f = [...film(t)].at(-1)!;
  const b = f.s.boxes.get(f.s.tags.find((x) => x.name === "d")!.box)!;
  assert.equal(b.kind, "grid");
  assert.equal(b.cells.find((x) => x.key === "6,7")?.text, "3");
  assert.ok(
    f.s.tags.some((x) => x.name === "n" && x.cell === "~6") && f.s.tags.some((x) => x.name === "m" && x.cell === "^7"),
  );
});
test("freed memory is unmistakable, and so is a pointer to it", async () => {
  const t = await c("stack.c");
  const f = [...film(t)].at(-1)!;
  const gone = [...f.s.boxes.values()].filter((b) => b.freed);
  assert.equal(gone.length, 1);
  assert.equal(words(f.s, gone[0].id), "freed memory");
  assert.equal(f.s.arrows.find((a) => a.to === gone[0].id)?.tone, "bad");
});
test("Python: a matrix is a grid, but rows that are one and the same list are one box with three arrows", async () => {
  const { t } = await recordPy({ "graph.py": text("graph.py") });
  const f = [...film(t)].at(-1)!;
  const box = (name: string) => f.s.boxes.get(f.s.tags.find((x) => x.name === name)!.box)!;
  assert.equal(box("grid").kind, "grid");
  assert.equal(box("grid").cells.filter((x) => x.key.includes(",")).length, 12);
  const wrong = box("wrong");
  assert.deepEqual(new Set(f.s.arrows.filter((a) => a.from === wrong.id).map((a) => a.to)).size, 1);
  assert.equal(f.s.arrows.filter((a) => a.from === wrong.id).length, 3);
  assert.equal([...f.s.boxes.values()].filter((b) => b.kind === "node").length, 6);
  assert.match(words(f.s, box("graph").id), /\['B', 'C'\]/);
});
test("without anything that has a shape, the calls are the picture", async () => {
  const t = await c("fact.c");
  const f = [...film(t)].find((x) => x.state.frames.length === 5)!;
  assert.ok(f.s.calls);
  assert.deepEqual(
    f.s.tags.map((x) => x.name),
    ["main", "fact", "fact", "fact", "fact"],
  );
  assert.equal(f.s.arrows.length, 4);
});
test("drawing is fast enough to scrub: every moment of every classic", async () => {
  let worst = 0;
  let n = 0;
  for (const name of ["reverse.c", "quicksort.c", "tree.c", "hash.c", "table.c", "double.c", "search.c"]) {
    const t = await c(name);
    const u = uses(t);
    let old: Layout | null = null;
    for (const k of t.stops) {
      const a = performance.now();
      old = layout(scene(t.state(k), new Set(), u), 700, old);
      worst = Math.max(worst, performance.now() - a);
      n++;
    }
  }
  assert.ok(n > 800 && worst < 40, `${n} moments, the slowest took ${worst.toFixed(1)} ms`);
});
