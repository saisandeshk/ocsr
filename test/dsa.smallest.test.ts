// What a check says about a wrong answer to a problem of the DSA sheet: the smallest input on which it goes wrong, for every kind of
// mistake, and inputs of the reader's own.
import assert from "node:assert/strict";
import { after, before, describe, test } from "node:test";
import type { Checked, OwnCase, Result } from "../shared/practice.ts";
import type { Doc } from "../shared/types.ts";
import { patience, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let ws = "";
let here = false;
const files = new Map<string, Promise<Record<string, string>>>();
let n = 0;
before(async () => {
  d = await startDesk();
  here = (await d.api("GET", "/doc/trentorch/sheet-two-sum-first-pair")).status === 200;
  ws = (await d.api("POST", "/workspaces", { name: "Sheet" })).data.id;
});
after(() => d.stop());

/** Puts an answer into the workspace, checks it, and gives what is said first. */
async function check(name: string, code: string, cases: OwnCase[] = []) {
  const ref = "sheet-" + name;
  const given =
    files.get(name) ??
    d
      .api("GET", "/doc/trentorch/" + ref)
      .then((r) => Object.fromEntries((r.data as Doc).files!.map((f) => [f.path, f.text])));
  files.set(name, given);
  // Every check in a workspace of its own, so that several can run beside each other.
  const id = n++ ? ((await d.api("POST", "/workspaces", { name: "Sheet" })).data.id as string) : ws;
  const all = { ...(await given), "solution.py": code };
  await d.api("POST", `/workspaces/${id}/files`, {
    do: "write",
    path: "",
    files: Object.fromEntries(Object.entries(all).map(([f, text]) => [`practice/${ref}/${f}`, text])),
    keep: false,
  });
  const r = (await d.api("POST", "/check/" + id, { path: `practice/${ref}/solution.py`, cases })).data as Checked;
  assert.equal(r.broken, undefined, r.broken);
  return { r, first: r.results[0], id };
}
const why = (t: Result) => (t.why ?? []).join(" ");
/** Each has a workspace of its own, so a few of them run beside each other. */
const all: [string, () => Promise<void>][] = [];
const it = (name: string, f: () => Promise<void>) => void all.push([name, f]);

const TREE = `class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


`;
const SEARCH = (loop: string, hi: string) => `def binary_search_index(nums, target):
    lo, hi = 0, len(nums) - 1
    while ${loop}:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = ${hi}
    return -1
`;

it("off by one: one number is enough to see it, and it is counted neither among the tests nor among what passes", async () => {
  const { r, first } = await check("binary-search-index", SEARCH("lo < hi", "mid - 1"));
  assert.equal(first.id, "smallest");
  assert.equal(first.ok, false);
  assert.deepEqual([first.call, first.got, first.want], ["binary_search_index([0], 0)", "-1", "0"]);
  assert.deepEqual(first.given?.input, { nums: [0], target: 0 });
  assert.equal(r.total, r.results.length - 1);
  assert.equal(r.passed, r.results.filter((t) => t.ok).length);
});

it("a loop without end is found beside the tests, which are not waited for", async () => {
  const t0 = performance.now();
  const { r, first } = await check("binary-search-index", SEARCH("lo <= hi", "mid"));
  // Every single test would have been given more than three seconds.
  assert.ok(performance.now() - t0 < 8000 * patience, "it takes no minute");
  assert.equal(first.error, "No end");
  assert.match(why(first), /in line \d+ then, with `.*lo = 0, hi = 0.*Nothing in it changes any more\./);
  assert.ok(first.own?.path.endsWith("solution.py"));
  const rest = r.results.at(-1)!;
  assert.equal(rest.id, "rest");
  assert.equal(rest.ok, null);
  assert.ok(r.passed < r.total);
});

it("what is wrong on small inputs is not tried on large ones, so nobody waits for them", async () => {
  // Every pair: seconds for a long list. Where no pair works, it returns the wrong thing.
  const { r, first } = await check(
    "two-sum-first-pair",
    `def two_sum_first_pair(nums, target):
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
    return []
`,
  );
  assert.deepEqual([first.id, first.call], ["smallest", "two_sum_first_pair([], 0)"]);
  assert.deepEqual(first.why, ["`nums` can be empty."]);
  const rest = r.results.at(-1)!;
  assert.deepEqual([rest.id, rest.ok, rest.name], ["rest", null, "3 large inputs"]);
  assert.match(rest.message!, /wrong on smaller ones already/);
  assert.ok(!r.results.some((t) => /Stopped after/.test(t.message ?? "")));
  assert.equal(r.grows, undefined);
});

it("a loop that catches everything ends too", async () => {
  const code = `${TREE}def max_depth(root):
    while True:
        try:
            while True:
                pass
        except BaseException:
            pass
`;
  const { first } = await check("maximum-depth", code);
  assert.equal(first.error, "No end");
});

it("where several answers would do, the rule is named, and both stand in the picture", async () => {
  const { first } = await check(
    "two-sum-first-pair",
    `def two_sum_first_pair(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        if target - x in seen:
            return [seen[target - x], i]
        seen[x] = i
    return [-1, -1]
`,
  );
  assert.match(why(first), /adds up as well\. Of several, the one with the smallest `i` counts/);
  for (const c of ["m ok", "m bad", "m both"]) assert.ok(first.given?.drawn?.includes(`class="${c}"`), c);
});

it("recursion: without a base case, and too deep for a long list only", async () => {
  const [a, b] = await Promise.all([
    check(
      "maximum-depth",
      TREE + "def max_depth(root):\n    return 1 + max(max_depth(root.left), max_depth(root.right))\n",
    ),
    check(
      "reverse-linked-list",
      `class ListNode:
    def __init__(self, val=0, next=None):
        self.val, self.next = val, next


def reverse_list(head):
    if head is None or head.next is None:
        return head
    new = reverse_list(head.next)
    head.next.next = head
    head.next = None
    return new
`,
    ),
  ]);
  assert.match(a.first.call!, /^max_depth\(root\)\nroot = \[\]$/);
  assert.equal(a.first.error, "AttributeError");
  assert.equal(b.first.error, "RecursionError");
  assert.match(b.first.call!, /… 99\d nodes$/);
  assert.match(why(b.first), /about a thousand times deep/);
  // The test itself says how long its list is, and not where its first node lies in memory.
  const large = b.r.results.find((t) => t.ok === false && t.id !== "smallest")!;
  assert.match(large.call!, /^reverse_list\(head\)\nhead = 100,000 nodes$/);
});

it("what is kept from one call to the next, what is only printed, and what is changed on the way", async () => {
  const [kept, printed, set] = await Promise.all([
    check(
      "all-subsets",
      `def all_subsets(nums, out=[]):
    def go(i, cur):
        if i == len(nums):
            out.append(cur)
            return
        go(i + 1, cur)
        go(i + 1, cur + [nums[i]])
    go(0, [])
    return sorted(out)
`,
    ),
    check(
      "max-subarray-sum",
      "def max_subarray_sum(nums):\n    best = cur = nums[0]\n    for x in nums[1:]:\n        cur = max(x, cur + x)\n        best = max(best, cur)\n    print(best)\n",
    ),
    check("common-values", "def common_values(a, b):\n    return set(a) & set(b)\n"),
  ]);
  assert.match(why(kept.first), /By itself this is right\. It goes wrong after `all_subsets\(/);
  assert.match(why(printed.first), /prints the answer, and returns None/);
  assert.match(why(set.first), /returns a set\. What is asked for is a list/);
});

it("an answer that is right and only too slow has no such input, and nobody waits for more of the same", async () => {
  const { r } = await check(
    "count-inversions",
    "def count_inversions(nums):\n    return sum(nums[i] > nums[j] for i in range(len(nums)) for j in range(i + 1, len(nums)))\n",
  );
  assert.ok(!r.results.some((t) => t.id === "smallest"));
  const said = r.results.flatMap((t) => (t.ok ? [] : [`${t.id}: ${t.message}`]));
  // On a busy machine the clock of the problem itself speaks first, in its own words.
  assert.ok(
    said.some((m) => /faster (way|approach)/.test(m)),
    said.join("\n"),
  );
  assert.ok(r.passed < r.total);
});

it("a right answer that the machine held up once is right, and one that only remembers the first try is not", async () => {
  // Some work for the processor, before every answer or before the first one only.
  const held = (first: string, seconds = 0.9) =>
    `import sys, time\n\n${first}\n\ndef pivot_index(nums):\n    if not hasattr(keep, "seen"):\n        keep.seen, t = True, time.process_time()\n` +
    `        while time.process_time() < t + ${seconds}: pass\n    left, total = 0, sum(nums)\n    for i, x in enumerate(nums):\n` +
    "        if 2 * left + x == total: return i\n        left += x\n    return -1\n";
  const once = (await check("pivot-index", held("keep = sys.modules['json']"))).r;
  assert.equal(once.passed, once.total, JSON.stringify(once.results.filter((t) => !t.ok)));
  // Another program had the processor meanwhile: the clock on the wall has gone on, and nothing was worked.
  const waited = held("class keep: pass")
    .replace(/while time.*: pass/, "time.sleep(1.6)")
    .replace("not hasattr", "len(nums) > 9 and not hasattr");
  const slept = (await check("pivot-index", waited)).r;
  assert.equal(slept.passed, slept.total, JSON.stringify(slept.results.filter((t) => !t.ok)));
  const always = (
    await check("pivot-index", held("class keep: pass", 1.8).replace("not hasattr", "len(nums) > 99 and not hasattr"))
  ).r;
  assert.ok(
    always.results.some((t) => !t.ok && /faster way/.test(t.message ?? "")),
    JSON.stringify(always.results),
  );
});

it("an input of one's own is judged by the reference, and what cannot be judged says why", async () => {
  const typed = [
    "[1, 2, 3], 3",
    "nums=[5], target=5",
    "binary_search_index([1, 2], 7)",
    "[1, 2",
    "[1, 2]",
    "'ab', 3",
    "__import__('os').getcwd(), 1",
    "",
  ];
  const good = SEARCH("lo <= hi", "mid - 1");
  const { r } = await check(
    "binary-search-index",
    good,
    typed.map((args) => ({ args })),
  );
  const own = r.results.filter((t) => t.id.startsWith("own-"));
  assert.deepEqual(
    own.map((t) => t.ok),
    [true, true, true, null, null, null, null, null],
  );
  assert.equal(own[0].got, "2");
  assert.match(own[3].message!, /cannot be read as the arguments of a call/);
  assert.match(own[4].message!, /It takes 2 arguments: `nums`, `target`\./);
  assert.match(own[5].message!, /`nums` is a list of whole numbers/);
  assert.match(own[6].message!, /cannot be read/);
  // They are tests like the others. What cannot be judged stands in nobody's way.
  assert.equal(r.passed, r.total);
  const bad = await check("binary-search-index", SEARCH("lo < hi", "mid - 1"), [{ args: "[1, 2, 3], 3" }]);
  assert.deepEqual(
    bad.r.results.slice(0, 2).map((t) => [t.id, t.ok]),
    [
      ["smallest", false],
      ["own-0", false],
    ],
  );
});

it("infinity is an answer like any other", async () => {
  const { first } = await check(
    "coin-change",
    "def coin_change(coins, amount):\n    return 0 if not amount else float('inf')\n",
  );
  assert.deepEqual([first.id, first.got, first.want], ["smallest", "inf", "-1"]);
});

it("one list that is put in many times, also when it is empty in the end", async () => {
  const { first } = await check(
    "all-subsets",
    `def all_subsets(nums):
    out, now = [], []
    def go(i):
        if i == len(nums):
            return out.append(now)
        go(i + 1)
        now.append(nums[i])
        go(i + 1)
        now.pop()
    go(0)
    return out
`,
  );
  assert.match(why(first), /one and the same list several times/);
});

it("an int where a float is asked for does not hide what else is wrong", async () => {
  const median = (half: string) =>
    `def median_two_sorted(a, b):\n    c = sorted(a + b)\n    n = len(c)\n    return c[n // 2] if n % 2 else (c[n // 2 - 1] + c[n // 2]) ${half}\n`;
  const [whole, only] = await Promise.all([
    check("median-two-sorted", median("// 2")),
    check("median-two-sorted", median("/ 2")),
  ]);
  assert.match(whole.first.want!, /\.5$/);
  assert.match(why(only.first), /is an int and .* is asked for/);
});

it("one of many random inputs says what came back, and an endless loop does not want a faster way", async () => {
  const { r } = await check(
    "course-schedule",
    "def can_finish(num_courses, prerequisites):\n    return len({a for a, _ in prerequisites}) < num_courses\n",
  );
  const batch = r.results.find((t) => /^Wrong on the random input \d+ of \d+\.$/.test(t.message ?? ""));
  assert.equal(batch?.returned, "True");
  assert.match(batch.call!, /^can_finish\(\d+, \[\[/);
  const loop = await check(
    "lower-bound",
    `def lower_bound(nums, target):
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < target:
            lo = mid
        else:
            hi = mid
    return lo
`,
  );
  assert.equal(loop.first.error, "No end");
  assert.ok(!loop.r.results.some((t) => /faster/.test(t.message ?? "")), JSON.stringify(loop.r.results.slice(0, 3)));
});

it("a loop that fills a list says which, and one outside of the function is found as well", async () => {
  const grows = await check(
    "has-duplicate",
    "def has_duplicate(nums):\n    seen, i = [], 0\n    while i < len(nums):\n        seen.append(nums[i])\n    return len(set(seen)) < len(seen)\n",
  );
  assert.equal(grows.first.error, "No end");
  assert.match(why(grows.first), /`seen` keeps growing\.$/);
  assert.doesNotMatch(why(grows.first), /Nothing in it changes/);
  const outside = await check("has-duplicate", "while True:\n    pass\ndef has_duplicate(nums):\n    return True\n");
  assert.deepEqual([outside.first.error, outside.first.own?.line], ["No end", 2]);
});

it("what a printing or a yielding function gets to hear", async () => {
  const { first } = await check("has-duplicate", "def has_duplicate(nums):\n    for x in nums:\n        yield x\n");
  assert.equal(first.got, "<generator object has_duplicate>");
  assert.match(why(first), /There is a `yield` in it/);
});

it("nothing of the solutions is written into the workspace", async () => {
  const { id } = await check("binary-search-index", SEARCH("lo < hi", "mid - 1"));
  const names = (await d.api("GET", `/workspaces/${id}/names`)).data as string[] | { names: string[] };
  assert.ok(!/brute|own\.py|judge|smallest/.test(JSON.stringify(names)), JSON.stringify(names));
});

describe("an answer to a problem of the sheet", { concurrency: 3 }, () => {
  for (const [name, f] of all) test(name, (t) => (here ? f() : t.skip("the sheet is not on this machine")));
});
