// Notebook files: the text one edits, and that text back into the file with nothing else changed.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { fitting, seen } from "../server/modules/cells/checks.ts";
import { Notebook } from "../server/modules/cells/notebook.ts";
import { opened, saved } from "../server/modules/cells/saved.ts";
import { Store } from "../server/modules/cells/store.ts";
import { Win } from "./lib/cells.ts";
import { startDesk, type Desk } from "./lib/desk.ts";

const PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";
const cells = [
  {
    attachments: { "a.png": { "image/png": PNG } },
    cell_type: "markdown",
    id: "intro",
    metadata: { tags: ["keep"] },
    source: ["# A title\n", "\n", "with ü, $x < 1$ and ![a](attachment:a.png)"],
  },
  {
    cell_type: "code",
    execution_count: 3,
    id: "one",
    metadata: { scrolled: true },
    outputs: [
      { name: "stdout", output_type: "stream", text: ["one\n", "two\n"] },
      {
        data: { "image/png": PNG, "text/plain": ["<Figure>"] },
        metadata: { "image/png": { height: 2, width: 3 } },
        output_type: "display_data",
      },
      { data: { "text/plain": ["5"] }, execution_count: 3, metadata: {}, output_type: "execute_result" },
    ],
    source: ["# <b> is fine\n", "a = 2\n", "a + 3\n"],
  },
  { cell_type: "raw", id: "raw", metadata: {}, source: ["%% not a mark"] },
  { cell_type: "code", execution_count: null, id: "last", metadata: {}, outputs: [], source: [] },
];
const nb = { cells, metadata: { kernelspec: { name: "python3" }, own: 1.0 }, nbformat: 4, nbformat_minor: 5 };
const jupyter = JSON.stringify(nb, null, 1) + "\n";
/** The same notebook as other programs write it. */
const makers: Record<string, string> = {
  jupyter,
  "two spaces, signs as numbers, as Colab has it": JSON.stringify(nb, null, 2)
    .replaceAll("<", "\\u003c")
    .replaceAll("ü", "\\u00fc")
    .replaceAll("\n\n", "\n"),
  "on one line": JSON.stringify(nb),
  "with a mark in front and the ends of Windows": "\ufeff" + jupyter.replaceAll("\n", "\r\n"),
  "tabs, and sources as one text": JSON.stringify(
    { ...nb, cells: cells.map((c) => ({ ...c, source: c.source.join("") })) },
    null,
    "\t",
  ),
};
const TEXT = `# %% [markdown]
# # A title
#
# with ü, $x < 1$ and ![a](attachment:a.png)

# %%
# <b> is fine
a = 2
a + 3


# %% [raw]
## %% not a mark

# %%
`;
/** Lines of `b` that are not in \`a\`, and the other way round. */
const differ = (a: string, b: string) => {
  const [x, y] = [a.split("\n"), b.split("\n")];
  return [x.filter((l) => !y.includes(l)), y.filter((l) => !x.includes(l))];
};

