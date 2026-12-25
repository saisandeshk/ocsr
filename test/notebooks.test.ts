// Notebooks on the web: from a pasted address to a page one reads, and from there into the reader's own copy.
import assert from "node:assert/strict";
import { existsSync, readFileSync, rmSync } from "node:fs";
import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { pathToFileURL } from "node:url";
import { d2l, quarto } from "../client/src/features/lesson/dialects.ts";
import { former } from "../client/src/features/run/former.ts";
import { Store } from "../server/modules/cells/store.ts";
import { titleIn, WebNotebooks } from "../server/modules/cells/web.ts";
import { addressOf, called, notebookAt } from "../shared/notebooks.ts";
import { type Desk, openApp, patience, placed, root, startDesk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

const text = (source: string) => ({ cell_type: "markdown", metadata: {}, source });
const code = (source: string, n: number | null = null, outputs: object[] = [], metadata = {}) => ({
  cell_type: "code",
  execution_count: n,
  metadata,
  outputs,
  source,
});
const file = (cells: object[]) =>
  JSON.stringify({ cells, metadata: { language_info: { name: "python" } }, nbformat: 4, nbformat_minor: 4 }, null, 1);
const dot = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==";

describe("where a notebook is", () => {
  const same = "web/github.com/o/r/blob/main/a/b.ipynb";
  const raw = "https://raw.githubusercontent.com/o/r/main/a/b.ipynb";
  for (const [href, ref, from] of [
    ["https://github.com/o/r/blob/main/a/b.ipynb?plain=1#L3", same, raw],
    ["https://raw.githubusercontent.com/o/r/refs/heads/main/a/b.ipynb", same, raw],
    ["https://colab.research.google.com/github/o/r/blob/main/a/b.ipynb#scrollTo=x", same, raw],
    ["https://nbviewer.org/github/o/r/blob/main/a/b.ipynb", same, raw],
    ["https://mybinder.org/v2/gh/o/r/main?labpath=a%2Fb.ipynb", same, raw],
    [
      "https://colab.research.google.com/drive/1YIfmkftLrz6MPTOO9Vwqrop2Q5llHIGK?usp=sharing",
      "web/colab.research.google.com/drive/1YIfmkftLrz6MPTOO9Vwqrop2Q5llHIGK",
      "https://drive.usercontent.google.com/download?id=1YIfmkftLrz6MPTOO9Vwqrop2Q5llHIGK&export=download",
    ],
    [
      "https://gist.github.com/someone/d4dee566867f8291f086",
      "web/gist.github.com/someone/d4dee566867f8291f086",
      "https://gist.githubusercontent.com/someone/d4dee566867f8291f086/raw",
    ],
    [
      "https://huggingface.co/datasets/o/r/blob/main/n%20b.ipynb",
      "web/huggingface.co/datasets/o/r/blob/main/n%20b.ipynb",
      "https://huggingface.co/datasets/o/r/resolve/main/n%20b.ipynb",
    ],
    [
      "https://gitlab.com/o/r/-/blob/main/b.ipynb",
      "web/gitlab.com/o/r/-/blob/main/b.ipynb",
      "https://gitlab.com/o/r/-/raw/main/b.ipynb",
    ],
    [
      "https://www.kaggle.com/code/someone/a-tutorial/notebook",
      "web/www.kaggle.com/code/someone/a-tutorial",
      "https://www.kaggle.com/api/v1/kernels/pull?userName=someone&kernelSlug=a-tutorial",
    ],
    ["http://town.test:81/a.ipynb", "web/http:town.test:81/a.ipynb", "http://town.test:81/a.ipynb"],
  ])
    test(href, () => {
      const at = notebookAt(href)!;
      assert.deepEqual([at.ref, at.raw], [ref, from]);
      assert.equal(notebookAt(addressOf(ref))!.ref, ref, "and back");
    });
  test("everything else is a page", () => {
    for (const x of ["https://github.com/o/r", "https://github.com/o/r/blob/main/a.py", "https://x.org/", "a.ipynb"])
      assert.equal(notebookAt(x), undefined, x);
  });
  test("what it is called", () => {
    assert.deepEqual(called("04.02-Simple-Scatter-Plots.ipynb"), { no: "04.02", title: "Simple Scatter Plots" });
    assert.deepEqual(called("demo.ipynb"), { no: undefined, title: "Demo" });
    const cells = [text("##### Copyright 2019"), text("[![badge](a.svg)](b)\n\n# **The** [first](x) `one`")];
    assert.equal(titleIn(cells.map((c) => ({ kind: "text", source: c.source }))), "The first one");
  });
});

test("the marks of a book become words, and links to its other chapters", () => {
  const labels = {
    "chapter_a/one": { sec_one: "The First One", subsec_two: "Going On", fig_x: "" },
    "chapter_b/two": { sec_b: "Something Else", fig_y: "" },
  };
  const read = d2l("web/github.com/d2l-ai/d2l-pytorch-colab/blob/master/chapter_a/one.ipynb", labels);
  const at = "https://github.com/d2l-ai/d2l-pytorch-colab/blob/master/chapter_b/two.ipynb";
  const says: [string, string][] = [
    ["# [**The First One**]\n:label:`sec_one`\n\nHere.", "# The First One\n\n\nHere."],
    [
      "As in :numref:`sec_b` and :numref:`subsec_two`.",
      `As in [Something Else](${at}#something-else) and [Going On](#going-on).`,
    ],
    ["See :numref:`fig_x`, then :numref:`fig_y`.", `See the figure, then [the figure](${at}).`],
    [
      "Layers :cite:`Vaswani.Shazeer.Parmar.ea.2017,Bahdanau.Cho.2014`",
      "Layers (Vaswani et al., 2017; Bahdanau and Cho, 2014)",
    ],
    ["The book by :citet:`Peters.Janzing.Scholkopf.2017`", "The book by Peters et al. (2017)"],
    [
      "$$a = b$$ :eqlabel:`eq_a`\n\nBy :eqref:`eq_a`, (**this**) holds.",
      "$$a = b$$\n\nBy the equation above, this holds.",
    ],
    ["![A net](../img/n.svg)\n:width:`400px`\n:label:`fig_x`", "![A net](../img/n.svg)\n\n"],
  ];
  for (const [from, to] of says) assert.equal(read(from), to);
});

test("its second edition cites in another way", () => {
  const says: [string, string][] = [
    [
      "used **post-norm** [@Vaswani.Shazeer.Parmar.ea.2017; @Rudin.1976].",
      "used **post-norm** (Vaswani et al., 2017; Rudin, 1976).",
    ],
    ["The DDPM [@ho2020denoising] and [@BellmanDPBook]", "The DDPM (Ho, 2020) and (Bellman DPBook)"],
    ["As @Kingma.Ba.2014 showed", "As Kingma and Ba (2014) showed"],
    ["Each query--key pair: `a--b`, $x--y$", "Each query–key pair: `a--b`, $x--y$"],
    ["Text--dash\n\n```sh\nrun a--b [@x]\n```\n", "Text–dash\n\n```sh\nrun a--b [@x]\n```\n"],
    ['Here[\\ and there]{.content-visible when-profile="staging"}.', "Here."],
    [
      "Write to a@b.org, use `@property` or [a link](x@y) and [0, 1]",
      "Write to a@b.org, use `@property` or [a link](x@y) and [0, 1]",
    ],
  ];
  for (const [from, to] of says) assert.equal(quarto(from), to);
});

test("what a library no longer has: its name today", () => {
  const says: [string, string | null][] = [
    [
      "OSError: 'seaborn-whitegrid' is not a valid package style, path of style file, URL of style file, or library style name",
      "seaborn-v0_8-whitegrid",
    ],
    ["AttributeError: 'DataFrame' object has no attribute 'append'", "pd.concat([a, b])"],
    ["TypeError: Cannot perform reduction 'mean' with string dtype", ".mean(numeric_only=True)"],
    ["AttributeError: module 'numpy' has no attribute 'in1d'", "np.isin"],
    ["ModuleNotFoundError: No module named 'sklearn.cross_validation'", "sklearn.model_selection"],
    ["ImportError: cannot import name 'Imputer' from 'sklearn.preprocessing' (/x/__init__.py)", "SimpleImputer"],
    ["AttributeError: module 'matplotlib.cm' has no attribute 'get_cmap'", "plt.get_cmap"],
    ["TypeError: FigureBase.gca() got an unexpected keyword argument 'projection'", "add_subplot(projection='3d')"],
    ["AttributeError: module 'collections' has no attribute 'Mapping'", "collections.abc.Mapping"],
    ["FileNotFoundError: [Errno 2] No such file or directory: '/kaggle/input/titanic/train.csv'", "`titanic`"],
    ["FileNotFoundError: [Errno 2] No such file or directory: '/content/drive/MyDrive/a/b.csv'", "`b.csv`"],
    ["AssertionError: Torch not compiled with CUDA enabled", "no graphics card"],
    ["AttributeError: 'list' object has no attribute 'push'", null],
    ["AttributeError: module 'numpy' has no attribute 'linsapce'", null],
  ];
  const colab = "from google.colab import drive";
  assert.match(former("ModuleNotFoundError: No module named 'google'", colab)!, /belongs to Colab/);
  assert.equal(former("ModuleNotFoundError: No module named 'google'", "import google.generativeai as genai"), null);
  for (const [error, now] of says)
    if (now) assert.ok(former(error)?.includes(now), `${error}: ${former(error)}`);
    else assert.equal(former(error), null, error);
});

test("read from the web: results, colors, neighbours; kept for a day, and when the web is away", async () => {
  const dir = scratch("ocsr-notebooks");
  const asked: string[] = [];
  let up = true;
  const answer = (body: string, headers = {}) => ({ url: "", status: 200, headers, type: "", body: Buffer.from(body) });
  const book = file([
    text("# Lists\n\n```python\nxs = []\n```"),
    code("xs = [1, 2]\nxs", 3, [
      { output_type: "execute_result", data: { "text/plain": "[1, 2]" }, execution_count: 3 },
    ]),
    code("#hide\nplot()", 4, [{ output_type: "display_data", data: { "image/png": dot }, metadata: {} }]),
  ]);
  const get = async (href: string) => {
    asked.push(href);
    if (!up) throw new Error("no line");
    if (href.includes("/chapter_x/index.md")) return answer("# X\n\n```toc\n:maxdepth: 2\n\n10-c\n01-a\n02-b\n```\n");
    if (href.startsWith("https://api.github.com/"))
      return answer(
        JSON.stringify(
          ["10-c", "02-b", "01-a", "x"].map((n) => ({ type: "file", name: n + (n === "x" ? ".md" : ".ipynb") })),
        ),
      );
    if (href.includes("kaggle"))
      return answer(JSON.stringify({ metadata: { title: "Ships" }, blob: { source: book } }));
    if (href.includes("drive"))
      return answer(book, { "content-disposition": 'attachment; filename="my_own-lists.ipynb"' });
    return href.endsWith("gone.ipynb") ? { ...answer(""), status: 404 } : answer(book);
  };
  const web = () => new WebNotebooks(new Store(), { dir, get: get as any });
  const w = web();
  const d = await w.doc("web/github.com/o/r/blob/main/nb/02-b.ipynb");
  const n = d.notebook!;
  assert.deepEqual([d.title, d.no, d.courseTitle, n.lang, n.name], ["Lists", "02", "o/r", "python", "02-b.ipynb"]);
  assert.deepEqual(
    [d.prev, d.next].map((x) => [x?.ref, x?.no, x?.title]),
    [
      ["web/github.com/o/r/blob/main/nb/01-a.ipynb", "01", "A"],
      ["web/github.com/o/r/blob/main/nb/10-c.ipynb", "10", "C"],
    ],
  );
  assert.deepEqual(
    n.cells.map((c) => [c.kind, c.n, !!c.hidden, c.outputs?.length]),
    [
      ["text", undefined, false, undefined],
      ["code", 3, false, 1],
      ["code", 4, true, 1],
    ],
  );
  assert.match(n.cells[1].html!, /<span style="color:var\(--s-number\)">1<\/span>/);
  assert.match(n.colors["python\0xs = []"], /xs/);
  assert.equal([...w.refs()].length, 1, "its picture is held");
  const chapter = await w.doc("web/github.com/smolix/d2l-neu/blob/notebooks/pytorch/chapter_x/01-a.ipynb");
  assert.deepEqual([chapter.prev?.title, chapter.next?.title], ["C", "B"], "in the order its book gives");
  const before = asked.length;
  await w.doc("web/github.com/o/r/blob/main/nb/02-b.ipynb");
  up = false;
  await web().doc("web/github.com/o/r/blob/main/nb/02-b.ipynb");
  assert.equal(asked.length, before, "nothing is fetched twice in a day");
  assert.equal((await web().doc("web/github.com/o/r/blob/main/nb/02-b.ipynb", true)).title, "Lists", "or is away");
  up = true;
  const k = await w.doc("web/www.kaggle.com/code/someone/ships");
  assert.deepEqual([k.title, k.notebook!.name], ["Ships", "ships.ipynb"]);
  const drive = await w.doc("web/colab.research.google.com/drive/1YIfmkftLrz6MPTOO9Vwqrop2Q5llHIGK");
  assert.equal(drive.notebook!.name, "my_own-lists.ipynb");
  await assert.rejects(
    w.doc("web/github.com/o/r/blob/main/gone.ipynb"),
    /github\.com has no notebook here that everybody/,
  );
  await assert.rejects(w.doc("web/github.com/o/r"), /not the address of a notebook/);
  rmSync(dir, { recursive: true, force: true });
});

describe("in the window", () => {
  let d: Desk;
  let site: Server;
  let at = "";
  const much = Array.from({ length: 12 }, (_, i) =>
    text(`Paragraph ${i}. ${"All of this has a height of its own. ".repeat(9)}`),
  );
  const pages: Record<string, string> = {
    "/first.ipynb": file([
      text(
        '[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/x)\n\n# Counting up\n\nWith $n = 3$, and <b onclick="alert(1)">care</b>.<script>window.ran = 1</script>\n\n![A dot](pic/dot.png)\n\nThen [the next one](second.ipynb), and [Adding](#Adding).',
      ),
      code("n = 3", 1),
      ...much,
      text("## Adding\n\nEvery number from 1 to `n`.\n\n![A dot](pic/dot.png)"),
      code("total = sum(range(n + 1))\nprint(total)", 2, [{ output_type: "stream", name: "stdout", text: "6\n" }]),
      code("raise ValueError(total)", 3),
      ...much,
    ]),
    "/second.ipynb": file([text("# The next one\n\nNothing here.")]),
  };
  before(async () => {
    site = createServer((q, r) => {
      const page = pages[q.url!];
      if (q.url === "/pic/dot.png")
        return void r.writeHead(200, { "Content-Type": "image/png" }).end(Buffer.from(dot, "base64"));
      r.writeHead(page ? 200 : 404).end(page ?? "gone");
    });
    await new Promise<void>((done) => site.listen(0, "127.0.0.1", done));
    at = `http://town.test:${(site.address() as AddressInfo).port}`;
    const load = "--import " + pathToFileURL(join(import.meta.dirname, "lib/names.mjs"));
    d = await startDesk({ env: { NODE_OPTIONS: load, OCSR_ALLOW_PRIVATE: "1" } });
  });
  after(async () => {
    await d.stop();
    site.close();
  });
  test(
    "a pasted link becomes a page; a cell of it runs in one's own copy",
    { timeout: 60_000 * patience },
    async (t) => {
      if (!existsSync(join(root, "client/dist/index.html"))) return t.skip();
      const w = (await d.api("POST", "/workspaces", { name: "Books" })).data.id;
      const a = await openApp(d, { theme: "dark", args: ["--host-resolver-rules=MAP *.test 127.0.0.1"] });
      const p = a.page;
      p.setDefaultTimeout(10_000 * patience);
      try {
        await a.go("#/w/" + w);
        await p.keyboard.press("Control+k");
        await p.keyboard.type(at + "/first.ipynb");
        await p.keyboard.press("Enter");
        const page = p.locator("[role=document]");
        await page.getByRole("heading", { name: "Counting up", level: 1 }).waitFor();
        // Its badge is gone, its formula drawn, its picture found beside it, and nothing of it runs.
        assert.equal(await page.locator("img").count(), 2);
        await page.locator(".math .katex").waitFor();
        assert.equal(
          await page.locator(".katex-mathml annotation").textContent(),
          "n = 3",
          "its source is marked as such",
        );
        await p.waitForFunction(
          () => document.querySelector<HTMLImageElement>("[role=document] img")?.naturalWidth === 1,
        );
        assert.equal(await p.evaluate(() => (window as any).ran), undefined);
        assert.equal(await page.locator("[onclick]").count(), 0);
        assert.deepEqual(await page.locator(".given").allInnerTexts(), ["6"]);

        const adding = page.locator(".code.cell").nth(1);
        await adding.hover();
        await adding.getByRole("button", { name: "Run it in the editor" }).click();
        await p.getByRole("button", { name: "Open your copy" }).waitFor();
        const out = p.locator(".cell-zone.out");
        await p.waitForFunction(() => /\b6\b/.test(document.querySelector(".cell-zone.out")?.textContent ?? ""));
        await p.waitForFunction(() =>
          /^Python 3/.test(
            [...document.querySelectorAll("footer button")]
              .map((b) => b.textContent!.trim())
              .find((x) => /Python/.test(x)) ?? "",
          ),
        );
        assert.equal(await out.count(), 1, "the one after it was left alone");
        const copy = (await d.api("GET", `/workspaces/${w}/file/notebooks/first.ipynb`)).data;
        assert.match(copy.text, /total = sum/);
        assert.deepEqual(
          (await d.api("GET", `/cells/taken/${w}?ref=${encodeURIComponent(notebookAt(at + "/first.ipynb")!.ref)}`))
            .data,
          { path: "notebooks/first.ipynb" },
        );
        // The very cell stands at the top, whatever is above it.
        // (Its first words change when the checker writes a type behind them.)
        const line = p.locator(".view-line", { hasText: "sum(range(n + 1))" }).first();
        const box = await placed(p, line);
        assert.ok(box.y > 80 && box.y < 260, `it is in view: ${box.y}`);
        // The picture is not beside the copy, and still it is shown there.
        await p.waitForFunction(
          () => document.querySelector<HTMLImageElement>('.cell-zone.prose img[alt="A dot"]')?.naturalWidth === 1,
        );

        // A link to another notebook turns the page, and there is a way back.
        await page.getByText("the next one").click();
        await page.getByRole("heading", { name: "The next one", level: 1 }).waitFor();
        await p.getByRole("button", { name: "Back to where you were" }).click();
        await page.getByRole("heading", { name: "Counting up", level: 1 }).waitFor();
        assert.deepEqual(a.errors, []);
        // One that nobody may read stays with its own page.
        await p.keyboard.press("Control+k");
        await p.keyboard.type(at + "/secret.ipynb");
        await p.keyboard.press("Enter");
        for (let i = 0; ; i++) {
          const { sources } = (await d.api("GET", "/workspaces/" + w)).data;
          if (sources.length === 2) {
            assert.equal(sources[1].kind, "site");
            break;
          }
          assert.ok(i < 100, "it opens as a page");
          await p.waitForTimeout(60);
        }
      } finally {
        await a.browser.close();
      }
    },
  );
  test("a copy that got another name is still the copy", async () => {
    const w = (await d.api("POST", "/workspaces", { name: "Moved" })).data.id;
    const { ref } = notebookAt(at + "/first.ipynb")!;
    const taken = async () => (await d.api("GET", `/cells/taken/${w}?ref=${encodeURIComponent(ref)}`)).data.path;
    assert.equal(await taken(), null);
    assert.equal((await d.api("POST", "/cells/take/" + w, { ref })).data.path, "notebooks/first.ipynb");
    assert.equal(
      (await d.api("POST", "/cells/take/" + w, { ref })).data.path,
      "notebooks/first.ipynb",
      "not a second one",
    );
    await d.api("POST", `/workspaces/${w}/files`, { do: "move", path: "notebooks/first.ipynb", to: "mine.ipynb" });
    assert.equal(await taken(), "mine.ipynb");
    assert.equal(
      readFileSync(join(d.home, "workspaces", w, "mine.ipynb"), "utf8"),
      pages["/first.ipynb"],
      "byte for byte",
    );
    await d.api("POST", `/workspaces/${w}/files`, { do: "delete", path: "mine.ipynb" });
    assert.equal(await taken(), null);
  });
});
