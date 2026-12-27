// How the time of an answer grows: what is said for which numbers, and that a check leads to it.
import assert from "node:assert/strict";
import { test } from "node:test";
import { grown, pace, type Measured } from "../server/modules/practice/growth.ts";
import type { Judging } from "../server/modules/content/problem.ts";
import { startDesk } from "./lib/desk.ts";

const judging = (goal?: string, solution = "return 0") => ({ goal, solution }) as Judging;
const at = (sizes: number[], mine: (n: number) => number, theirs: (n: number) => number, o: Partial<Measured> = {}) =>
  ({
    of: "ms",
    by: "double",
    what: "input",
    single: true,
    numbers: true,
    cut: null,
    points: sizes.map((n) => [n, mine(n), theirs(n)]),
    ...o,
  }) as Measured;
const said = (m: Measured, goal = "O(n)", code = "", slow = false, solution?: string) =>
  grown(m, judging(goal, solution), code, "solution.py", slow);
const doubling = [1000, 2000, 4000, 8000, 16000];
// The noise of a busy machine, the same in every run of this test.
const shaky = (f: (n: number) => number, by: number) => {
  let i = 0;
  return (n: number) => f(n) * (1 + by * [0.9, -0.2, 0.6, 0, 1][i++ % 5]);
};

test("the pace of numbers, and whether they keep it", () => {
  assert.deepEqual(pace([1, 2, 4, 8]), { by: 2, even: true });
  assert.equal(pace([1, 5, 5.2, 30, 31])!.even, false);
  assert.equal(pace([1, 4])!.even, false, "two points say little");
  assert.equal(pace([1, 17])!.even, true, "unless the step is one that no noise makes");
  assert.equal(pace([1]), null);
  assert.equal(pace([0, 1, 2]), null);
});

test("one pass is as the reference, pairs are not, and noise changes neither", () => {
  const one = said(
    at(
      doubling,
      shaky((n) => n / 1e3, 0.1),
      (n) => n / 1e3,
    ),
  )!;
  assert.match(
    one.say[0],
    /^Twice the input takes (1\.9|2\.0) times as long\. The reference, `O\(n\)`, grows in the same way\.$/,
  );
  assert.equal(one.where, undefined);
  const pairs = said(
    at(
      doubling,
      shaky((n) => n ** 2 / 1e6, 0.1),
      (n) => n / 1e4,
    ),
    "O(n)",
    "",
    true,
  )!;
  assert.match(
    pairs.say.join(" "),
    /^Twice the input takes (3\.9|4\.0) times as long: about `n\^2`\. The reference, `O\(n\)`, takes 2\.0 times as long\./,
  );
  assert.match(pairs.say.at(-1)!, /For 16,000 it needs 1\.6 ms, and yours 282 ms\.$/);
});

test("n log n is not told from n by the clock: that it sorts is", () => {
  const nlogn = (n: number) => (n * Math.log2(n)) / 1e4;
  const code = "def f(a):\n    return sorted(a)[0]";
  const s = said(
    at(doubling, nlogn, (n) => n / 1e3),
    "O(n)",
    code,
  )!.say.join(" ");
  assert.match(s, /grows in the same way\. Yours sorts, though\./);
  assert.doesNotMatch(said(at(doubling, nlogn, nlogn), "O(n log n)", code)!.say.join(" "), /sorts/);
  assert.doesNotMatch(said(at(doubling, nlogn, nlogn), "O(n)", code, false, code)!.say.join(" "), /sorts/);
  assert.doesNotMatch(said(at(doubling, nlogn, nlogn), "O(n)", "# not sorted()\nreturn 1")!.say.join(" "), /sorts/);
});

test("where it goes: how often a line runs, or what is hidden in it", () => {
  const slow = at(
    doubling,
    (n) => n ** 2 / 1e6,
    (n) => n / 1e4,
  );
  const line = {
    no: 4,
    text: "if a[i] == a[j]:",
    sizes: [256, 512],
    runs: [32640, 130816],
    each: [1e-7, 1e-7],
  } as const;
  const often = said({ ...slow, line: line as any }, "O(n)", "", true)!;
  assert.equal(
    often.where,
    "Most of the time goes into `if a[i] == a[j]:`. It runs 32,640 times for 256 and 130,816 times for 512.",
  );
  assert.deepEqual(often.at, { path: "solution.py", line: 4 });
  const hidden = said({
    ...slow,
    line: { ...line, text: "if x in rest:", runs: [256, 512], each: [1e-6, 2e-6] } as any,
  })!;
  assert.match(
    hidden.where!,
    /but each time takes 2\.0 times as long for the larger one: there is a loop inside this line\.$/,
  );
});