describe("a notebook as text", () => {
  for (const [who, raw] of Object.entries(makers))
    test(who + ": what nobody changed stays byte for byte", () => {
      const n = new Notebook(raw);
      assert.equal(n.text, TEXT);
      assert.equal(n.with(TEXT), raw);
      assert.equal(n.with(TEXT.trimEnd().replaceAll("\n", "\r\n")), raw, "however the text ends");
      // One line, and back.
      const now = n.with(TEXT.replace("a = 2", "a = 20"));
      const all = JSON.parse(now.replace(/^\ufeff/, ""));
      assert.deepEqual([all.cells[1].source].flat().join(""), "# <b> is fine\na = 20\na + 3\n");
      assert.deepEqual([all.cells[0], all.cells[2]], JSON.parse(raw.replace(/^\ufeff/, "")).cells.filter((_: any, i: number) => i % 2 === 0)); // prettier-ignore
      if (who !== "on one line" && !who.startsWith("tabs"))
        assert.deepEqual(
          differ(raw, now).map((l) => l.length),
          [1, 1],
        );
      assert.equal(new Notebook(now).with(TEXT), raw);
    });

  test("cells that come, go, move and turn", () => {
    const n = new Notebook(jupyter);
    const read = (text: string) => JSON.parse(n.with(text)).cells;
    const parts = TEXT.split(/\n\n+(?=# %%)/);
    const more = read([parts[0], '# %% Mine\nprint("neu")\nx = 1', ...parts.slice(1)].join("\n\n"));
    assert.deepEqual([more[0], ...more.slice(2)], cells);
    assert.deepEqual(Object.keys(more[1]), ["cell_type", "execution_count", "id", "metadata", "outputs", "source"]);
    assert.deepEqual(
      [more[1].metadata, more[1].source, more[1].id.length],
      [{ title: "Mine" }, ['print("neu")\n', "x = 1"], 8],
    );
    assert.deepEqual(read(parts.toSpliced(1, 1).join("\n\n")), cells.toSpliced(1, 1));
    assert.deepEqual(read([parts[1], parts[0], parts[2], parts[3]].join("\n\n")), [
      cells[1],
      cells[0],
      cells[2],
      cells[3],
    ]);
    const [, turned] = read([parts[0], "# %% [markdown]\n# a = 2", ...parts.slice(2)].join("\n\n"));
    assert.deepEqual(
      [turned.cell_type, turned.source, turned.id, turned.outputs],
      ["markdown", ["a = 2"], "one", undefined],
    );
    assert.deepEqual(read(""), []);
    // The first cells of a new one, and a file that is empty.
    const fresh = JSON.parse(new Notebook("").with("# %%\nx = 1\n"));
    assert.deepEqual(
      [fresh.nbformat, fresh.cells[0].source, fresh.metadata.kernelspec.name],
      [4, ["x = 1"], "python3"],
    );
  });

  test("lines that look like marks, long texts, and the format of 2013", () => {
    const odd = ["# %% no mark\n", "## %% nor this\n", 'x = """\n', "# %%\n", '"""'];
    const n = new Notebook(JSON.stringify({ ...nb, cells: [{ ...cells[3], source: odd }] }));
    assert.equal(n.text.match(/^# %%/gm)!.length, 1);
    const [c] = JSON.parse(n.with(n.text.replace('"""\n', '"""more\n'))).cells;
    assert.equal(c.source.join(""), odd.join("").replace('"""\n', '"""more\n'));
    const old = {
      metadata: { name: "old" },
      nbformat: 3,
      nbformat_minor: 0,
      worksheets: [
        {
          cells: [
            { cell_type: "heading", level: 2, metadata: {}, source: ["Then"] },
            {
              cell_type: "code",
              input: ["1 + 1"],
              language: "python",
              metadata: {},
              outputs: [{ metadata: {}, output_type: "pyout", prompt_number: 1, text: ["2"] }],
              prompt_number: 1,
            },
          ],
        },
      ],
    };
    const o = new Notebook(JSON.stringify(old, null, 1));
    assert.equal(o.text, "# %% [markdown]\n# ## Then\n\n# %%\n1 + 1\n");
    assert.deepEqual(o.cells[1].outputs[0].data, { "text/plain": ["2"] });
    assert.equal(JSON.parse(o.with(o.text)).nbformat, 4);
  });

  test("what is wrong with a broken one is said in a sentence", () => {
    const why = (raw: string) => {
      try {
        new Notebook(raw);
      } catch (e: any) {
        return e.message;
      }
    };
    assert.match(why(jupyter.replace('"id": "one"', '"id" "one"')), /goes wrong in line 2\d\./);
    const lines = jupyter.split("\n");
    const at = lines.indexOf(' "cells": [');
    assert.match(why(jupyter.replace('"cells": [', '"cells": [,')), new RegExp(`goes wrong in line ${at + 1}\\.`));
    assert.match(why(jupyter.replace("true", "yes")), /goes wrong in line/);
    assert.match(why(jupyter.slice(0, 900)), /It ends too soon\./);
    assert.match(why("[1, 2]"), /It is not a notebook/);
    assert.match(why('{"a": 1}'), /It has no cells/);
    assert.match(why(jupyter.replace(' "metadata"', "\n<<<<<<< HEAD\n=======\n>>>>>>> other\n")), /met in git/);
  });

  test("results go into the file and come back as they were", () => {
    const store = new Store();
    const wrong = {
      ename: "ZeroDivisionError",
      evalue: "division by zero",
      output_type: "error",
      traceback: [
        "\x1b[31m-----------\x1b[39m",
        "ZeroDivisionError      Traceback (most recent call last)",
        "\x1b[36mCell\x1b[39m\x1b[36m \x1b[39m\x1b[32mIn[2]\x1b[39m\x1b[32m, line 4\x1b[39m",
        "\x1b[1;32m      3\x1b[39m x\n\x1b[32m----> \x1b[39m\x1b[32m4\x1b[39m half(\x1b[32m3\x1b[39m)",
        "\x1b[36mFile \x1b[39m\x1b[32m~/lib/python3.12/site-packages/lib.py:7\x1b[39m, in \x1b[36mhalf\x1b[39m\x1b[34m(x)\x1b[39m",
        "\x1b[32m----> \x1b[39m\x1b[32m7\x1b[39m return x / 0",
        "\x1b[31mZeroDivisionError\x1b[39m: division by zero",
      ],
    };
    const all = opened([...cells[1].outputs!, wrong], store, (n) => "id" + n);
    assert.deepEqual(all[0], { t: "text", lines: ["one", "two"] });
    assert(all[1].t === "show" && all[1].size?.join() === "3,2" && all[2].t === "show" && all[2].value);
    assert(all[3].t === "error");
    assert.deepEqual(all[3].wrong[0].calls, [
      { name: "", cell: "id2", line: 4, own: true, text: "half(3)" },
      { name: "half", path: "~/lib/python3.12/site-packages/lib.py", line: 7, own: false, text: "return x / 0" },
    ]);
    const back = saved(all, store, 3, () => 2);
    assert.deepEqual(back.slice(0, 3), cells[1].outputs);
    assert.deepEqual(opened([back[3]], store, (n) => "id" + n)[0], all[3]);
  });
});

describe("cells and the language servers", () => {
  const cell = (...lines: string[]) => ["# %%", ...lines, ""];
  const all = [
    ...cell("!pip install 'x", "%time a = f(1)", "files = !ls", "np.dot?", "if a:", "    %cd ..", "    b = 1"),
    ...cell("%%bash", "echo it's $HOME"),
    ...cell("%%time", "await go()", "", "def g():", "    await go()"),
  ];
  const text = all.join("\n");
  test("they are given Python, line for line as long as before", () => {
    const given = seen(text, "a.py").split("\n");
    assert.deepEqual(given.map((l) => l.length), all.map((l) => l.length)); // prettier-ignore
    assert.deepEqual(given.map((l) => l.trimEnd()), [
      ...cell("0", "0;    a = f(1)", "files = []", "np.dot", "if a:", "    0", "    b = 1"),
      ...cell("", ""),
      ...cell("", "await go()", "", "def g():", "    await go()"),
    ]); // prettier-ignore
    const plain = "x = 1\n!ls\n";
    assert.equal(seen(plain, "a.py"), plain, "a program without cells is left alone");
  });
  test("what is right in a session is no mistake", () => {
    const at = (words: string, message: string, code?: string) => ({
      range: { start: { line: all.lastIndexOf(words), character: 0 } },
      message,
      code,
    });
    const said = [
      at("files = !ls", "Expected expression"),
      { ...at("await go()", '"await" allowed only within async function') },
      at("    await go()", '"await" allowed only within async function'),
      at("    b = 1", '"display" is not defined', "reportUndefinedVariable"),
      at("    b = 1", '"nothing" is not defined', "reportUndefinedVariable"),
      at("def g():", 'Function declaration "g" is obscured', "reportRedeclaration"),
    ];
    assert.deepEqual(fitting(said, text, "a.ipynb").map((d) => said.indexOf(d)), [2, 4]); // prettier-ignore
    assert.equal(fitting(said, "x = 1", "a.py").length, 6);
  });
});

describe("a notebook in a workspace", { concurrency: true }, () => {
  let d: Desk;
  let ws = "";
  before(async () => {
    d = await startDesk();
    ws = (await d.api("POST", "/workspaces", { name: "Books" })).data.id;
  });
  after(() => d.stop());
  const file = (p: string) => join(d.home, "workspaces", ws, p);
  const read = (p: string) => readFileSync(file(p), "utf8");
  const url = (p: string) => `/workspaces/${ws}/file/${p}`;
  const sources = ["", "# <b> is fine\na = 2\na + 3", "", ""];
  const open = (path: string) =>
    new Win(d, ws, path).open(sources, ["text\0\0# A title\n\nwith ü, $x < 1$ and ![a](attachment:a.png)", undefined, "raw\0\0%% not a mark"]); // prettier-ignore

  test("it opens with its results, and a run goes into the file", async () => {
    writeFileSync(file("run.ipynb"), jupyter);
    const f = (await d.api("GET", url("run.ipynb"))).data;
    assert.deepEqual([f.text, f.encoding], [TEXT, "notebook"]);
    const w = await open("run.ipynb");
    assert.equal(w.cell(1)!.outputs.length, 3);
    assert.deepEqual([w.cell(1)!.facts.n, w.cell(1)!.facts.phase], [3, "done"]);
    w.again([{ i: 1, source: "a = 2\na + 3" }]);
    await w.until(() => w.cell(1)!.facts.n === 1 && w.cell(1)!.facts.phase === "done");
    await w.until(() => w.at.length);
    const now = JSON.parse(read("run.ipynb"));
    assert.deepEqual(now.cells[1].outputs, [
      { data: { "text/plain": ["5"] }, execution_count: 1, metadata: {}, output_type: "execute_result" },
    ]);
    assert.deepEqual([now.cells[0], now.cells[2], now.cells[3]], [cells[0], cells[2], cells[3]]);
    // The window still has the time from before the run: nothing it does not know has changed but the results.
    const put = await d.api("PUT", url("run.ipynb"), {
      text: TEXT.replace("a = 2", "a = 7"),
      at: f.at,
      encoding: "notebook",
    });
    assert.equal(put.status, 200);
    const then = JSON.parse(read("run.ipynb"));
    assert.deepEqual([then.cells[1].source[1], then.cells[1].outputs.length], ["a = 7\n", 1]);
    // Somebody else's change is another matter.
    writeFileSync(file("run.ipynb"), read("run.ipynb").replace("A title", "Theirs"));
    const late = { text: TEXT, at: put.data.at, encoding: "notebook" };
    assert.equal((await d.api("PUT", url("run.ipynb"), late)).status, 409);
    w.close();
  });

  test("results of a cell that is not saved yet wait for it", async () => {
    writeFileSync(file("new.ipynb"), jupyter);
    const at = (await d.api("GET", url("new.ipynb"))).data.at;
    const w = await open("new.ipynb");
    const [i] = w.start("print('later')");
    await w.done(i);
    await new Promise((r) => setTimeout(r, 700));
    assert.equal(read("new.ipynb"), jupyter);
    const text = TEXT + "\n# %%\nprint('later')\n";
    assert.equal((await d.api("PUT", url("new.ipynb"), { text, at, encoding: "notebook" })).status, 200);
    assert.deepEqual(JSON.parse(read("new.ipynb")).cells[4].outputs, [
      { name: "stdout", output_type: "stream", text: ["later\n"] },
    ]);
    w.close();
  });

  test("what another program puts into the file is seen", async () => {
    writeFileSync(file("disk.ipynb"), jupyter);
    await d.api("GET", `/workspaces/${ws}/tree`);
    const w = await open("disk.ipynb");
    writeFileSync(file("disk.ipynb"), jupyter.replace('"one\\n"', '"changed\\n"'));
    await w.until(() => JSON.stringify(w.cell(1)!.outputs[0]).includes("changed"));
    w.close();
  });

  test("its history is that of its cells, and going back keeps what they gave", async () => {
    writeFileSync(file("past.ipynb"), jupyter);
    const { at } = (await d.api("GET", url("past.ipynb"))).data;
    await d.api("PUT", url("past.ipynb"), { text: TEXT.replace("a = 2", "a = 8"), at, encoding: "notebook" });
    const { versions } = (await d.api("GET", `/history/${ws}?path=past.ipynb`)).data;
    assert.deepEqual(versions.map((v: any) => [v.added, v.removed]), [[1, 1], [15, 0]]); // prettier-ignore
    const first = (await d.api("GET", `/history/${ws}/version/${versions[1].id}`)).data;
    assert.equal(first.text, TEXT);
    assert.equal((await d.api("POST", `/history/${ws}/restore`, { id: versions[1].id })).status, 200);
    assert.equal(read("past.ipynb"), jupyter);
    // One that was deleted comes back whole.
    await d.api("POST", `/workspaces/${ws}/files`, { do: "delete", path: "past.ipynb" });
    const [gone] = (await d.api("GET", `/history/${ws}/deleted`)).data.filter((g: any) => g.path === "past.ipynb");
    await d.api("POST", `/history/${ws}/restore`, { id: gone.id });
    assert.equal(read("past.ipynb"), jupyter);
  });

  test("a search reads its cells, with and without ripgrep, and replaces in them", async () => {
    // In a workspace of its own: a search finds what other tests write.
    const ws = (await d.api("POST", "/workspaces", { name: "Search" })).data.id;
    const file = (p: string) => join(d.home, "workspaces", ws, p);
    const read = (p: string) => readFileSync(file(p), "utf8");
    writeFileSync(file("find.ipynb"), jupyter.replace("a + 3", "needle(3)"));
    writeFileSync(file("find.py"), "x = 1\nneedle(3)\n");
    const hit = async (text: string) => (await d.api("POST", `/workspaces/${ws}/find`, { text })).data;
    const found = await hit("needle");
    assert.deepEqual(
      found.files.map((f: any) => [f.path, f.lines.map((l: any) => [l.line, l.text])]),
      [
        ["find.ipynb", [[9, "needle(3)"]]],
        ["find.py", [[2, "needle(3)"]]],
      ],
    );
    assert.equal((await hit("execution_count")).count, 0);
    const r = await d.api("POST", `/workspaces/${ws}/replace`, { text: "needle", to: "a <" });
    assert.equal(r.data.count, 2);
    assert.equal(read("find.ipynb"), jupyter.replace("a + 3", "a <(3)"));
    await d.api("POST", `/workspaces/${ws}/replace/undo`, { undo: r.data.undo });
    assert.equal(read("find.ipynb"), jupyter.replace("a + 3", "needle(3)"));
  });

  test("git's text of it is its cells, and a broken one is shown as it is, with the reason", async () => {
    const g = (await d.api("POST", "/workspaces", { name: "Repo" })).data.id;
    const cwd = join(d.home, "workspaces", g);
    writeFileSync(join(cwd, "a.ipynb"), jupyter);
    const git = (...a: string[]) =>
      execFileSync("git", ["-c", "user.name=x", "-c", "user.email=x@example.com", ...a], { cwd, stdio: "ignore" });
    git("init");
    git("add", ".");
    git("commit", "-m", "x");
    assert.equal((await d.api("GET", `/workspaces/${g}/git/head/a.ipynb`)).data.text, TEXT);
    writeFileSync(join(cwd, "a.ipynb"), jupyter.slice(0, 500));
    const f = (await d.api("GET", `/workspaces/${g}/file/a.ipynb`)).data;
    assert.deepEqual([f.text, f.encoding], [jupyter.slice(0, 500), "utf-8"]);
    assert.match(f.broken, /cannot be read/);
    // Mended by hand, in the text it is shown as.
    await d.api("PUT", `/workspaces/${g}/file/a.ipynb`, { text: jupyter, at: f.at, encoding: "utf-8" });
    assert.equal((await d.api("GET", `/workspaces/${g}/file/a.ipynb`)).data.encoding, "notebook");
  });

  test("a picture kept in a text cell is shown, and one it has no more is not kept", async () => {
    writeFileSync(file("pic.ipynb"), jupyter);
    const w = await open("pic.ipynb");
    const ref = w.cell(0)!.facts.files!["a.png"];
    const r = await fetch(`${d.base}/api/cells/data/${ref}`, { headers: { Authorization: "Bearer " + d.key } });
    assert.deepEqual([r.headers.get("content-type"), Buffer.from(await r.arrayBuffer()).toString("base64")], ["image/png", PNG]); // prettier-ignore
    w.close();
  });

  test("a program that is called .ipynb becomes a notebook, and the other way round", async () => {
    const move = (path: string, to: string) => d.api("POST", `/workspaces/${ws}/files`, { do: "move", path, to });
    writeFileSync(file("tool.py"), "import os\n\n# %% [markdown]\n# Words\n");
    await move("tool.py", "tool.ipynb");
    const made = JSON.parse(read("tool.ipynb"));
    assert.deepEqual(made.cells.map((c: any) => [c.cell_type, c.source.join("")]), [["code", "import os"], ["markdown", "Words"]]); // prettier-ignore
    await move("tool.ipynb", "again.py");
    assert.equal(read("again.py"), "# %%\nimport os\n\n# %% [markdown]\n# Words\n");
    // Under any other name it stays what it is.
    writeFileSync(file("kept.ipynb"), jupyter);
    await move("kept.ipynb", "kept.json");
    assert.equal(read("kept.json"), jupyter);
  });

  test("the owner's text goes over a file that cannot be read", async () => {
    writeFileSync(file("over.ipynb"), jupyter.slice(0, 500));
    const r = await d.api("PUT", url("over.ipynb"), { text: TEXT, force: true, encoding: "notebook" });
    assert.equal(r.status, 200);
    assert.equal((await d.api("GET", url("over.ipynb"))).data.text, TEXT.replace("a + 3\n\n\n", "a + 3\n\n"));
  });

  test("one that is made here is a notebook everywhere, and one for R says so", async () => {
    await d.api("POST", `/workspaces/${ws}/files`, { do: "write", files: { "made.ipynb": "# %%\nx = 1\n" } });
    assert.equal(JSON.parse(read("made.ipynb")).cells[0].source[0], "x = 1");
    writeFileSync(file("r.ipynb"), jupyter.replace('"name": "python3"', '"name": "ir", "display_name": "R", "language": "R"')); // prettier-ignore
    const w = await open("r.ipynb");
    w.again([{ i: 1, source: "1" }]);
    await w.until(() => w.fails.length);
    assert.match(w.fails[0], /written for R/);
    w.close();
  });
});
