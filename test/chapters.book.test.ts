// A book becomes a course: out of what its outline says, whichever way it was made. The outlines are made up, after the kinds there are.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { Pages } from "../client/src/features/course/run.ts";
import { bookOf } from "../shared/chapters.ts";
import type { Heading } from "../shared/pdf.ts";

/** "1 Trees @12", indented by its level. A y after the point: "@12.5" is the middle of page 12. */
const outline = (text: string): Heading[] =>
  text
    .split("\n")
    .filter((l) => l.trim())
    .map((l) => {
      const [, room, no, title, at] = /^( *)(?:(\d[\d.]*|[A-Z](?:\.\d+)?) )?(.*?) @([\d.]+)$/.exec(l)!;
      const [page, y] = at.split(".");
      return { ...(no ? { no } : {}), title, page: +page, y: y ? +`0.${y}` : 0, depth: room.length / 2 };
    });
const book = (text: string, more: object = {}) =>
  bookOf({ id: "b", title: "All of It", pages: 100, outline: outline(text), ...more });
/** Every stage with its steps, as words. */
const said = (text: string) =>
  book(text).stages.map((g) => [
    g.title,
    ...g.steps.map((s) => `${s.no ? s.no + " " : ""}${s.title}${s.what === "assignment" ? " (work)" : ""}`),
  ]);

describe("the chapters of a book", () => {
  test("chapters are stages and sections are steps; what stands around them is left out", () => {
    assert.deepEqual(
      said(`Cover @1
Contents @3
Preface @5
  Who should read this @6
1 Lists @10
  1.1 Nodes @11
  1.2 Two ways @14.5
  Summary @17
  Exercises @18
2 Trees @20
  2.1 Roots @20
  References @29
Index @95`),
      [
        ["1 Lists", "1.1 Nodes", "1.2 Two ways", "Exercises (work)"],
        ["2 Trees", "2.1 Roots"],
      ],
    );
  });
  test("parts are above the chapters, and a chapter may come before the first part", () => {
    assert.deepEqual(
      said(`1 Introduction @1
  1.1 Why @2
1 Basics @10
  2 Lists @11
    2.1 Nodes @12
  3 Trees @20
    3.1 Roots @21
2 More @30
  4 Graphs @31
    4.1 Edges @32
Appendix @60
  A Notation @60`),
      [
        ["1 Introduction", "1.1 Why"],
        ["2 Lists", "2.1 Nodes"],
        ["3 Trees", "3.1 Roots"],
        ["4 Graphs", "4.1 Edges"],
        ["A Notation", "A Notation"],
      ],
    );
  });
  test("without numbers the first level that has parts of its own counts, and exercises beside the chapters belong to the last one", () => {
    assert.deepEqual(
      said(`All of it @1
Lists @5
  Nodes @5
Trees @20
  Roots @21
Exercises @30`),
      [
        ["Lists", "Nodes"],
        ["Trees", "Roots", "Exercises (work)"],
      ],
    );
    // The whole book under one heading.
    assert.equal(said(`Contents @1\n  1 Lists @5\n  2 Trees @9\n  3 Graphs @12`).length, 3);
    assert.deepEqual(book("Contents @1").stages, []);
  });
  test("each step says from where to where, with the number that is printed on the page", () => {
    const b = book(
      "1 Lists @10\n  1.1 Nodes @11.25\n  1.2 Ways @14.5\n  Summary @17\n2 Trees @20\n  2.1 Roots @21\nIndex @90",
      {
        labels: Array.from({ length: 100 }, (_, i) => String(i - 8)),
      },
    );
    const links = b.stages.flatMap((g) => g.steps.flatMap((s) => s.links));
    assert.deepEqual(
      links.map((l) => [l.title, l.at, l.to]),
      [
        // The pages before the first section belong to it, and what comes after the last to that.
        ["p. 1", { page: 10, y: 0 }, { page: 14, y: 0.5 }],
        ["p. 5", { page: 14, y: 0.5 }, { page: 20, y: 0 }],
        ["p. 11", { page: 20, y: 0 }, { page: 90, y: 0 }],
      ],
    );
    assert.ok(links.every((l) => l.as === "pdf" && l.ref === "b"));
  });
});

test("a section is read when somebody has gone through it, and not when they leaped to its end or only turned the pages", () => {
  /** Goes from place to place, and stays so long at each. */
  const go = (seconds: number, ...at: [number, number][]) => {
    const p = new Pages();
    at.forEach(([page, y], i) => p.to({ page, y }, i * seconds * 1000));
    return p;
  };
  const [at, to] = [
    { page: 10, y: 0.5 },
    { page: 14, y: 0.2 },
  ];
  assert.ok(go(40, [10, 0.5], [11, 0], [12, 0], [13, 0], [14, 0]).has(at, to));
  assert.ok(!go(1, [10, 0.5], [11, 0], [12, 0], [13, 0], [14, 0]).has(at, to), "a second for each page");
  assert.ok(go(40, [12, 0], [13, 0], [14, 0]).has(at, to), "whoever goes on in the middle");
  assert.ok(!go(40, [10, 0.5], [14, 0]).has(at, to), "a leap");
  assert.ok(!go(40, [13, 0.8], [14, 0]).has(at, to), "only its end");
  assert.ok(
    go(40, [2, 0], [10, 0.5], [11, 0.5], [12, 0.5], [13, 0.5], [14, 0.1]).has(at, to),
    "a leap to its beginning",
  );
  assert.ok(!go(40, [10, 0.5], [11, 0]).has({ page: 12 }, { page: 13 }), "what comes later");
});
