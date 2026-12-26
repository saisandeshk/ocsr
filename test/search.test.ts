import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { meant, type SearchAnswer } from "../shared/search.ts";
import { readable, titled } from "../shared/tex.ts";
import { startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let here = false;
const ask = async (q: string, more = "") =>
  (await d.api("GET", `/search?q=${encodeURIComponent(q)}${more}`)).data as SearchAnswer;
before(async () => {
  d = await startDesk();
  here = (await d.api("GET", "/content")).data.sources.every((x: any) => x.here);
  if (here)
    for (let i = 0; i < 120; i++) {
      const a = await ask("pointer");
      if (a.hits.length && !a.building) break;
      await new Promise((r) => setTimeout(r, 500));
    }
});
after(() => d.stop());

test("a meaning is shown for the word that was asked for, and not for one that only speaks of it", () => {
  for (const [name, asked] of [
    ["Pointer", "pointers"],
    ["Hash table", "hash tab"],
    ["Backpropagation", "backprop"],
    ["Cache line", "what is a cache line"],
    ["Bit", "bits"],
    ["Rasterization", "rasterize"],
  ])
    assert.ok(meant(name, asked), `${asked} asks for ${name}`);
  for (const [name, asked] of [
    ["Modular monolith", "six programs"],
    ["Race condition", "two threads"],
    ["Hash table", "language model"],
    ["Stack", "start"],
  ])
    assert.ok(!meant(name, asked), `${asked} does not ask for ${name}`);
});
test("formulas read as text", () => {
  assert.equal(readable("\\dfrac{\\partial f}{\\partial x}"), "∂f/∂x");
  assert.equal(readable("x^2 + \\sqrt{b^2 - 4ac}"), "x² + √(b² - 4ac)");
  assert.equal(readable("\\mathbf{x} \\in \\mathbb{R}^{n}"), "x ∈ℝⁿ");
  assert.equal(readable("\\sqrt{d_k}"), "√d_k", "what one can type is found");
  assert.equal(titled("Why attention divides by $\\sqrt{d_k}$"), "Why attention divides by √dₖ");
  assert.equal(titled("From $x_{i-1}$ to $d_{model}$ for $5"), "From xᵢ₋₁ to d_model for $5");
});
test("a word gives its meaning first, a title its lesson", async (t) => {
  if (!here) return t.skip();
  const w = (await ask("sentinel")).hits[0];
  assert.equal(w.kind, "word");
  assert.match(w.text, /\w{4}/);
  const l = (await ask("deadlock")).hits.filter((h) => h.kind === "lesson");
  assert.ok(l.slice(0, 2).some((h) => /^Deadlocks?$/.test(h.title)));
  assert.ok((await ask("3blue1brown")).hits.some((h) => h.kind === "resource" && /Linear Algebra/.test(h.title)));
});
test("looked for by its name, a page opens at its beginning; by what it says, at the place", async (t) => {
  if (!here) return t.skip();
  const named = (await ask("reorder a playlist")).hits.find((h) => h.kind === "exercise")!;
  assert.match(named.title, /^Reorder a playlist/);
  assert.equal(named.anchor, "");
  const said = (await ask("queue at the cinema")).hits.find((h) => h.kind === "lesson")!;
  assert.match(said.title, /Recursion/);
  assert.notEqual(said.anchor, "");
});
test("slips of the finger and short names are understood", async (t) => {
  if (!here) return t.skip();
  assert.equal((await ask("transactoin")).instead, "transaction");
  assert.ok(
    (await ask("segfault")).hits.some((h) => /segmentation/i.test(h.title + h.text.replace(/[\x02\x03]/g, ""))),
  );
  assert.ok((await ask("b+ tree")).hits.length > 5);
});
test("odd questions are answered with calm", async (t) => {
  if (!here) return t.skip();
  for (const q of [
    "",
    "   ",
    '"',
    '""',
    "*",
    "AND OR NOT",
    "a:b:c",
    "(((",
    "x".repeat(500),
    "';drop table s;--",
    "->",
    "日本語",
    "NEAR(a b)",
    "^",
    "-",
  ]) {
    const r = await d.api("GET", "/search?q=" + encodeURIComponent(q));
    assert.equal(r.status, 200, q);
    assert.ok(Array.isArray(r.data.hits));
  }
});
test("it is quick, and the desk's topic comes first", async (t) => {
  if (!here) return t.skip();
  const times: number[] = [];
  for (const q of [
    "p",
    "po",
    "poi",
    "pointer",
    "pointer ar",
    "pointer arithmetic",
    "gradient",
    "gradient descent",
    "page fault",
    "tcp",
  ]) {
    const t0 = performance.now();
    await ask(q);
    times.push(performance.now() - t0);
  }
  times.sort((a, b) => a - b);
  assert.ok(times[5] < 200, `median ${times[5].toFixed(0)} ms`);
  const plain = (await ask("fork")).hits.find((h) => h.kind === "word")!;
  const mine = (await ask("fork", "&topic=operating-systems")).hits.find((h) => h.kind === "word")!;
  assert.ok(plain && mine);
  assert.ok(mine.topics.includes("operating-systems") || mine.score >= plain.score);
});
