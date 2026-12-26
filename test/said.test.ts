// Finding again what was said in a video.
import assert from "node:assert/strict";
import { test } from "node:test";
import { places } from "../server/modules/said.ts";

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
