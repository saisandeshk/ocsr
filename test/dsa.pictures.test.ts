// The pictures under the examples of a problem: what is drawn, where the answer is marked, and that nothing an answer can be breaks it.
import assert from "node:assert/strict";
import { test } from "node:test";
import { twigs } from "../server/modules/content/drawn.ts";
import { picture, type CaseProblem } from "../server/modules/content/examples.ts";
import { quiet } from "../server/modules/content/problem.ts";

type Fn = CaseProblem["function"];
const fn = (params: Record<string, string>, returns = "int"): Fn => ({
  name: "f",
  params: Object.entries(params).map(([name, type]) => ({ name, type })),
  returns,
});
const NUMS = fn({ nums: "list[int]" });
const returns = (value: unknown) => [{ value, label: "returns" }];
const narrow = (html: string) => /<svg class="(?:narrow)?"[\s\S]*?<\/svg>/.exec(html)![0];
const count = (html: string, re: RegExp) => [...html.matchAll(re)].length;

test("a stretch, a position and a set of places are marked where the answer has them", () => {
  const sum = narrow(picture("sheet-max-subarray-sum", NUMS, { nums: [-2, 1, -3, 4, -1, 2, 1, -5, 4] }, returns(6)));
  // Cells are 28 wide: the stretch begins at the fourth and is four long.
  const at = /<rect x="([\d.]+)" y="15.5" width="(\d+)" height="28" rx="6" class="m"\/>/.exec(sum)!;
  const wide = Number(/<rect x="0.5" y="15.5" width="(\d+)"/.exec(sum)![1]) / 9;
  assert.deepEqual([(Number(at[1]) - 0.5) / wide, Number(at[2]) / wide], [3, 4]);
  assert.equal(count(sum, /class="m"/g), 1);
  const two = picture("sheet-two-sum-first-pair", NUMS, { nums: [1, 6, 5, 3, 8], target: 9 }, returns([0, 4]));
  assert.equal(count(narrow(two), /class="m"/g), 2);
  const none = picture("sheet-two-sum-first-pair", NUMS, { nums: [2, 4], target: 7 }, returns([-1, -1]));
  assert.equal(count(narrow(none), /class="m"/g), 0);
});

test("a right answer and a wrong one stand in one picture, each in its color", () => {
  const html = narrow(
    picture("sheet-lower-bound", NUMS, { nums: [1, 2, 2, 5], target: 2 }, [
      { value: 1, label: "right", as: "ok" },
      { value: 2, label: "yours", as: "bad" },
    ]),
  );
  assert.equal(count(html, /class="m ok"/g), 1);
  assert.equal(count(html, /class="m bad"/g), 1);
});

test("whatever an answer is, the picture of the input stays", () => {
  const odd = [null, undefined, "x", -7, 1e308, NaN, [], [null], [[1, "a"]], {}, [[[]]], true, [99, -99], "0,1"];
  const pairs = [
    [1, 3],
    [2, 6],
  ];
  const ones = [
    [1, 0],
    [1, 1],
  ];
  const some: [string, Fn, Record<string, unknown>][] = [
    ["max-subarray-range", NUMS, { nums: [1, 2, 3] }],
    ["merge-intervals", fn({ intervals: "list[list[int]]" }), { intervals: pairs }],
    ["path-sum", fn({ root: "TreeNode" }), { root: [1, 2, null, 3], target: 6 }],
    ["linked-list-cycle-start", fn({ head: "ListNode" }), { head: { values: [1, 2], cycle: 0 } }],
    ["rat-in-a-maze", fn({ maze: "list[list[int]]" }), { maze: ones }],
    ["dijkstra-shortest-paths", fn({ n: "int" }), { n: 3, edges: [[0, 1, 4]], source: 0 }],
    ["partition-labels", fn({ s: "str" }), { s: "abc" }],
    ["reverse-linked-list", fn({ head: "ListNode" }, "ListNode"), { head: [1, 2] }],
    ["rotate-matrix", fn({ matrix: "list[list[int]]" }, "list[list[int]]"), { matrix: ones }],
  ];
  for (const [name, f, input] of some)
    for (const a of odd) {
      const html = picture(name, f, input, [{ value: a, label: "yours", as: "bad" }]);
      const what = `${name} with ${JSON.stringify(a)}`;
      assert.match(html, /^<div class="drawn"><svg/, what);
      assert.doesNotMatch(html.replace(/>[^<]*</g, "><"), /NaN|undefined|Infinity/, what);
    }
});

test("one number says no more in a box, and hundreds are no picture", () => {
  assert.equal(picture("sheet-single-number", NUMS, { nums: [7] }, returns(7)), "");
  assert.equal(picture("sheet-single-number", NUMS, { nums: [] }, returns(0)), "");
  assert.equal(picture("sheet-single-number", NUMS, { nums: Array(300).fill(1) }, returns(0)), "");
  assert.equal(picture("sheet-new-one", fn({ n: "int" }), { n: 12 }, returns(3)), "");
});

test("a worked example says nothing of where things lie in the memory of another machine", () => {
  const row = (a: string, b: string) => `| \`${a}\` | \`${b}\` |\n`;
  const kept = row("n = 3", "n = 3") + "The text at 0 stays | as it is.\n";
  assert.equal(quiet(kept), kept);
  assert.equal(quiet(row("def f(x):", "f = <function g.<locals>.f at 0x000002BD>") + kept), kept);
  assert.equal(
    quiet(
      row("up, down = a(), b()", "up = <generator object a at 0x00..., down = <generator object b at 0x0...") + kept,
    ),
    kept,
  );
  assert.equal(
    quiet(row("def find(a):", "size = [1, 1], find = <function t.<locals>.find at 0x00...")),
    row("def find(a):", "size = [1, 1]"),
  );
  assert.equal(
    quiet(row("lo = 1", "count = <function k.<locals>.count at 0..., lo = 1, it = <reversed object at 0x01>, hi = 2")),
    row("lo = 1", "lo = 1, hi = 2"),
  );
});

test("what is in a string is text, and nothing else", () => {
  const html = picture("sheet-longest-unique-substring", fn({ s: "str" }), { s: "<b>&" }, returns(4));
  assert.match(html, />&lt;<\/text>/);
  assert.doesNotMatch(html, /<b>/);
});

test("a tree is read row by row, without what stands below a gap", () => {
  const t = twigs([1, null, 2, 3]);
  assert.deepEqual(
    t.map((x) => [x.value, x.up?.value ?? null]),
    [
      [1, null],
      [2, 1],
      [3, 2],
    ],
  );
  assert.equal(t[0].left, undefined);
  assert.equal(t[1].left, t[2]);
});

test("a square of edges is drawn without a crossing, whatever its nodes are called", () => {
  const edges = ["01", "02", "13", "23"].map((e) => [...e].map(Number));
  const html = narrow(picture("sheet-connected-components", fn({ n: "int" }), { n: 4, edges }, returns(1)));
  const lines = [...html.matchAll(/d="M([\d.]+) ([\d.]+)L([\d.]+) ([\d.]+)"/g)].map((m) => m.slice(1).map(Number));
  assert.equal(lines.length, 4);
  const side = (l: number[], x: number, y: number) =>
    Math.sign((l[2] - l[0]) * (y - l[1]) - (l[3] - l[1]) * (x - l[0]));
  const apart = (a: number[], b: number[]) => side(a, b[0], b[1]) === side(a, b[2], b[3]);
  const [ab, ac, bd, cd] = lines;
  assert.ok(apart(ab, cd) || apart(cd, ab));
  assert.ok(apart(ac, bd) || apart(bd, ac));
});
