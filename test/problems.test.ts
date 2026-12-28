// The problems that were worked over for this desk (content/problems): each stands in the place of one of TrenTorch's, its page is
// made without faults, and nothing is missing on it. Whether their programs are right is what content/problems/check.py tries.
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { Library } from "../server/modules/content/library.ts";
import { problemDoc, solutionOf } from "../server/modules/content/problem.ts";
import { Folder } from "../server/modules/content/sources.ts";
import { root } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

const dir = join(root, "content/problems");
// Python may have left a folder of its own (__pycache__) beside them.
const all = readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
  e.isDirectory() && !e.name.startsWith("_") ? [e.name] : [],
);
const FILES = ["README.md", "starter.py", "tests.py", "solution.py", "problem.json"];
const read = (name: string, file: string) =>
  existsSync(join(dir, name, file)) ? readFileSync(join(dir, name, file), "utf8") : "";
/** Written anew. The others are TrenTorch's own, with something added or a file mended. */
const names = all.filter((n) => read(n, "README.md"));
const mended = all.filter((n) => !names.includes(n));
/** Says at once what is wrong with all of them, and not only with the first. */
const none = (faults: string[]) => assert.deepEqual(faults, []);

test("each folder has a page, and only files that the desk looks for", () => {
  assert.ok(names.length);
  none(all.filter((n) => !readdirSync(join(dir, n)).length));
  const known = (n: string) => (mended.includes(n) ? [...FILES, "afterwards.md"] : FILES);
  none(all.flatMap((n) => readdirSync(join(dir, n)).flatMap((f) => (known(n).includes(f) ? [] : [`${n}/${f}`]))));
});

test("the starter names what is to be written, and gives nothing away", () => {
  const defs = (text: string) => [...text.matchAll(/^(?:def|class) ([A-Za-z]\w*)/gm)].map((m) => m[1]);
  for (const n of names) {
    const starter = read(n, "starter.py");
    if (!starter) continue;
    if (starter.startsWith("-- @schema")) {
      assert.match(starter, /-- @query\n-- Columns: [\w, ]+\n$/, `${n}: the tables, and which columns are asked for`);
      continue;
    }
    assert.match(starter, /^ +\.\.\.$/m, `${n}: something is left to write`);
    assert.doesNotMatch(starter, /^\s*#(?! Ready to use:$)|TODO/m, `${n}: a comment stands in the starter`);
    const solved = defs(read(n, "solution.py"));
    none(defs(starter).flatMap((d) => (solved.includes(d) ? [] : [`${n}: the solution has no ${d}`])));
  }
});

test("the tests have names that say what they try", () => {
  const faults: string[] = [];
  for (const n of names) {
    const tests = [...read(n, "tests.py").matchAll(/^def test_(\w+)/gm)].map((m) => m[1]);
    if (!read(n, "tests.py")) continue;
    assert.ok(tests.length >= 4, `${n} has ${tests.length} tests`);
    assert.equal(new Set(tests).size, tests.length, `${n}: two tests of one name, and Python runs only the last`);
    faults.push(...tests.filter((t) => t.split("_").length < 3).map((t) => `${n}: ${t}`));
  }
  none(faults);
});

test("an answer that begins with a number keeps it", () => {
  // Markdown makes a list of "0. The line is flat there", and the answer is gone.
  const lost = /<\/summary>\s*\n(\d+[.)] .*)/g;
  none(
    all.flatMap((n) =>
      ["README.md", "afterwards.md"].flatMap((f) => [...read(n, f).matchAll(lost)].map((m) => `${n}/${f}: ${m[1]}`)),
    ),
  );
});

const nowhere = { path: join(scratch("ocsr-problems"), "nowhere") };
const lib = new Library(scratch("ocsr-problems"), {
  ...{ courses: nowhere, roadmap: nowhere, oser: nowhere, atlas: nowhere },
});
const own = new Folder(root, ["content/problems"], true);

test("what was added to a problem of TrenTorch's stands on its page: questions for later, with answers", async (t) => {
  const { trentorch } = lib.index;
  const tree = lib.trees.trentorch;
  if (!trentorch || !tree) return t.skip("TrenTorch is not on this machine");
  const faults: string[] = [];
  for (const n of mended) {
    const p = trentorch.problems[`trentorch/${n}`];
    if (!p) {
      faults.push(`${n}: TrenTorch has no problem of this name`);
      continue;
    }
    const doc = await problemDoc(trentorch, p, tree, own, []);
    const { broken = [], dead = [] } = doc.faults ?? {};
    faults.push(...[...broken, ...dead].map((x) => `${n}: ${x}`));
    if (doc.by !== "TrenTorch") faults.push(`${n}: by ${doc.by}`);
    if (!read(n, "afterwards.md")) continue;
    if (doc.questions.length < 2 || doc.questions.length > 3) faults.push(`${n}: ${doc.questions.length} questions`);
    if (!doc.toc.some((x) => x.id === "check")) faults.push(`${n}: they stand nowhere`);
  }
  none(faults);
});

test("what is put right in TrenTorch's texts stands there as it is said to", (t) => {
  const tree = lib.trees.trentorch as any;
  if (!tree) return t.skip("TrenTorch is not on this machine");
  const words: { in: string; from: string; to: string }[] = JSON.parse(readFileSync(join(dir, "mended.json"), "utf8"));
  const at = (w: { in: string }) => "TrenTorch_Web/data/app_data/" + w.in;
  // A line at the top of a file is given with its beginning only.
  none(words.filter((w) => tree.tree.read(at(w)).split(w.from).length < 2).map((w) => `${w.in}: ${w.from}`));
  for (const w of words) assert.ok(tree.read(at(w)).includes(w.to), w.to);
});

test("every page is made without faults and has all its parts", async (t) => {
  const { trentorch } = lib.index;
  const tree = lib.trees.trentorch;
  if (!trentorch || !tree) return t.skip("TrenTorch is not on this machine");
  const faults: string[] = [];
  for (const n of names) {
    const p = trentorch.problems[`trentorch/${n}`];
    if (!p) {
      faults.push(`${n}: TrenTorch has no problem of this name`);
      continue;
    }
    const doc = await problemDoc(trentorch, p, tree, own, []);
    const why = await solutionOf(trentorch, p, tree, own);
    const wrong = (yes: boolean, what: string) => yes && faults.push(`${n}: ${what}`);
    for (const { faults: f } of [doc, why] as any[]) {
      for (const x of f.dead) faults.push(`${n}: a link to nowhere, ${x}`);
      for (const x of f.broken) faults.push(`${n}: a formula that cannot be set, ${x}`);
    }
    wrong(!doc.by?.includes("reworked"), "the page is still TrenTorch's");
    for (const id of ["task", "hints", "check"])
      wrong(!doc.toc.some((x) => x.id === id), `nothing stands under "${id}"`);
    for (const h of ["Example", "Rules"]) wrong(!new RegExp(`<h3[^>]*>${h}s?<`).test(doc.html), `no ${h}`);
    const hints = [...doc.html.matchAll(/<details class="hint"><summary>(.*?)<\/summary>/g)].map((m) => m[1]);
    wrong(!hints.length || hints.some((h, i) => !h.startsWith(`Hint ${i + 1}: `)), `hints: ${hints.join(", ")}`);
    wrong(doc.questions.length < 2, "fewer than two questions for later");
    wrong(!why.html, "no explanation");
  }
  none(faults);
});