test("one more at a time: combinations, and calls of itself", () => {
  const sizes = [15, 16, 17, 18, 19];
  const m = at(
    sizes,
    (n) => 2 ** n / 1e4,
    (n) => n / 100,
    { by: "one" },
  );
  assert.match(said(m, "O(n)", "", true)!.say[0], /^One more in the input takes 2\.0 times as long: about `2\^n`\.$/);
  const calls = { name: "climb", sizes: [24, 25] as [number, number], runs: [150049, 242785] as [number, number] };
  const fib = said(
    { ...m, what: "n", calls, points: sizes.map((n) => [n, 1.618 ** n / 100, 0.002]) },
    "O(n)",
    "",
    true,
  )!;
  assert.match(
    fib.say.join(" "),
    /^An n larger by one takes 1\.6 times as long\. The reference, `O\(n\)`, is far below that\./,
  );
  assert.equal(fib.where, "`climb` is called 150,049 times for 24 and 242,785 times for 25.");
});

test("reads are counted, not timed", () => {
  const halving = at(
    doubling,
    (n) => Math.ceil(Math.log2(n)),
    (n) => Math.ceil(Math.log2(n)),
    { of: "reads" },
  );
  assert.deepEqual(said(halving, "O(log n)")!.say, [
    "In a list of 16,000 it reads 14 numbers, and about 1 more each time the list doubles. That is `log n`.",
  ]);
  const all = at(
    doubling,
    (n) => n,
    (n) => Math.ceil(Math.log2(n)),
    { of: "reads" },
  );
  assert.match(
    said(all, "O(log n)", "", true)!.say.join(" "),
    /^Twice the list takes 2\.0 times as many reads: 16,000 for a list of 16,000\. The reference, `O\(log n\)`, reads 14 of them\.$/,
  );
});

test("what cannot be told is not told", () => {
  assert.equal(
    said(
      at(
        [],
        () => 1,
        () => 1,
      ),
    ),
    null,
    "too fast to be measured",
  );
  assert.equal(
    said(
      at(
        [8000, 16000],
        (n) => n / 1e4,
        (n) => n / 1e4,
      ),
    ),
    null,
    "one step",
  );
  const wild = at(
    doubling,
    (n) => [1, 5, 5.2, 30, 31][doubling.indexOf(n)],
    (n) => n / 1000,
  );
  assert.equal(said(wild), null, "times that jump about");
  const two = at(
    doubling,
    (n) => n ** 2 / 1e6,
    (n) => n ** 2 / 1e6,
    { single: false },
  );
  assert.doesNotMatch(said(two, "O(n * m)")!.say.join(" "), /n\^2/, "with two sizes nobody knows which");
  const large = said(
    at(
      [],
      () => 1,
      () => 1,
      { cut: 8 },
    ),
    "O(n)",
    "",
    true,
  )!;
  assert.match(
    large.say[0],
    /^With only 8 in the input it was not done after 350 ms\. .* how large the numbers are\.$/,
  );
});

test("a check leads to it, and it is kept", async (t) => {
  const d = await startDesk();
  t.after(() => d.stop());
  if ((await d.api("GET", "/doc/trentorch/sheet-has-duplicate")).status !== 200) return t.skip("no TrenTorch here");
  const { id } = (await d.api("POST", "/workspaces", { name: "Growth" })).data;
  const ref = "sheet-has-duplicate";
  const { files } = (await d.api("GET", `/doc/trentorch/${ref}`)).data;
  const path = `practice/${ref}/solution.py`;
  const write = (text: string) =>
    d.api("POST", `/workspaces/${id}/files`, { do: "write", path: "", files: { [path]: text }, keep: false });
  await d.api("POST", `/workspaces/${id}/files`, {
    do: "write",
    path: "",
    files: Object.fromEntries(files.map((f: any) => [`practice/${ref}/${f.path}`, f.text])),
    keep: false,
  });
  const grow = async () => (await d.api("POST", `/growth/${id}`, { path })).data;
  const slow =
    "def has_duplicate(nums):\n    for i, x in enumerate(nums):\n        if x in nums[:i]:\n            return True\n    return False\n";
  await write(slow);
  assert.equal(await grow(), null, "nothing was checked yet");
  assert.equal((await d.api("POST", `/check/${id}`, { path })).data.grows, true);
  // Where nothing can be told for all that runs beside it, it says nothing.
  let g = await grow();
  for (let i = 0; !g && i < 4; i++) g = await grow();
  // Where something else runs beside it, the times are uneven, and only the last step is told.
  assert.match(
    g.say[0],
    /^(Twice the input takes [34]\.\d times as long: about `n\^2`|From [\d,]+ to [\d,]+ it takes [2-6]\.\d times as long)\.$/,
  );
  assert.match(g.where, /`if x in nums\[:i\]:`.* there is a loop inside this line\.$/);
  assert.equal(g.at.line, 3);
  assert.ok(g.points.length >= 3);
  assert.deepEqual((await d.api("GET", `/check/${id}?path=${encodeURIComponent(path)}`)).data.last.result.grows, g);
  // Of an answer that is wrong there is nothing to say, and none is measured that nobody has checked.
  await write("def has_duplicate(nums):\n    return len(nums) > 2\n");
  assert.equal(await grow(), null);
  assert.equal((await d.api("POST", `/check/${id}`, { path })).data.grows, undefined);
  assert.equal(await grow(), null);
});
