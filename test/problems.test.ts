// The problems that were worked over for this desk (content/problems): each stands in the place of one of TrenTorch's, or beside
// one, its page is made without faults, and nothing is missing on it. Whether their programs are right is what content/problems/check.py tries.
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { parse as yaml } from "yaml";
import { Library } from "../server/modules/content/library.ts";
import { brought, problemDoc, solutionOf } from "../server/modules/content/problem.ts";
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
  // A page may have pictures, and shows all that it has.
  const shown = (n: string) =>
    (mended.includes(n) ? [] : [...read(n, "README.md").matchAll(/!\[[^\]]+\]\(([\w-]+\.svg)\)/g)]).map((m) => m[1]);
  none(
    all.flatMap((n) =>
      readdirSync(join(dir, n))
        .filter((f) => ![...known(n), ...shown(n)].includes(f))
        .map((f) => `${n}/${f}`),
    ),
  );
  none(
    all.flatMap((n) =>
      shown(n)
        .filter((f) => !existsSync(join(dir, n, f)))
        .map((f) => `${n}/${f} is not there`),
    ),
  );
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

// Every test below is left out where TrenTorch is not there. If it is there and cannot be read, a file of ours is to blame.
test("what is said of TrenTorch's problems can be read", () => {
  if (lib.trees.trentorch) assert.ok(lib.index.trentorch, "one of the files in content/problems cannot be read");
});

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
    wrong(!/reworked|written/.test(doc.by ?? ""), "the page is still TrenTorch's");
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

test("a problem that only this desk has stands behind the one that its page names", (t) => {
  const { trentorch } = lib.index;
  if (!trentorch) return t.skip("TrenTorch is not on this machine");
  const beside = names.flatMap((n) => {
    const m = /^beside: ([\w-]+)$/m.exec(read(n, "README.md"));
    return m ? [[n, m[1]]] : [];
  });
  assert.ok(beside.length);
  for (const [n, other] of beside) {
    const p = trentorch.problems[`trentorch/${n}`];
    assert.ok(p?.ours, `${n}: TrenTorch has one of this name, or none that is called ${other}`);
    const s = Object.values(trentorch.sections).find((s) => s.problems.includes(p.ref))!;
    assert.equal(s.problems[s.problems.indexOf(p.ref) - 1], `trentorch/${other}`);
    none(
      FILES.slice(0, 4).flatMap((f) =>
        read(n, f) ? [] : [`${n} has no ${f}, and there is nobody it could be taken from`],
      ),
    );
  }
});

test("each set of our own has its problems, and each of them has all four files", (t) => {
  const { trentorch, atlas } = lib.index;
  if (!trentorch) return t.skip("TrenTorch is not on this machine");
  const sets = (yaml(readFileSync(join(dir, "sets.yaml"), "utf8")) ?? {}) as Record<
    string,
    { title: string; problems: string[] }
  >;
  for (const [id, s] of Object.entries(sets)) {
    assert.deepEqual(
      trentorch.sections[`desk/${id}`]?.problems,
      s.problems.map((n) => "trentorch/" + n),
      id,
    );
    none(s.problems.flatMap((n) => FILES.slice(0, 4).flatMap((f) => (read(n, f) ? [] : [`${n} has no ${f}`]))));
    if (Object.keys(atlas.topics).length)
      assert.ok(
        atlas.topics[id]?.practice.some((x) => x.ref === `trentorch/desk/${id}`),
        `no station has ${id}`,
      );
  }
});

