// Being shown around in a program: what is read of it, that only places are shown which are there, and the way from stop to stop in
// the window. The one who writes the walk is played by a script.
import assert from "node:assert/strict";
import { chmodSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { delimiter, dirname, join } from "node:path";
import { after, before, test } from "node:test";
import { titleOf, whereIs, whereNow, type Walk, type WalkLine } from "../shared/walk.ts";
import { gather, listed, outline, outlines, wordsOf } from "../server/modules/walks/gather.ts";
import { chosen, heard } from "../server/modules/walks/index.ts";
import { type Desk, openApp, patience, startDesk } from "./lib/desk.ts";
import { forge } from "./lib/forge.ts";
import { line } from "./lib/line.ts";
import { scratch } from "./lib/scratch.ts";

const model = `import torch

class Block:
    def __init__(self, n):
        self.n = n

    def forward(self, x):
        y = x * self.n
        return y

    def spare(self):
        return 0


def total(xs):
    s = 0
    for x in xs:
        s += x
    return s
`;
const train = `from model import Block, total

block = Block(3)
for step in range(4):
    out = block.forward(step)
    print(step, out)
print(total([1, 2]))
`;
const files: Record<string, string> = {
  "README.md": "# Small\nRun `train.py`.\n",
  "model.py": model,
  "train.py": train,
  "tests/test_model.py": "from model import Block\n\ndef test_block():\n    assert Block(2).forward(2) == 4\n",
  ".env": "TOKEN=secret\n",
  "data/rows.json": "[1, 2, 3]\n",
  "vendor/other.py": "x = 1\n",
};
const put = (dir: string, all = files) => {
  for (const [name, text] of Object.entries(all)) {
    mkdirSync(dirname(join(dir, name)), { recursive: true });
    writeFileSync(join(dir, name), text);
  }
};

test("a place is found again after lines have moved, by how its first line reads", () => {
  const lines = ["a", "b", "def f():", "    return 1", "", "def f():", "    return 2"];
  assert.deepEqual(whereIs(lines, { from: 3, to: 4, see: "def f():" }), { from: 3, to: 4 });
  assert.deepEqual(whereIs(lines, { from: 7, to: 8, see: "def f():" }), { from: 6, to: 7 }, "the nearest");
  assert.deepEqual(whereIs(["new", ...lines], { from: 3, to: 4, see: "def f():" }), { from: 4, to: 5 });
  assert.equal(whereIs(lines, { from: 3, to: 4, see: "def g():" }), null);
  assert.equal(whereIs(lines, { from: 5, to: 5, see: " " }), null, "an empty line is no place");
  assert.equal(titleOf({ root: "a/nano", wish: "" }, "W"), "Around nano");
  assert.equal(titleOf({ root: "", wish: "" }, "W"), "Around W");
  assert.equal(titleOf({ root: "a", wish: "How it learns" }, "W"), "How it learns");
});

test("a first line that somebody has changed is still the same line, and another function is not", () => {
  const was = [
    "class V:",
    "    def add(self, other):",
    "        return 1",
    "",
    "    def mul(self, other):",
    "        return 2",
  ];
  const add = { from: 2, to: 3, see: "def add(self, other):" };
  const now = (line: string, s = add) => whereNow(["import x", ...was.with(1, line)], s);
  assert.deepEqual(now(was[1]), { from: 3, to: 4 });
  assert.deepEqual(now("    def add(self, other, scale=1):"), { from: 3, to: 4 }, "one more");
  assert.deepEqual(now("    def add(self):"), { from: 3, to: 4 }, "one less");
  assert.equal(now(""), null, "it is gone, and the next one is not it");
  assert.equal(now("    def sub(self, other):"), null);
  const x = { from: 2, to: 2, see: "x = Value(-4.0)" };
  assert.deepEqual(now("x = Value(3.0)", x), { from: 3, to: 3 });
  assert.equal(now("x = other(3.0)", x), null);
  assert.equal(whereNow([...Array(200).fill(""), "x = Value(3.0)"], x), null, "not so far away");
});

test("a stop is taken when its place is in the code, and not otherwise", () => {
  const all = new Map([["model.py", model.split("\n")]]);
  const stop = {
    file: "./model.py",
    from: 7,
    to: 10,
    see: "def forward(self, x):",
    title: "It goes through",
    text: "So.",
  };
  assert.deepEqual(heard(JSON.stringify(stop) + ",", all).stop, {
    title: "It goes through",
    path: "model.py",
    from: 7,
    to: 9, // the empty line at the end does not belong to it
    see: "def forward(self, x):",
    text: "So.",
  });
  assert.equal(heard(JSON.stringify({ ...stop, from: 9 }), all).stop?.from, 7, "a number that is a little off");
  assert.equal(heard(JSON.stringify({ ...stop, see: "def backward(self):" }), all).stop, undefined);
  assert.equal(heard(JSON.stringify({ ...stop, file: "other.py" }), all).stop, undefined);
  assert.equal(heard(JSON.stringify({ ...stop, text: "" }), all).stop, undefined);
  assert.equal(heard(JSON.stringify({ ...stop, ask: "Why?" }), all).stop?.ask, undefined, "a question needs an answer");
  assert.equal(heard(JSON.stringify({ ...stop, ask: "Why?", answer: "So." }), all).stop?.answer, "So.");
  assert.deepEqual(heard('{"what":"A thing."}', all), { what: "A thing." });
  assert.deepEqual(heard('{"next":"How does it learn?"}', all), { next: ["How does it learn"] });
  // A title and a question stand in lists, where a backtick would be seen as one.
  assert.equal(
    heard(JSON.stringify({ ...stop, title: "Calling `forward` once" }), all).stop?.title,
    "Calling forward once",
  );
  assert.deepEqual(heard('{"next":"What `forward` hands on"}', all), { next: ["What forward hands on"] });
  assert.equal(heard(JSON.stringify({ ...stop, text: "`x` goes in." }), all).stop?.text, "`x` goes in.");
  assert.deepEqual(heard("Here is the walk:", all), {});
  assert.deepEqual(heard("null", all), {});
});

test("of a program its own code is read, and what brings it together comes first", async () => {
  const dir = scratch("ocsr-walk");
  put(dir);
  const m = await gather(dir, "", "");
  assert.deepEqual(
    m.all.toSorted(),
    ["model.py", "tests/test_model.py", "train.py"],
    "no secrets, no data, nobody else's",
  );
  assert.equal(m.texts[0].name, "train.py");
  assert.equal(m.texts.at(-1)!.name, "tests/test_model.py");
  assert.match(m.readme, /Run `train.py`/);
  const about = await gather(dir, "", "what does the block test check");
  assert.ok(about.texts.length === 3);
  const one = await gather(dir, "model.py", "");
  assert.deepEqual([one.all, one.texts.length], [["model.py"], 1]);
  assert.deepEqual(wordsOf("How does the KV cache work, and why?"), ["kv", "cache"]);

  const t = one.texts[0];
  assert.equal(
    outline(t),
    "3\tclass Block:\n4\t    def __init__(self, n):\n7\t    def forward(self, x):\n11\t    def spare(self):\n15\tdef total(xs):",
  );
  assert.equal(
    outline(t, 3),
    "3\tclass Block:\n4\t    def __init__(self, n):\n15\tdef total(xs):",
    "the top level first",
  );
  assert.equal(outlines(m.texts).length, 3);
  const c = {
    name: "a.c",
    score: 0,
    size: 0,
    lines: ["int", "add(int a, int b)", "{", "  if (a) {", "  }", "}", "add(1, 2);"],
  };
  assert.equal(outline(c), "2\tadd(int a, int b)");

  const many = Array.from({ length: 900 }, (_, i) => `pkg/part${i % 7}/f${i}.py`);
  const names = listed(["main.py", ...many]);
  assert.match(names, /main\.py/);
  assert.match(names, /pkg\/part3\/ \(12[89] files\)/);
  assert.match(names, /901 files in all/);
});

test("a file of empty lines holds nobody up", async () => {
  const dir = scratch("ocsr-walk");
  put(dir, { "main.py": `import a${"\n".repeat(150_000)}x = 1\n` });
  const t = performance.now();
  assert.equal((await gather(dir, "", "")).texts.length, 1);
  assert.ok(performance.now() - t < 1000);
});

test("of a large program the pieces are read that were asked for, also of files that nobody had looked at", async () => {
  const t = (name: string, n: number) => ({
    name,
    score: 0,
    size: n * 6,
    lines: Array.from({ length: n }, (_, i) => `x = ${i}`),
  });
  const texts = [t("a.py", 2000), t("b.py", 100)];
  const answer = [
    '{"file":"a.py","from":50,"to":60}',
    "and",
    '{"file":"./b.py"}',
    '{"file":"far.py"}',
    '{"file":"no.py"}',
  ];
  const got = await chosen(answer.join("\n"), texts, async (n) => (n === "far.py" ? t("far.py", 5000) : null));
  assert.deepEqual(
    got.map((x) => [x.t.name, x.from, x.to]),
    [
      ["a.py", 48, 62],
      ["b.py", 1, 100],
      ["far.py", 1, 700],
    ],
  );
  const much = await chosen('{"file":"a.py","from":1,"to":99999}\n'.repeat(30), [t("a.py", 90_000)]);
  const signs = much.reduce((s, x) => s + x.t.lines.slice(x.from - 1, x.to).join("\n").length, 0);
  assert.ok(signs < 160_000, `${signs}`);
});

const bin = scratch("ocsr-walk-bin");
const lines = [
  { what: "It multiplies. `train.py` begins." },
  {
    file: "train.py",
    from: 4,
    to: 6,
    see: "for step in range(4):",
    title: "It counts to four",
    text: "Each `step` goes through `block.forward`.",
  },
  { file: "nowhere.py", from: 1, to: 2, see: "x", title: "Made up", text: "This is not there." },
  {
    file: "model.py",
    from: 7,
    to: 9,
    see: "def forward(self, x):",
    title: "One number comes out",
    text: "`y` is `x` times `self.n`, and `spare` is elsewhere.",
    ask: "What is `y` for 2?",
    answer: "Six.",
  },
  { try: "Make `Block(3)` a `Block(4)`." },
  { next: "How the sum is made?" },
];
const stand = `#!/usr/bin/env node
const fs = require("fs"), said = fs.readFileSync(0, "utf8");
fs.writeFileSync(${JSON.stringify(join(bin, "seen"))}, said);
const put = (o) => process.stdout.write(JSON.stringify(o) + "\\n"), text = (t) => put({ type: "stream_event", event: { delta: { type: "text_delta", text: t } } });
if (/nobody home/.test(said) && !/second$/.test(process.argv[1])) { put({ type: "result", is_error: true, result: "You've hit your 5-hour limit · resets 9am" }); process.exit(1); }
const whole = "Here it is:\\n" + ${JSON.stringify(lines.map((l) => JSON.stringify(l)).join("\n"))};
let at = 0;
const t = setInterval(() => { if (at >= whole.length) { clearInterval(t); return put({ type: "result", subtype: "success", result: "" }); } text(whole.slice(at, at + 90)); at += 90; }, 8);
`;
let d: Desk;
let w = "";
before(async () => {
  // Two accounts of one person. The first has reached its limit whenever somebody asks about "nobody home".
  for (const name of ["claude", "claude-second"]) {
    writeFileSync(join(bin, name), stand);
    chmodSync(join(bin, name), 0o755);
  }
  d = await startDesk({
    env: { PATH: [bin, dirname(process.execPath), "/usr/bin", "/bin"].join(delimiter), OCSR_ALLOW_PRIVATE: "1" },
  });
  w = (await d.api("POST", "/workspaces", { name: "Others" })).data.id;
  put(join(d.home, "workspaces", w, "small"));
});
after(async () => {
  await d.stop();
  rmSync(bin, { recursive: true, force: true });
});
const whole = async (id: string) => {
  for (let i = 0; ; i++) {
    const { data } = await d.api("GET", `/walks/${w}/${id}`);
    if (!data.making) return data as Walk;
    assert.ok(i < 400, "it ends");
    await new Promise((r) => setTimeout(r, 25));
  }
};

test("a walk is written stop by stop, and what is made up is left out", async () => {
  assert.equal((await d.api("POST", "/walks/" + w, { root: "small" })).status, 409, "nobody is chosen yet");
  await d.api("PATCH", "/prefs", { ask: { using: "claude" } });
  assert.equal((await d.api("POST", "/walks/" + w, { root: "../.." })).status, 400);
  assert.equal((await d.api("POST", "/walks/" + w, { root: "gone" })).status, 404);
  const { data } = await d.api("POST", "/walks/" + w, { root: "small", wish: " how it  multiplies " });
  assert.ok(data.making && !data.stops.length, "it answers before the first stop is there");
  const got = await whole(data.id);
  assert.equal(got.what, "It multiplies. `train.py` begins.");
  assert.deepEqual(
    got.stops.map((s) => [s.path, s.from, s.to]),
    [
      ["small/train.py", 4, 6],
      ["small/model.py", 7, 9],
    ],
  );
  assert.deepEqual([got.tries.length, got.next, got.of], [1, ["How the sum is made"], 3]);
  const seen = readFileSync(join(bin, "seen"), "utf8");
  assert.match(seen, /What they want to understand: how it {2}multiplies/);
  assert.match(seen, /<file name="model\.py" lines="20">\n1\timport torch\n/);
  assert.doesNotMatch(seen, /secret/);
  // What can be asked about has the code in it, as it is now.
  const file = join(d.home, "workspaces", w, "small/model.py");
  writeFileSync(file, "# a new line\n" + model);
  const { data: said } = await d.api("GET", `/walks/${w}/${got.id}/text?stop=1`);
  assert.match(
    said.text,
    /^## One number comes out \(small\/model\.py\)[^]*def forward\(self, x\):\n {8}y = x \* self\.n\n {8}return y\n```$/,
  );
  assert.match(
    (await d.api("GET", `/walks/${w}/${got.id}/text`)).data.text,
    /^It multiplies[^]*It counts to four[^]*One number/,
  );
  writeFileSync(file, model);
  await d.api("POST", `/walks/${w}/${got.id}/1`);
  assert.equal((await d.api("POST", `/walks/${w}/${got.id}/7`)).status, 404);
  const [line] = (await d.api("GET", "/walks/" + w)).data as WalkLine[];
  assert.deepEqual([line.total, line.seen, line.wish], [2, 1, "how it  multiplies"]);
  await d.api("DELETE", `/walks/${w}/${got.id}`);
  assert.equal((await d.api("GET", `/walks/${w}/${got.id}`)).status, 404);
});
test("what goes wrong is said, and can be tried again", async () => {
  const { data } = await d.api("POST", "/walks/" + w, { root: "small", wish: "nobody home" });
  assert.match((await whole(data.id)).error!, /5-hour limit/);
  assert.equal((await d.api("POST", `/walks/${w}/${data.id}/again`)).data.making, true);
  await d.api("DELETE", `/walks/${w}/${data.id}`); // while it is written
  mkdirSync(join(d.home, "workspaces", w, "empty"));
  const none = (await d.api("POST", "/walks/" + w, { root: "empty" })).data;
  assert.match((await whole(none.id)).error!, /no code/);
  await d.api("DELETE", `/walks/${w}/${none.id}`);
});

test(
  "in the window: from the empty side through the stops, with their lines marked, and back to them",
  { timeout: 60_000 * patience },
  async () => {
    await d.api("PATCH", "/prefs", { ask: { using: "claude" } });
    const { page: p, ...a } = await openApp(d, { theme: "dark" });
    p.setDefaultTimeout(8000 * patience);
    try {
      await a.go("#/w/" + w);
      await p.getByPlaceholder("Paste a link").waitFor();
      await p.locator(".recent, .ide").first().waitFor();
      await p.keyboard.press("Alt+Shift+G");
      const box = p.getByPlaceholder("What do you want to understand?");
      await box.waitFor();
      await p.getByRole("option", { name: /Around small/ }).waitFor();
      await p.keyboard.type("the sum");
      await p.getByRole("option", { name: "Show me: the sum in small" }).waitFor();
      await p.keyboard.press("Escape");
      await p.keyboard.press("Escape");
      await p.keyboard.press("Alt+Shift+G");
      await p.getByRole("option", { name: /Around small/ }).click();
      const walk = p.getByRole("region", { name: "A walk through the code" });
      await walk.getByRole("heading", { name: "Around small" }).waitFor();
      await walk.getByRole("button", { name: /One number comes out/ }).waitFor();
      await walk.getByRole("button", { name: "Start" }).waitFor();
      // The keys are here already.
      await p.keyboard.press("Enter");
      await walk.getByRole("heading", { name: "It counts to four" }).waitFor();
      const marked = p.locator(".monaco-editor .walk-lines");
      await marked.first().waitFor();
      assert.equal(await p.locator(".monaco-editor .walk-edge").count(), 3);
      await p.getByRole("tab", { name: "train.py", selected: true }).waitFor();
      // What the text names is shown in the code.
      await walk.locator("code.spot", { hasText: "block.forward" }).hover();
      await p.locator(".monaco-editor .walk-word").waitFor();
      await walk.getByRole("heading", { name: "It counts to four" }).hover();
      await p.locator(".monaco-editor .walk-word").waitFor({ state: "detached" });

      await p.keyboard.press("ArrowRight");
      await p.getByRole("tab", { name: "model.py", selected: true }).waitFor();
      await walk.getByRole("heading", { name: "One number comes out" }).waitFor();
      await walk.locator("code.spot", { hasText: /^x$/ }).waitFor();
      assert.equal(await walk.locator("code.spot", { hasText: "spare" }).count(), 0, "that is not in these lines");
      // The answer comes in the place of its button, whole, and the keys go on from there.
      await p.setViewportSize({ width: 1280, height: 420 });
      await walk.getByRole("button", { name: "Show the answer" }).focus();
      await p.keyboard.press("Enter");
      await walk.getByText("Six.").waitFor();
      const whole = () => {
        const [page, answer] = [".walk .page", ".walk .answer"].map((s) => document.querySelector(s)!);
        return answer.getBoundingClientRect().bottom <= page.getBoundingClientRect().bottom;
      };
      await p.waitForFunction(whole);
      await p.keyboard.press("ArrowLeft");
      await walk.getByRole("heading", { name: "It counts to four" }).waitFor();
      await p.keyboard.press("ArrowRight");
      await walk.getByText("Six.").waitFor();
      await p.setViewportSize({ width: 1536, height: 864 });
      // Somebody writes above: the lines are the same ones, further down.
      const file = join(d.home, "workspaces", w, "small/model.py");
      writeFileSync(file, "# more\n".repeat(120) + model + "# less\n".repeat(80));
      await p.locator(".view-line", { hasText: "# more" }).first().waitFor({ state: "attached" });
      const kept = async () => (await d.api("GET", "/workspaces/" + w)).data.sources.some((s: any) => s.at?.stop === 1);
      for (let i = 0; !(await kept()); i++) {
        assert.ok(i < 200, "the desk knows at which stop one is");
        await p.waitForTimeout(25);
      }
      await p.reload();
      await walk.getByRole("heading", { name: "One number comes out" }).waitFor();
      await marked.first().waitFor();
      // Once the editor has come to rest, the first marked line is still the one where it begins, and all of them are in the middle of
      // the view, far down in a text that has only just come.
      const middle = () => {
        const box = (n?: Element) => n?.getBoundingClientRect() ?? new DOMRect();
        const all = (of: string) => [...document.querySelectorAll(".monaco-editor " + of)];
        const def = all(".view-lines .view-line").find((l) => /def\sforward/.test(l.textContent!));
        const [mark] = all(".walk-lines");
        const edges = all(".walk-edge").map(box);
        const frame = box(document.querySelector(".monaco-editor")!);
        return (
          def &&
          mark &&
          Math.abs(box(def).top - box(mark).top) < 2 &&
          edges.length === 3 &&
          edges.every((e) => e.top > frame.top + 40 && e.bottom < frame.bottom - 40)
        );
      };
      await p.waitForFunction(middle);
      // Whoever has closed the code to read gets it again with the place, wherever it stood before.
      await p.locator(".monaco-editor .view-lines").click();
      await p.keyboard.press("Control+Home");
      await marked.first().waitFor({ state: "detached" });
      await p.keyboard.press("Alt+1");
      await p.waitForFunction(
        () =>
          parseFloat(document.querySelector<HTMLElement>(".monaco-editor .overflow-guard")?.style.height || "99") < 50,
      );
      await walk.getByRole("button", { name: /^model\.py/ }).click();
      await p.locator(".monaco-editor").waitFor();
      await p.waitForFunction(middle);
      writeFileSync(file, model);

      await walk.getByRole("button", { name: "Done" }).click();
      await walk.getByRole("heading", { name: "You have seen how it works" }).waitFor();
      await marked.first().waitFor({ state: "detached" });
      await walk.getByRole("button", { name: "How the sum is made" }).waitFor();
      await walk.getByRole("button", { name: "Quiz me on this" }).waitFor();
      // Closed, it is offered where nothing is open, and goes on.
      await p.keyboard.press("Alt+Shift+W");
      await p.getByPlaceholder("Paste a link").waitFor();
      await p.keyboard.press("Alt+Shift+G");
      await p.getByRole("option", { name: "Around small seen" }).click();
      await walk.getByRole("button", { name: /It counts to four/ }).waitFor();
      assert.deepEqual(a.errors, []);
    } finally {
      await a.browser.close();
    }
  },
);

test(
  "in the window: whoever writes in the code of a stop keeps its lines marked, where they are by then",
  { timeout: 60_000 * patience },
  async () => {
    await d.api("PATCH", "/prefs", { ask: { using: "claude" } });
    const { id } = (await d.api("POST", "/workspaces", { name: "Written in" })).data;
    const file = join(d.home, "workspaces", id, "small/model.py");
    put(join(d.home, "workspaces", id, "small"));
    await d.api("POST", "/walks/" + id, { root: "small" });
    const { page: p, ...a } = await openApp(d, { theme: "dark" });
    p.setDefaultTimeout(8000 * patience);
    try {
      await a.go("#/w/" + id);
      await p.locator(".ide").first().waitFor();
      await p.keyboard.press("Alt+Shift+G");
      await p.getByRole("option", { name: /Around small/ }).click();
      const walk = p.getByRole("region", { name: "A walk through the code" });
      await walk.getByRole("button", { name: /One number comes out/ }).click();
      const label = (at: string) => walk.getByRole("button", { name: "model.py " + at, exact: true }).waitFor();
      /** The first marked line is the one that is meant, and so many are marked. */
      const marked = (first: string, n: number) =>
        p.waitForFunction(
          ([first, n]) => {
            const all = (of: string) => [...document.querySelectorAll(".monaco-editor " + of)];
            const top = (e?: Element) => e?.getBoundingClientRect().top ?? NaN;
            const line = all(".view-lines .view-line").find((l) =>
              l.textContent!.replace(/\s+/g, " ").includes(first as string),
            );
            return all(".walk-edge").length === n && Math.abs(top(line) - top(all(".walk-lines")[0])) < 2;
          },
          [first, n] as const,
        );
      const saved = async (text: string) => {
        for (let i = 0; !readFileSync(file, "utf8").includes(text); i++) {
          assert.ok(i < 400, "it is written down");
          await p.waitForTimeout(25);
        }
      };
      await label("7–9");
      await marked("def forward", 3);
      // Above them, and what the editor draws for its own sake afterwards changes nothing about it.
      await p.locator(".monaco-editor .view-lines").click();
      await p.keyboard.press("Control+Home");
      await p.keyboard.type("# one\n# two\n");
      await saved("# two\nimport torch");
      await label("9–11");
      await marked("def forward", 3);
      // In the first of them.
      for (let i = 0; i < 6; i++) await p.keyboard.press("ArrowDown");
      await p.keyboard.press("End");
      await p.keyboard.press("ArrowLeft");
      await p.keyboard.press("ArrowLeft");
      await p.keyboard.type(", k=1");
      await saved("def forward(self, x, k=1):");
      await walk.getByRole("button", { name: "Back" }).click();
      await walk.getByRole("heading", { name: "It counts to four" }).waitFor();
      await walk.getByRole("button", { name: "Next" }).click();
      await label("9–11");
      await marked("def forward", 3);
      assert.equal(await walk.getByRole("alert").count(), 0);
      // Closed and opened again.
      await p.locator(".monaco-editor .view-lines").click();
      await p.keyboard.press("Alt+w");
      await p.getByRole("tab", { name: "model.py" }).waitFor({ state: "detached" });
      await p.keyboard.press("Control+p");
      await p.keyboard.type("model.py");
      await p.locator("[role=option]", { hasText: /model\.py\s*small$/ }).click();
      await marked("def forward", 3);
      // Thrown away, and taken back.
      await p.locator(".monaco-editor .view-line", { hasText: "forward" }).first().click();
      await p.keyboard.press("Home");
      for (let i = 0; i < 3; i++) await p.keyboard.press("Shift+ArrowDown");
      await p.keyboard.press("Shift+Home");
      await p.keyboard.press("Delete");
      await walk.getByRole("alert").getByText("These lines have changed since").waitFor();
      await p.locator(".monaco-editor .walk-lines").first().waitFor({ state: "detached" });
      await p.keyboard.press("Control+z");
      await walk.getByRole("alert").waitFor({ state: "detached" });
      await marked("def forward", 3);
      // A whole file is gone, and comes back.
      const other = join(dirname(file), "train.py");
      rmSync(other);
      await p.getByRole("tab", { name: "train.py" }).locator(".gone").waitFor();
      await walk.getByRole("button", { name: "Back" }).click();
      await walk.getByRole("alert").getByText("small/train.py is not here any more.").waitFor();
      writeFileSync(other, train);
      await walk.getByRole("alert").waitFor({ state: "detached" });
      await marked("for step in", 3);
      // Whoever looks at something else is left there, until they ask for the place.
      await p.getByRole("tab", { name: "model.py" }).click();
      await p.getByRole("tab", { name: "model.py", selected: true }).waitFor();
      await p.waitForTimeout(400);
      await p.getByRole("tab", { name: "model.py", selected: true }).waitFor();
      await walk.getByRole("button", { name: "train.py 4–6" }).click();
      await marked("for step in", 3);
      // The editor has asked for the file that was gone.
      assert.deepEqual(
        a.errors.filter((e) => !/404 .*small\/train\.py$/.test(e)),
        [],
      );
    } finally {
      await a.browser.close();
    }
  },
);

test(
  "a stop that one goes to without a line shows its place as soon as there is one",
  { timeout: 60_000 * patience },
  async () => {
    await d.api("PATCH", "/prefs", { ask: { using: "claude" } });
    const { id } = (await d.api("POST", "/workspaces", { name: "Far away" })).data;
    put(join(d.home, "workspaces", id, "small"));
    await d.api("POST", "/walks/" + id, { root: "small" });
    const way = await line(d.port, "here");
    const { page: p, ...a } = await openApp({ ...d, base: way.base }, { theme: "dark" });
    p.setDefaultTimeout(8000 * patience);
    try {
      await a.go("#/w/" + id);
      await p.locator(".ide").first().waitFor();
      await p.keyboard.press("Alt+Shift+G");
      await p.getByRole("option", { name: /Around small/ }).click();
      const walk = p.getByRole("region", { name: "A walk through the code" });
      await walk.getByRole("button", { name: /It counts to four/ }).click();
      const marked = p.locator(".monaco-editor .walk-edge");
      await marked.first().waitFor();
      way.drop();
      await walk.getByRole("button", { name: "Next" }).click();
      await walk.getByRole("heading", { name: "One number comes out" }).waitFor();
      await p.getByText("not answering").first().waitFor();
      await marked.first().waitFor({ state: "detached" });
      assert.equal(await walk.getByText("is not here any more").count(), 0, "nobody can know that now");
      way.mend();
      await p.getByRole("tab", { name: "model.py", selected: true }).waitFor();
      await marked.nth(2).waitFor();
      const seen = async () => ((await d.api("GET", "/walks/" + id)).data as WalkLine[])[0].seen;
      for (let i = 0; (await seen()) < 2; i++) {
        assert.ok(i < 200, "and it is known that they were there");
        await p.waitForTimeout(25);
      }
    } finally {
      await a.browser.close();
      way.close();
    }
  },
);

test(
  "the address of a repository is enough: the code comes, and the walk begins",
  { timeout: 60_000 * patience },
  async () => {
    await d.api("PATCH", "/prefs", { ask: { using: "claude" } });
    const dir = scratch("ocsr-walk-forge");
    const { ".env": _, ...open } = files;
    put(join(dir, "src"), open);
    const there = await forge(join(dir, "repos"));
    there.host(join(dir, "src"), "o/tiny.git", "one");
    const { page: p, ...a } = await openApp(d, { theme: "dark" });
    p.setDefaultTimeout(8000 * patience);
    try {
      await a.go("#/");
      await p.getByLabel("Paste a link, or name something new").fill(there.url + "/o/tiny.git");
      await p.getByRole("option", { name: "Show me around tiny" }).click();
      const walk = p.getByRole("region", { name: "A walk through the code" });
      await walk.getByRole("heading", { name: "Around tiny" }).waitFor();
      await walk.getByRole("button", { name: /It counts to four/ }).click();
      await p.locator(".monaco-editor .walk-edge").first().waitFor();
      const all = (await d.api("GET", "/workspaces")).data as { id: string; name: string }[];
      const [tiny, ...more] = all.filter((x) => x.name === "tiny");
      assert.ok(tiny && !more.length);
      assert.equal(readFileSync(join(d.home, "workspaces", tiny.id, "tiny/train.py"), "utf8"), train);
      // The same address once more leads to the same walk.
      await a.go("#/");
      await p.getByLabel("Paste a link, or name something new").fill(there.url + "/o/tiny.git");
      await p.getByRole("option", { name: "Show me around tiny" }).click();
      await walk.getByRole("heading", { name: "It counts to four" }).waitFor();
      assert.equal((await d.api("GET", "/walks/" + tiny.id)).data.length, 1);
      // Its page is open, in a workspace without any code: a question about it brings the code, and is what the walk is about.
      const { id } = (await d.api("POST", "/workspaces", { name: "Only reading" })).data;
      await a.go("#/w/" + id);
      await p.locator(".ide").first().waitFor();
      await p.keyboard.press("Alt+Shift+G");
      await p.getByText("There is no code in this workspace yet.").waitFor();
      await p.keyboard.press("Escape");
      const sources = [{ id: "s1", kind: "site", title: "o/tiny", url: there.url + "/o/tiny.git" }];
      await d.api("PATCH", "/workspaces/" + id, { sources, active: "s1" });
      await a.go("#/");
      await p.getByLabel("Paste a link, or name something new").waitFor();
      await p.keyboard.press("Alt+Shift+G"); // no workspace is open
      await p.getByText("Open a workspace with code in it first").waitFor();
      await a.go("#/w/" + id);
      await p.getByRole("tab", { name: "o/tiny" }).waitFor();
      await p.keyboard.press("Alt+Shift+G");
      await p.getByRole("option", { name: "Around tiny gets its code first" }).waitFor();
      await p.getByPlaceholder("What do you want to understand?").fill("how far it counts");
      await p.getByRole("option", { name: "Show me: how far it counts gets tiny first" }).click();
      await walk.getByRole("heading", { name: "how far it counts" }).waitFor();
      await walk.getByRole("button", { name: /It counts to four/ }).waitFor();
      assert.equal(readFileSync(join(d.home, "workspaces", id, "tiny/train.py"), "utf8"), train);
      // Now that it is here, nothing is said of getting it.
      await p.keyboard.press("Alt+Shift+G");
      await p.getByRole("option", { name: /Around tiny/ }).waitFor();
      assert.equal(await p.getByText(/^gets .* first$/).count(), 0);
      // There is no page at this address that could be a course.
      assert.deepEqual(
        a.errors.filter((e) => !/(routes.read|tiny.git)$/.test(e)),
        [],
      );
    } finally {
      await a.browser.close();
      there.close();
    }
  },
);

test("when a plan is used up, another account goes on with one press", { timeout: 60_000 * patience }, async () => {
  await d.api("PATCH", "/prefs", { ask: { using: "claude" } });
  const { page: p, ...a } = await openApp(d, { theme: "dark" });
  p.setDefaultTimeout(8000 * patience);
  try {
    await a.go("#/w/" + w);
    await p.locator(".ide").first().waitFor();
    await p.keyboard.press("Alt+Shift+G");
    await p.getByPlaceholder("What do you want to understand?").fill("nobody home, twice");
    await p.getByRole("option", { name: "Show me: nobody home, twice in small" }).click();
    const walk = p.getByRole("region", { name: "A walk through the code" });
    await walk.getByText("5-hour limit").waitFor();
    await walk.getByRole("button", { name: "Try again" }).waitFor();
    await walk.getByRole("button", { name: "Ask claude-second" }).click();
    await walk.getByRole("button", { name: /One number comes out/ }).waitFor();
    assert.equal((await d.api("GET", "/prefs")).data.ask.using, "claude-second", "and helps from now on");
    assert.deepEqual(a.errors, []);
  } finally {
    await a.browser.close();
  }
});
