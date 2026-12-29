// Find the mistake: which programs are offered and what is said about them, and one of them from the front page to its end.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { after, before, test } from "node:test";
import { parse as yaml } from "yaml";
import { clueOf } from "../client/src/features/hunt/clue.ts";
import { around, bare, briefly, differing, follow, type Hunt, type HuntHelp, type HuntPage } from "../shared/hunts.ts";
import type { Checked } from "../shared/practice.ts";
import { exercises, openApp, patience, root, startDesk, type Desk } from "./lib/desk.ts";

const lines = (s: string) => s.split("\n");
const read = (f: string) => readFileSync(join(root, f), "utf8");
const typical: Record<string, Record<string, string>> = yaml(read("content/hunts/typical.yaml"));
const made = lines(read("content/hunts/made.jsonl"))
  .filter(Boolean)
  .map((l) => JSON.parse(l) as { ref: string; of: string; at: number; old: string; new: string; level: number; says: string }); // prettier-ignore

/* ── What is written down ──────────────────────────────────────────────── */
test("every typical mistake is a small one that is there, and is explained in one sentence", () => {
  for (const [ref, all] of Object.entries(typical)) {
    const dir = `content/tests/${ref}/reference`;
    const files = readdirSync(join(root, dir));
    for (const name of Object.keys(all)) {
      const wrong = files.find((f) => f.replace(/\.\w+$/, "") === `wrong-${name}`);
      assert.ok(wrong, `${ref} has no ${name}`);
      const right = `solution.${wrong.split(".").pop()}`;
      const p = differing(lines(read(`${dir}/${right}`)), lines(read(`${dir}/${wrong}`)));
      assert.ok(p.length >= 1 && p.length <= 2, `${ref} ${name} differs in ${p.length} places`);
      for (const side of ["was", "now"] as const) assert.ok(p.every((x) => x[side].length <= 8), `${ref} ${name} is not small`); // prettier-ignore
    }
  }
});
test("the sentences say what was wrong, to one grown-up person", () => {
  const all = [
    ...Object.entries(typical).flatMap(([ref, x]) => Object.entries(x).map(([k, says]) => [`${ref} ${k}`, says])),
    ...made.map((m) => [m.ref, m.says]),
  ];
  assert.ok(all.length > 900);
  for (const [of, says] of all) {
    assert.match(says, /^[A-Z`"].*[.]$/, of);
    assert.ok(says.length <= 240, `${of}: ${says.length} letters`);
    const words = says.replace(/`[^`]*`/g, "");
    assert.doesNotMatch(words, /[!—–;]|\b(simply|obviously|minutes|seconds|well done|oops)\b/i, `${of}: ${says}`);
    assert.equal((says.match(/`/g) ?? []).length % 2, 0, `${of}: ${says}`);
    const short = briefly(says);
    assert.ok(short.length >= 12 && short.length <= 130, `${of}: ${short}`);
  }
  assert.equal(new Set(made.map((m) => `${m.ref} ${m.at} ${m.old}\0${m.new}`)).size, made.length);
});
test("mistakes are made where people make them, and never one that is seen at once", () => {
  const text = `import numpy as np


def spread(x, lo, hi):
    total = 0
    for i in range(lo, hi + 1):
        total += (x[i] - lo) ** 2
    return np.sqrt(total / (hi - lo + 1))


def product(a, b):
    return a * b


def before(t, n, a):
    t = t + 1
    return (t - 1) % n + a * t / n
`;
  const out = execFileSync("python3", [join(root, "content/hunts/mutate.py")], {
    input: JSON.stringify({ ref: "x", text }) + "\n",
    encoding: "utf8",
  });
  const all = JSON.parse(out).made as { kind: string; at: number; old: string; new: string; says: string }[];
  const of = (kind: string) => all.filter((m) => m.kind === kind);
  for (const m of all) assert.equal(text.slice(m.at, m.at + m.old.length), m.old);
  assert.equal(of("stops-early")[0].says, "The loop ends one too early: `range(lo, hi)` never comes to `hi`.");
  assert.ok(of("overwrites").length && of("doubles").length && of("brackets").length && of("return-inside").length);
  assert.ok(of("wrong-name").length, "lo for hi");
  const after = all.map((m) => text.slice(0, m.at) + m.new + text.slice(m.at + m.old.length));
  assert.ok(
    after.some((x) => /return t % n \+ a \* t \/ n/.test(x)),
    "the brackets go with the 1",
  );
  for (const x of after) assert.doesNotMatch(x, /\ba \* a\b|\bb \* b\b|\(t\)|t = t$|n \/ a \* t/m);
});

/* ── Places ────────────────────────────────────────────────────────────── */
test("lines are followed through a change, and functions are found", () => {
  const was = lines("a\nb\nc\nd\ne");
  const now = lines("a\nx\ny\nc\ne");
  const p = differing(was, now);
  assert.deepEqual(p, [
    { at: 2, was: ["b"], now: ["x", "y"] },
    { at: 4, was: ["d"], now: [] },
  ]);
  assert.deepEqual(follow(p, 1), { line: 1, changed: false });
  assert.deepEqual(follow(p, 3), { line: 4, changed: false });
  assert.deepEqual(follow(p, 5), { line: 5, changed: false });
  assert.equal(follow(p, 2).changed, true);
  assert.deepEqual(differing(was, was), []);

  const py = lines("class Queue:\n    def push(self, x):\n        self.all.append(x)\n\n    def pop(self):\n        return 1\n\nq = Queue()"); // prettier-ignore
  assert.deepEqual(around(py, 3, "python"), { name: "Queue.push", functions: 2 });
  assert.deepEqual(around(py, 8, "python"), { functions: 2 });
  const c = lines("#define N 4\nstatic int sum(const int *a)\n{\n    for (int i = 0; i < N; i++)\n        s += a[i];\n    return s;\n}\nint main(void)\n{\n    return 0;\n}"); // prettier-ignore
  assert.deepEqual(around(c, 5, "c"), { name: "sum", functions: 2 });
  assert.equal(around(c, 1, "c").name, undefined);
  assert.equal(around(c, 10, "c").name, "main");
});
test("comments are no part of a program, and strings are", () => {
  assert.equal(bare('int a; // one\n/* two\n lines */ char *s = "// no";', "c"), 'int a; \n\n char *s = "// no";');
  assert.equal(bare('a = "#1"  # one\n"""# two"""\n', "python"), 'a = "#1"  \n"""# two"""\n');
  assert.equal(bare("echo ${#a} # one\n# two\n", "bash"), "echo ${#a} \n\n");
});
test("the first failing test is told in a sentence", () => {
  const told = (t: object) => clueOf({ results: [{ name: "A", id: "a", ok: true }, { name: "B", id: "b", ok: false, ...t }] } as any as Checked); // prettier-ignore
  const says = (t: object) => told(t)?.says;
  assert.equal(says({ call: "f(1)", got: "2", want: "3" }), "`f(1)` gives `2` and not `3`.");
  assert.equal(says({ call: "f(1)", got: "NULL", want: "0x5980d96ee5d0" }), "`f(1)` gives `NULL` and not an address.");
  assert.equal(says({ op: "<", got: "9", want: "4" }), "It gives `9`, and that has to be less than `4`.");
  assert.equal(says({ op: "!=", got: "9", want: "9" }), "It gives `9`, and that is what it must not give.");
  assert.equal(says({ op: "ends with status", got: "1", want: "0" }), "It ends with status `1` and not `0`.");
  assert.equal(says({ got: "0x5980d96ee5d0", want: "0x5980d96ee5f0" }), undefined, "they look alike");
  assert.equal(says({ call: "f([])", error: "IndexError" }), "`f([])` stops with `IndexError`.");
  assert.equal(says({ call: "f(2)", returned: "False" }), "`f(2)` gives `False`.");
  assert.equal(says({ got: "a\nb".repeat(90), want: "c" }), undefined, "too long for a sentence");
  assert.equal(clueOf({ results: [{ name: "A", id: "a", ok: true }] } as any as Checked), undefined);
});

/* ── In a desk ─────────────────────────────────────────────────────────── */
const ref = "oser/lru-cache/linked-list";
const own = `content/tests/${ref}/reference`;
const DAY = 86_400_000;
let d: Desk;
let here = false;
let torch = false;
before(async () => {
  d = await startDesk();
  here = await exercises(d);
  torch = (await d.api("GET", "/content")).data.sources.find((s: any) => s.id === "trentorch").here;
});
after(() => d.stop());
const get = async <T = any>(path: string) => (await d.api("GET", path)).data as T;
const marks = async () => (await get("/progress")).marks;
const post = async <T = any>(path: string, body: unknown) => (await d.api("POST", path, body)).data as T;
const space = async (name: string) => (await post("/workspaces", { name })).id as string;
const mark = async (id: string) => (await marks())["hunt/" + id];
/** The hunt of our exercise that was made with this mistake, whatever number it has. */
const idOf = (name: string) => `${ref}/${createHash("sha256").update(name).digest("hex").slice(0, 4)}`;
const id = idOf("compares-the-addresses-of-titles");

test("one from its page to its end: the help follows the reader's text, and the exercise stays unsolved", async (t) => {
  if (!here) return t.skip("the exercises are not on this machine");
  const name = Object.keys(typical[ref]).find((n) => read(`${own}/wrong-${n}.c`).includes("t->title == title"))!;
  const id = idOf(name);
  const w = await space("Hunting");
  const page = await get<HuntPage>(`/hunt/${id}?in=${w}`);
  assert.deepEqual([page.state, page.spoils, page.lang, page.path, page.end], ["new", true, "c", undefined, undefined]);
  assert.match(page.text, /Give each track a title/);
  assert.ok(!JSON.stringify(page).includes(name), "its address does not tell");

  const { path } = await post(`/hunt/begin/${id}`, { workspace: w });
  assert.match(path, /^hunts\/linked-list-\w{4}\/linked-list\.c$/);
  const file = join(d.home, "workspaces", w, path);
  const wrong = readFileSync(file, "utf8");
  assert.equal(wrong, read(`${own}/wrong-${name}.c`));
  const r = await post<Checked>(`/check/${w}`, { path });
  assert.deepEqual([r.hunt, r.ref, r.passed < r.total && r.passed > 0], [id, undefined, true]);
  assert.match(clueOf(r)!.says!, /^`playlist_take\(p, "B"\)` gives `NULL` and not `b`\.$/);
  assert.equal((await mark(id)).passed, undefined);

  const at = lines(wrong).findIndex((l) => l.includes("t->title == title")) + 1;
  const help = () => post<HuntHelp>(`/hunt/help/${id}`, { workspace: w });
  assert.deepEqual(await help(), { inside: "playlist_take", lines: [{ from: at - 1, to: at + 1 }] });
  writeFileSync(file, "/* I was here */\n\n" + wrong);
  assert.deepEqual((await help()).lines, [{ from: at + 1, to: at + 3 }]);
  await post(`/hunt/begin/${id}`, { workspace: w });
  assert.ok(readFileSync(file, "utf8").startsWith("/* I was here */"), "opening it again takes nothing away");
  const elsewhere = await get<HuntPage>(`/hunt/${id}?in=${await space("Another")}`);
  assert.deepEqual([elsewhere.state, elsewhere.path, elsewhere.other?.workspace], ["begun", undefined, w]);

  const mended = wrong.replace("t->title == title", "!strcmp(t->title, title)");
  writeFileSync(file, "/* I was here */\n\n" + mended);
  const good = await post<Checked>(`/check/${w}`, { path });
  assert.deepEqual([good.passed, good.hunt], [good.total, id]);
  const end = await get<HuntPage>(`/hunt/${id}?in=${w}`);
  assert.equal(end.state, "found");
  assert.equal(end.end!.says, typical[ref][name]);
  assert.deepEqual(end.end!.yours!.map((p) => p.at), [at], "a comment is no change"); // prettier-ignore
  assert.equal(end.end!.large, undefined);
  assert.ok(end.next && end.next.ref !== ref, "another program, and not the same with another mistake");
  assert.ok((await mark(id)).passed);
  assert.equal((await marks())[ref]?.passed, undefined, "the exercise itself is still to be solved");
  const [day] = (await get("/days")).days;
  assert.deepEqual(day.did.map((x: any) => [x.what, x.ref]), [["found", id]]); // prettier-ignore
  assert.ok(!day.wrote.length || day.wrote.every((x: any) => x.files.length));

  // Breaking it again afterwards does not take back that it was found.
  writeFileSync(file, wrong);
  await post(`/check/${w}`, { path });
  assert.ok((await mark(id)).passed);
});

test("mended the way it was meant, or with a great deal around it", async (t) => {
  if (!here) return t.skip();
  const w = await space("Mending");
  const names = Object.keys(typical[ref]).filter((n) => !read(`${own}/wrong-${n}.c`).includes("t->title == title"));
  const solution = read(`${own}/solution.c`);
  const mend = async (name: string, text: string) => {
    const { path } = await post(`/hunt/begin/${idOf(name)}`, { workspace: w });
    writeFileSync(join(d.home, "workspaces", w, path), text);
    const r = await post<Checked>(`/check/${w}`, { path });
    assert.equal(r.passed, r.total);
    return (await get<HuntPage>(`/hunt/${idOf(name)}?in=${w}`)).end!;
  };
  assert.equal((await mend(names[0], "// mine\n" + solution)).yours, undefined);
  const more = Array.from({ length: 40 }, (_, i) => `static int more${i}(void) { return ${i}; }`);
  const end = await mend(names[1], solution + more.join("\n") + "\nint most(void) { return more0(); }\n");
  assert.equal(end.large, true);
  assert.ok(end.yours!.reduce((n, p) => n + p.now.length, 0) <= 24 && end.more! > 10);
});

test("one that was shown is not found, and comes back some weeks later as it was", async (t) => {
  if (!here) return t.skip();
  const { id } = await get<Hunt>("/hunts/of/oser/cpp-practice/fields");
  const w = await space("Giving up");
  const { path } = await post(`/hunt/begin/${id}`, { workspace: w });
  const file = join(d.home, "workspaces", w, path);
  const wrong = readFileSync(file, "utf8");
  const shown = await post<HuntPage>(`/hunt/show/${id}`, { workspace: w });
  assert.equal(shown.state, "shown");
  assert.ok(shown.end!.says && shown.end!.due! > Date.now() + 14 * DAY);
  // Whoever mends it now has been shown where.
  writeFileSync(file, read("content/tests/oser/cpp-practice/fields/reference/solution.cpp"));
  const r = await post<Checked>(`/check/${w}`, { path });
  assert.equal(r.passed, r.total);
  assert.equal((await get<HuntPage>(`/hunt/${id}`)).state, "shown");
  assert.notEqual((await get<Hunt | null>("/hunts/of/oser/cpp-practice/fields"))?.id, id);

  const db = new DatabaseSync(join(d.home, "desk.db"));
  db.prepare("update progress set due=? where ref=?").run(Date.now() - 1000, "hunt/" + id);
  db.close();
  assert.equal((await get<HuntPage>(`/hunt/${id}?in=${w}`)).state, "new");
  await post(`/hunt/begin/${id}`, { workspace: w });
  assert.equal(readFileSync(file, "utf8"), wrong);
  assert.equal((await get<HuntPage>(`/hunt/${id}?in=${w}`)).state, "begun");
});

test("on the first day the one of today follows the first language that somebody writes", async (t) => {
  if (!here) return t.skip();
  const e = await startDesk();
  try {
    const today = async () => (await e.api("GET", "/hunts/today")).data.hunt as Hunt;
    assert.equal((await today()).lang, "python", "nobody has written a line");
    const w = (await e.api("POST", "/workspaces", { name: "Pointers" })).data.id;
    // A file counts as written once it has changed: what was unpacked and never touched does not.
    const write = async (file: string, ...texts: string[]) => {
      for (const text of texts) await e.api("PUT", `/workspaces/${w}/file/${file}`, { text });
    };
    await write("main.c", "int main(void)\n{\n}\n", "int main(void)\n{\n    return 0;\n}\n");
    const second = await today();
    assert.equal(second.lang, "c");
    await write("main.py", "print(1)\n", "print(2)\n");
    assert.equal((await today()).id, second.id, "and it stays for the day");
  } finally {
    await e.stop();
  }
});
test("the one of today is the same all day, and what one is about to solve is not given away", async (t) => {
  if (!here) return t.skip();
  const today = () => get<{ hunt: Hunt; says?: string }>("/hunts/today");
  const first = await today();
  // Whoever has written nothing yet but C a moment ago gets one that suits it, or gentle Python.
  assert.ok(first.hunt.level <= 2, JSON.stringify(first));
  await d.api("PATCH", "/progress", { [first.hunt.ref]: { opened: true }, "c-programming": { done: true } });
  assert.equal((await today()).hunt.id, first.hunt.id);
  await post(`/hunt/show/${first.hunt.id}`, { workspace: await space("Today") });
  const done = await today();
  assert.deepEqual([done.hunt.id, done.hunt.state, !!done.says], [first.hunt.id, "shown", true]);

  const topic = await get("/hunts/topic/c-programming");
  assert.ok(topic.all > 5 && topic.next);
  const said = (q: string) => get<Hunt[]>("/hunts/find?q=" + encodeURIComponent(q));
  assert.ok((await said("playlist")).some((h) => h.ref === ref));
  assert.deepEqual([await said(""), await said("no such program")], [[], []]);
  assert.equal(await get("/hunts/of/oser/no/such"), null);
});

test("what is not there is said, and nothing is written outside of a workspace", async (t) => {
  if (!here) return t.skip();
  const w = await space("Odd");
  const status = async (m: string, p: string, b?: unknown) => (await d.api(m, p, b)).status;
  assert.equal(await status("GET", `/hunt/${ref}/0000`), 404);
  assert.equal(await status("GET", "/hunt/..%2f..%2fetc%2fpasswd"), 404);
  const other = idOf(Object.keys(typical[ref]).at(-1)!);
  assert.equal(await status("POST", `/hunt/begin/${other}`, {}), 400);
  assert.ok([400, 404].includes(await status("POST", `/hunt/begin/${other}`, { workspace: "../.." })));
  assert.equal(await status("POST", `/hunt/begin/${other}`, { workspace: "nowhere" }), 404);
  // Its folder can go, and be something else.
  const { path } = await post(`/hunt/begin/${other}`, { workspace: w });
  const file = join(d.home, "workspaces", w, path);
  rmSync(join(file, ".."), { recursive: true });
  assert.equal((await get<HuntPage>(`/hunt/${other}?in=${w}`)).path, undefined);
  assert.equal(await status("POST", `/hunt/help/${other}`, { workspace: w }), 200);
  await post(`/hunt/begin/${other}`, { workspace: w });
  writeFileSync(file, "\0".repeat(3 << 20));
  assert.equal(await status("POST", `/hunt/help/${other}`, { workspace: w }), 200);
  rmSync(file);
  execFileSync("mkfifo", [file]);
  assert.equal(await status("GET", `/hunt/${other}?in=${w}`), 200);
  assert.equal(await status("POST", `/hunt/help/${other}`, { workspace: w }), 200);
});

test("a change to a solution of TrenTorch still belongs to it, and its tests notice", async (t) => {
  if (!torch) return t.skip("TrenTorch is not on this machine");
  const known = made.filter((_, i) => i % 97 === 5).slice(0, 6);
  const w = await space("Small programs");
  let good = 0;
  for (const m of known) {
    const id = `${m.ref}/${createHash("sha256").update(`${m.at} ${m.old}\0${m.new}`).digest("hex").slice(0, 4)}`;
    if ((await d.api("GET", `/hunt/${id}`)).status !== 200) continue; // the solution has been changed since
    const { path } = await post(`/hunt/begin/${id}`, { workspace: w });
    const r = await post<Checked>(`/check/${w}`, { path });
    assert.ok(!r.broken && r.passed < r.total, `${id}: ${r.broken ?? r.passed}`);
    good++;
  }
  assert.ok(good >= known.length / 2, `${good} of ${known.length}`);
});

/* ── In the window ─────────────────────────────────────────────────────── */
test("in the window: from the front page through the help to the next", { timeout: 60_000 * patience }, async (t) => {
  if (!here || !existsSync(join(root, "client/dist/index.html"))) return t.skip();

  const id = `oser/cpp-practice/fields/${createHash("sha256").update("skips-empty-fields").digest("hex").slice(0, 4)}`;
  const db = new DatabaseSync(join(d.home, "desk.db"));
  db.prepare("delete from progress").run();
  db.prepare("update docs set value=json_set(value, '$.id', ?) where kind='hunts' and id='today'").run(id);
  db.close();
  for (const s of await get("/workspaces")) await d.api("DELETE", "/workspaces/" + s.id);
  const a = await openApp(d, { theme: "dark" });
  const { page } = a;
  page.setDefaultTimeout(10_000 * patience);
  const button = (name: string | RegExp) => page.getByRole("button", { name, exact: typeof name === "string" });
  try {
    await page
      .getByRole("button", { name: /Find the mistake.*Split a record/ })
      .first()
      .click();
    await page.getByText("It is a solution of an exercise that you have not solved yet").waitFor();
    // Three clicks are one.
    await button("Start").click({ clickCount: 3 });
    await button("Open the program").waitFor();
    await page.locator(".view-lines", { hasText: "string_view" }).waitFor();
    await button(/^What goes wrong/).click();
    await page.getByText(/gives .* and not/).waitFor();
    await button("See the test").click();
    await page.locator(".test.bad").first().waitFor();
    assert.equal(await button(/^Stay beside me/).count(), 0, "it would name the line");
    await button(/^Which function/).click();
    await page.getByText("It is in split.").waitFor();
    await button(/^Which lines/).click();
    await button(/^lines \d+ to \d+/).click();
    await button(/^Show me the mistake/).waitFor();

    const path = (await get<HuntPage>(`/hunt/${id}?in=${(await get("/workspaces"))[0].id}`)).path!;
    const file = join(d.home, "workspaces", (await get("/workspaces"))[0].id, path);
    writeFileSync(file, read("content/tests/oser/cpp-practice/fields/reference/solution.cpp"));
    await page.locator(".do").getByRole("button", { name: "Check" }).click();
    await page.getByText("You mended it the way it was meant.").waitFor();
    await page.locator(".says").waitFor();
    await button(/^Next: /).click();
    await button("Start").waitFor();

    await a.go("#/");
    await page.locator(".entry small", { hasText: "Found" }).waitFor();
    await page.keyboard.press("Control+k");
    await page.keyboard.type("mistake playlist");
    await page.getByRole("option", { name: /Reorder a playlist/ }).first().waitFor(); // prettier-ignore
    assert.deepEqual(a.errors, []);
  } finally {
    await a.browser.close();
  }
});