test("of several that ask for the same, one is offered, and the others lead to it", async (t) => {
  const { trentorch } = lib.index;
  const tree = lib.trees.trentorch;
  if (!trentorch || !tree) return t.skip("TrenTorch is not on this machine");
  const map = yaml(readFileSync(join(dir, "doubles.yaml"), "utf8")) as Record<string, string[]>;
  const doubles = Object.values(map).flat();
  const is = new Set(doubles);
  none(doubles.filter((x, i) => doubles.indexOf(x) !== i).map((x) => `${x} stands there twice`));
  none([...Object.keys(map), ...doubles].filter((x) => !trentorch.problems["trentorch/" + x]));
  none(Object.keys(map).flatMap((x) => (is.has(x) ? [`${x} stands for others, and is hidden itself`] : [])));
  none(doubles.flatMap((x) => (names.includes(x) ? [`${x} was written anew, and nobody would see it`] : [])));
  const listed = new Set(Object.values(trentorch.sections).flatMap((s) => s.problems));
  none(doubles.filter((x) => listed.has("trentorch/" + x)));
  // The routes name what they lead to, and a lesson what can be practiced after it.
  const routes = readdirSync(join(root, "content/routes")).map((f) =>
    readFileSync(join(root, "content/routes", f), "utf8"),
  );
  const lessons = Object.values(
    yaml(readFileSync(join(root, "content/practice.yaml"), "utf8")) as Record<string, object>,
  );
  const named = new Set([
    ...routes.flatMap((r) => [...r.matchAll(/trentorch\/([\w-]+)/g)].map((m) => m[1])),
    ...lessons.flatMap((c) => Object.values(c).flat()),
  ]);
  none(doubles.filter((x) => named.has(x)).map((x) => `${x} is offered by a route or after a lesson`));
  const [by, [first]] = Object.entries(map)[0];
  const doc = await problemDoc(trentorch, trentorch.problems["trentorch/" + first], tree, own, []);
  assert.match(doc.html, /There is a better one for this/);
  assert.ok(doc.html.includes(by));
  assert.deepEqual([doc.no, doc.prev, doc.next?.ref], [undefined, undefined, "trentorch/" + by]);
});

test("a starter fits into the editor beside its page, on a laptop too", async (t) => {
  const { trentorch } = lib.index;
  if (!trentorch) return t.skip("TrenTorch is not on this machine");
  const shown = new Set(Object.values(trentorch.sections).flatMap((s) => s.problems));
  const faults: string[] = [];
  for (const ref of shown) {
    const starter = (await lib.doc(ref)).files?.find((f) => f.role === "starter")?.text ?? "";
    for (const l of starter.split("\n")) if (l.length > 88) faults.push(`${ref}: ${l.trim().slice(0, 80)}`);
  }
  assert.ok(shown.size > 1000);
  none(faults);
});

test("what a starter takes from other problems is on its page: how each is called, and what it gives", async (t) => {
  const { trentorch } = lib.index;
  const tree = lib.trees.trentorch;
  if (!trentorch || !tree) return t.skip("TrenTorch is not on this machine");
  const faults: string[] = [];
  for (const n of names) {
    const starter = read(n, "starter.py");
    const taken = [...starter.matchAll(/^(\w+) = load_solution\(\s*["'][\w-]+["']\s*\)(\.\w+)?/gm)];
    const p = trentorch.problems[`trentorch/${n}`];
    if (!taken.length || !p) continue;
    const there = brought(trentorch, p, tree, own);
    // A module that is loaded whole gives several, and the line below it says which.
    const wanted = taken.flatMap(([, as, one]) =>
      one ? [one.slice(1)] : [...starter.matchAll(new RegExp(`\\b${as}\\.(\\w+)`, "g"))].map((m) => m[1]),
    );
    for (const f of wanted) if (!new RegExp(`^(?:def|class) ${f}\\b`, "m").test(there)) faults.push(`${n}: ${f}`);
    if (/^\s*(?:\.\.\.|pass|return\b.*)$/m.test(there)) faults.push(`${n}: more than how it is called`);
    for (const l of there.split("\n")) if (l.length > 84) faults.push(`${n}: this line is cut off on the page: ${l}`);
    const doc = await problemDoc(trentorch, p, tree, own, []);
    if (!doc.toc.some((x) => x.title === "What the starter brings along")) faults.push(`${n}: it stands nowhere`);
  }
  none(faults);
});
