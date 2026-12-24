import assert from "node:assert/strict";
import { test } from "node:test";
import { compare, lines, merge } from "../shared/merge.ts";

const apply = (a: string[], b: string[]) => {
  const out: string[] = [];
  let at = 0;
  for (const h of compare(a, b)) {
    out.push(...a.slice(at, h.a0), ...b.slice(h.b0, h.b1));
    at = h.a1;
  }
  return [...out, ...a.slice(at)];
};

test("a comparison turns one text into the other, whatever they are", () => {
  let seed = 7;
  const rnd = (n: number) => (seed = (seed * 48271) % 2147483647) % n;
  for (let round = 0; round < 3000; round++) {
    const a = Array.from({ length: rnd(14) }, () => "abcd"[rnd(4)]);
    const b = Array.from({ length: rnd(14) }, () => "abcd"[rnd(4)]);
    assert.deepEqual(apply(a, b), b);
    assert.ok(compare(a, b).reduce((s, h) => s + h.a1 - h.a0 + h.b1 - h.b0, 0) <= a.length + b.length);
  }
  assert.deepEqual(compare(lines("a\nb\nc"), lines("a\nX\nc")), [{ a0: 1, a1: 2, b0: 1, b1: 2 }]);
  const big = Array.from({ length: 20000 }, (_, i) => "x" + i);
  const other = big.map((l) => l + "!");
  const t = performance.now();
  assert.deepEqual(apply(big, other), other);
  assert.ok(performance.now() - t < 1500);
});
test("two edits of one text are merged when they are apart, and refused when they meet", () => {
  const base = "one\ntwo\nthree\nfour\nfive\nsix";
  assert.equal(
    merge(base, base.replace("one", "ONE"), base.replace("five", "FIVE")),
    "ONE\ntwo\nthree\nfour\nFIVE\nsix",
  );
  assert.equal(merge(base, base + "\nseven", "zero\n" + base), "zero\n" + base + "\nseven");
  assert.equal(merge(base, base.replace("two", "2"), base.replace("two", "zwei")), null);
  assert.equal(merge(base, base.replace("two", "2"), base.replace("two", "2")), base.replace("two", "2"));
  assert.equal(merge(base, base.replace("two\n", ""), base.replace("six", "6")), "one\nthree\nfour\nfive\n6");
  assert.equal(merge("", "a", "b"), null);
  assert.equal(merge("a", "a", ""), "");
  assert.equal(merge("a\n", "a\nb\n", "a\n"), "a\nb\n");
});
