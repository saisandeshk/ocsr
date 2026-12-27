// Finding again what was said in a video.
import assert from "node:assert/strict";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { places } from "../server/modules/said.ts";
import { startDesk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

const lines = [
  "Welcome to the lecture.", "Today we look at the derivative", "of a simple function,", "and what it tells us.",
  ...Array.from({ length: 20 }, (_, i) => `Something else entirely, part ${i}.`),
  "The chain rule", "says how derivatives multiply,", "so the derivative of the whole", "is a product of derivatives.",
  ...Array.from({ length: 20 }, (_, i) => `More of something else, part ${i}.`),
  "L’Hôpital's rule comes later.",
].map((text, i) => ({ at: i * 5, for: 5, text })); // prettier-ignore

test("words that are said close together are found, the place that is about them first", () => {
  const [a, b] = places(lines, ["derivative", "rule"]);
  assert.equal(b, undefined);
  assert.ok(a.at >= 21 * 5 && a.at <= 25 * 5, `${a.at}: at most a breath before it`);
  assert.match(a.text, /The chain rule says how derivatives multiply, so the derivative/);
  const two = places(lines, ["deriv"]);
  assert.equal(two.length, 2, "the beginning of a word is enough, and it was said in two places");
  assert.ok(two[0].at > 100, "it was said there more than once");
});
test("nothing is found when a word is missing, or only stands inside another", () => {
  assert.deepEqual(places(lines, ["derivative", "tokenizer"]), []);
  assert.deepEqual(places(lines, ["ivative"]), []);
  assert.deepEqual(places(lines, ["lecture", "product"]), [], "both are said, but far from each other");
  assert.equal(places(lines, ["lhopitals"]).length, 1, "without its accents and its apostrophe");
});
test("a shelf of lectures is looked through without holding up the desk", async () => {
  const cache = scratch("ocsr-said");
  mkdirSync(join(cache, "video"));
  const many = Array.from({ length: 2400 }, (_, i) => ({ ...lines[i % lines.length], at: i * 2 }));
  for (let v = 100; v < 220; v++) {
    writeFileSync(join(cache, `video/lecture_${v}.lines.json`), JSON.stringify({ lang: "en", lines: many }));
    writeFileSync(join(cache, `video/youtube-lecture_${v}.json`), JSON.stringify({ title: `Lecture ${v}` }));
  }
  const d = await startDesk({ env: { OCSR_CACHE: cache } });
  try {
    const t = performance.now();
    let all = 0;
    let slowest = 0;
    const found = d.api("GET", "/said?q=derivative").finally(() => (all = performance.now() - t));
    while (!all) {
      const from = performance.now();
      await fetch(d.base + "/health");
      slowest = Math.max(slowest, performance.now() - from);
    }
    assert.equal((await found).data.length, 6);
    assert.ok(slowest < all / 2, `${Math.round(slowest)} of ${Math.round(all)} ms`);
  } finally {
    await d.stop();
  }
});
