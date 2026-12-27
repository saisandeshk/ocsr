// The courses as a whole: what their own files say of them, and that a course is a route on which every lesson stands once.
import assert from "node:assert/strict";
import { join } from "node:path";
import { test } from "node:test";
import { Library } from "../server/modules/content/library.ts";
import { brief, coursesOf } from "../shared/courses.ts";
import { material } from "./lib/material.ts";
import { scratch } from "./lib/scratch.ts";

const lib = new Library(join(scratch("ocsr-shelf"), "cache"), material());
const [garden, lamps] = lib.atlas.courses;

test("a course says in its own words what it and its parts are about", () => {
  assert.equal(lamps.title, "Lamps from First Principles");
  assert.equal(lamps.text, "A lamp with two buttons becomes a computer, `bit` by bit.", "from its box");
  assert.equal(garden.text, "A garden is grown here, from the first seed. It needs water.", "from its first words");
  assert.deepEqual(
    lamps.parts.map((p) => [p.no, p.title]),
    [
      [0, "A Lamp"],
      [1, "Counting Letters"],
      [40, "Far Away"],
    ],
  );
  const [lamp, letters, far] = lamps.parts.map((p) => p.text);
  assert.equal(lamp, "What `one` lamp can remember.", "from the list, and not from the sentence that names it too");
  assert.equal(letters, "Rows of lamps that count.");
  assert.match(far, /^Dr\. A\. B\. Lamp said it first\. Nobody has been here for long\./, "from its own page");
  assert.ok(far.length < 330 && /\.$/.test(far), "in whole sentences: " + far);
  assert.equal(garden.parts[0].text, "A seed is small.");
});
test("each lesson has its line: the one from the table of its part, or the sentence it begins with", () => {
  assert.deepEqual(lib.linesOf("computer-systems"), {
    "computer-systems/on-and-off": "A lamp that stays on <code>remembers</code>.",
    "computer-systems/two-buttons": "With two buttons one can ask and answer.",
    "computer-systems/a-row-of-lamps": "A row of lamps is a number.",
    "computer-systems/letters-in-a-row": "Every letter has its lamp.",
  });
  assert.throws(() => lib.linesOf("nothing"), /no such course/);
});
test("as a route it has every lesson once, in the order in which it was written, also those that no station has", () => {
  const [, r] = coursesOf(lib.atlas);
  assert.equal(r.title, "Lamps");
  assert.equal(r.path, "core", "the line on which most of it lies");
  assert.deepEqual(
    r.stages.map((g) => [g.no, g.steps.map((s) => `${s.no} ${s.title}: ${s.topic}`)]),
    [
      ["0", ["0.1 On and Off: dev-environment", "0.2 Two Buttons: dev-environment"]],
      ["1", ["1.1 A Row of Lamps: c-programming", "1.2 Letters in a Row: c-programming"]],
      ["40", ["40.1 The Last Lamp: "]],
    ],
  );
  assert.ok(r.stages.every((g) => g.steps.every((s) => s.key === s.ref && s.kind === "lesson")));
  assert.deepEqual(r.course, {
    more: [
      { ref: "computer-systems/about", title: "About this course" },
      { ref: "computer-systems/appendix-words", title: "Appendix A: Words" },
    ],
  });
});
test("a title is told without what all of them have in it", () => {
  assert.equal(brief("Databases From First Principles"), "Databases");
  assert.equal(brief("LLMs from Scratch"), "LLMs from Scratch");
  assert.equal(brief("Mathematics for LLMs, From the Inside Out"), "Mathematics for LLMs, From the Inside Out");
});
