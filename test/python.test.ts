import "./lib/cache.ts";
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { mkdirSync, readdirSync, readFileSync, symlinkSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { after, before, test } from "node:test";
import { atEnds } from "../client/src/ide/ends.ts";
import { imports, onlyDefines } from "../shared/python.ts";
import { DISPLAY, MATH } from "../shared/lsp.ts";
import { environments } from "../server/environments.ts";
import { markdown, marked, parts } from "../server/modules/lsp/python/docstring.ts";
import { changes } from "../server/modules/lsp/python/imports.ts";
import { ownNames, plain, spread } from "../server/modules/lsp/python/index.ts";
import { called, quoted } from "../server/modules/lsp/python/where.ts";
import { clear, lent } from "../server/modules/lsp/python/lent.ts";
import { ahead, bound, bring, line, Names } from "../server/modules/lsp/python/names.ts";
import { popular, usualFirst } from "../server/modules/lsp/python/popular.ts";
import { openApp, root, startDesk, type Desk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";
import { labels, speak, type Space } from "./lib/server.ts";

// Python in the editor as an IDE has it. The libraries here are small ones made for this, so that nothing depends on what is installed.
const put = (dir: string, files: Record<string, string>) => {
  for (const [f, text] of Object.entries(files)) {
    mkdirSync(dirname(join(dir, f)), { recursive: true });
    writeFileSync(join(dir, f), text);
  }
};
const TINY = {
  "tiny/__init__.py":
    '"""Small tensors for small machines."""\nimport math, os\nfrom .tensor import Tensor as Tensor, zeros as zeros\nfrom . import nn as nn\nVERSION = "1.0"\n',
  "tiny/tensor.py":
    'class Tensor:\n    """A box of numbers."""\n    shape: tuple\n    def mean(self) -> float:\n        """What they are on average."""\n        return 0.0\n    def map2_(self) -> None: ...\n    def unsqueeze(self) -> "Tensor":\n        return self\ndef zeros(*size: int, device=None) -> Tensor:\n    """Nothing but zeros."""\n    return Tensor()\n',
  "tiny/nn/__init__.py": "from .modules import Linear as Linear\nfrom . import functional as functional\n",
  "tiny/nn/functional.py": "def softmax(x, dim: int): ...\n",
  // Its names are made when it is loaded: they stand nowhere in the text.
  "tiny/made.py":
    'def _make(name):\n    def f(x, y=1): return x\n    f.__name__, f.__doc__ = name, f"Says {name}."\n    globals()[name] = f\nfor n in ("plus", "minus"): _make(n)\n',
  // What its documentation does with a box is what the reader will want to do with one.
  "tiny/box.py": `"""Boxes.

    >>> from tiny import box as b
    >>> x = b.Box()
    >>> x.turn().turn().tie()
    >>> b.wrap(x)
"""
from typing import Any, Callable
def loose(f: Callable) -> Callable[..., Any]:
    return f
class Box:
    def _seal(self): ...
    def empty(self): ...
    def fill(self): ...
    def tie(self): ...
    def turn(self): return self
    def zip(self): ...
def pack(x): ...
@loose
def shut(x, hard: bool = False, *, why=None):
    """Shuts it.

    :param hard: whether with force
    """
def wrap(x): ...
`,
  "tiny/nn/modules.py":
    'class Linear:\n    r"""Applies an affine linear transformation to the incoming data: :math:`y = xA^T + b`.\n\n    Args:\n        in_features: size of each input sample\n        bias: If set to ``False``, the layer will not learn a bias. Default: ``True``\n\n    Shape:\n        - Input: :math:`(*, H)`\n    """\n    def __init__(self, in_features: int, out_features: int, bias: bool = True, device=None): ...\n    def forward(self, x): ...\n',
};
const envs = scratch("ocsr-envs");
const has = (tool: string) => {
  try {
    execFileSync("sh", ["-c", `command -v ${tool}`], { stdio: "ignore" });
    return true;
  } catch {
    return false;
  }
};
let d: Desk;
let here: Space;
before(async () => {
  if (!has("python3")) return;
  execFileSync("python3", ["-m", "venv", "--without-pip", join(envs, "mine")]);
  const site = execFileSync(join(envs, "mine/bin/python"), ["-c", "import site; print(site.getsitepackages()[0])"]);
  put(String(site).trim(), TINY);
  d = await startDesk({ env: { OCSR_PYTHONS: envs } });
  here = await space("Python");
});
after(() => d?.stop());
const space = async (name: string): Promise<Space> => {
  const { id } = (await d.api("POST", "/workspaces", { name })).data;
  return { id, dir: (await d.api("GET", "/workspaces/" + id)).data.dir };
};
const python = (path: string, text: string, at = here) => speak(d, at, "basedpyright", path, "python", text);

test("Pythons made with conda and the like are found, the newest first, and none is started for that", () => {
  const dir = scratch("ocsr-pythons");
  const make = (name: string, files: Record<string, string>) => {
    put(join(dir, name), files);
    mkdirSync(join(dir, name, "bin"), { recursive: true });
    symlinkSync("/bin/false", join(dir, name, "bin/python"));
  };
  make("ml", { "conda-meta/python-3.12.16-h1_0_cpython.json": "{}" });
  make("new", { "pyvenv.cfg": "home = /usr/bin\nversion_info = 3.14.1\n" });
  make("old", { "pyvenv.cfg": "version = 3.8.10\n" });
  put(dir, { "notes/readme.txt": "not one" });
  process.env.OCSR_PYTHONS = dir;
  try {
    assert.deepEqual(
      environments().map((e) => [e.name, e.version]),
      [
        ["new", "3.14.1"],
        ["ml", "3.12.16"],
      ],
    );
  } finally {
    delete process.env.OCSR_PYTHONS;
  }
});
test("the first names of what a program imports", () => {
  assert.deepEqual(
    imports("import os, numpy as np\nfrom torch.nn import functional as F\n  import a.b\nfrom . import x\n"),
    ["os", "numpy", "torch", "a"],
  );
});

test("a file that only defines functions is known as one, with what each of them needs", () => {
  const brief = (text: string) => onlyDefines(text).map((f) => `${f.gives ? "=" : ""}${f.name}(${f.needs.join(", ")})`);
  assert.deepEqual(
    brief(
      `"""Says for i in x: print(i)."""
from collections import Counter
import numpy as np

LIMIT: int = 5
TABLE = {
    "a": 1,
}

def _key(word: str = "x"):
    # return word
    pass


@cache
def top(s: str, k: int = 3, *, by, ways: dict[str, int] = {"a, b": 1}, **more) -> list[list]:
    """Gives them.

return this
"""
    return [s, k]

def two(a: tuple[int, int], b, /,
        *rest) -> None:
    print(a, b)
`,
    ),
    ["_key()", "=top(s, by=)", "two(a, b)"],
  );
  // As soon as it does anything, there is something to see, or a reason why not.
  for (const does of [
    "print(f(1))",
    'if __name__ == "__main__":\n    f(1)',
    "y = f(1)",
    "for x in y:\n    pass",
    "f(1)",
  ])
    assert.deepEqual(brief(`def f(x):\n    return x\n\n\n${does}\n`), [], does);
  assert.deepEqual(brief("x = 1\n"), []);
  assert.deepEqual(brief(""), []);
});
test("where one is in a text: in a string, or in a call", () => {
  const q = (text: string) =>
    quoted(text, { line: text.split("\n").length - 1, character: text.split("\n").at(-1)!.length });
  for (const [text, is] of [
    ['x = "np.', true],
    ["# np.", true],
    ['x = "a" + np.', false],
    ['x = "\\" np.', true],
    ['"""\nnp.', true],
    ['"""\na"""\nnp.', false],
    ['f"{np.', false],
    ['f"{{np.', true],
    ["it = 'a\nnp.", false],
  ] as const)
    assert.equal(q(text), is, text);
  const c = (text: string) => {
    const lines = text.split("\n");
    const at = called(text, { line: lines.length - 1, character: lines.at(-1)!.length });
    return at && /^\w+/.exec(lines[at.line].slice(at.character))![0];
  };
  assert.equal(c("nn.Linear(3, "), "Linear");
  assert.equal(c("f(a, g(b), "), "f");
  assert.equal(c("f(\n    [1, 2],\n    '(', "), "f");
  assert.equal(c("x = (1, "), undefined);
});
test("a call as one reads it", () => {
  assert.equal(plain("x: Unknown | None = None, y: int"), "x=None, y: int");
  assert.equal(plain("def f(a: Unknown) -> Unknown"), "def f(a)");
  assert.equal(plain("def f(a: T@f, b: Unknown = 1) -> (list[T@f] | Unknown)"), "def f(a: T, b=1)");
  assert.equal(
    plain("def f(g: ((...) -> Unknown) | None = None) -> NDArray[Never]"),
    "def f(g: Callable | None = None) -> NDArray",
  );
  assert.equal(plain("def f(\n    a: int = 1,\n    b = 2\n) -> _"), "def f(\n    a: int = 1,\n    b=2\n)");
  assert.equal(spread("f(a, b)"), "def f(a, b)");
  assert.equal(
    spread("linspace(start, stop, num=50, endpoint=True, retstep=False, dtype=(1, 2), sep=',')"),
    "def linspace(\n    start,\n    stop,\n    num=50,\n    endpoint=True,\n    retstep=False,\n    dtype=(1, 2),\n    sep=','\n)",
  );
});

test("the line that brings a name goes where one would write it", () => {
  const with_ = (o: Parameters<typeof bring>[0], text: string, cell?: [number, number]) => {
    const lines = text.split("\n");
    for (const e of bring(o, text, cell).toReversed()) {
      const { line, character } = e.range.start;
      const all = lines.join("\n").split("\n");
      all[line] = all[line].slice(0, character) + e.newText + all[line].slice(character);
      lines.splice(0, lines.length, ...all.join("\n").split("\n"));
    }
    return lines.join("\n");
  };
  const loader = { name: "DataLoader", module: "torch.utils.data", kind: "c" } as const;
  const np = { name: "np", module: "", kind: "m", as: "numpy" } as const;
  assert.equal(line(np), "import numpy as np");
  assert.equal(with_(np, "x = 1\n"), "import numpy as np\n\nx = 1\n");
  assert.equal(with_(np, "def f():\n    pass\n"), "import numpy as np\n\n\ndef f():\n    pass\n");
  assert.equal(with_(np, '"""About."""\n\nx = 1\n'), '"""About."""\nimport numpy as np\n\nx = 1\n');
  assert.equal(with_(np, "import os\nfrom a import (\n    b,\n)\n\nx = 1\n"), "import os\nfrom a import (\n    b,\n)\nimport numpy as np\n\nx = 1\n"); // prettier-ignore
  assert.equal(
    with_(loader, "from torch.utils.data import Dataset\n"),
    "from torch.utils.data import Dataset, DataLoader\n",
  );
  assert.equal(with_(loader, "from torch.utils.data import (\n    Dataset\n)\n"), "from torch.utils.data import (\n    Dataset,\n    DataLoader,\n)\n"); // prettier-ignore
  // In a notebook what another cell brings may not have been run.
  assert.equal(
    with_(np, "# %%\nimport os\n# %%\nx = 1\n", [3, 4]),
    "# %%\nimport os\n# %%\nimport numpy as np\nx = 1\n",
  );
  assert.deepEqual(
    [...bound("import numpy as np, os.path\nfrom torch import (nn,  # layers\n    optim as o)\n")],
    [
      ["np", "numpy"],
      ["os", "os"],
      ["nn", "torch.nn"],
      ["o", "torch.optim"],
    ],
  );
});
test("what people use most comes first, by what a thing is", () => {
  assert.equal(popular("torch", []).get("tensor"), 0);
  assert.equal(popular("some.module", []).size, 0);
  const first = (...names: string[]) => names.toSorted((a, b) => (popular(undefined, names).get(a) ?? 99) - (popular(undefined, names).get(b) ?? 99))[0]; // prettier-ignore
  assert.equal(first("map2_", "unsqueeze", "shape", "mean"), "shape");
  assert.equal(first("abs", "iterrows", "head", "shape"), "head");
  assert.equal(first("casefold", "capitalize", "split"), "split");
  const members = ["append", "forward", "load_state_dict", "parameters", "zzz"];
  assert.deepEqual(
    usualFirst(members, (m) => m),
    ["forward", "parameters", "load_state_dict", "append", "zzz"],
  );
});

test("a package that nobody has put in order here is in the order in which its own documentation uses it", async (t) => {
  if (!d) return t.skip("no python3");
  const s = await python("boxes.py", "import tiny\nfrom tiny import box\n\nx = box.Box()\nx.\nbox.\nbox.shut(x, \n");
  if (!s) return t.skip("basedpyright is not here yet");
  const sorted = async (line: number, character: number) =>
    (await s.ask("completion", line, character)).items
      .toSorted((a: any, b: any) => (a.sortText < b.sortText ? -1 : 1))
      .map((i: any) => i.label);
  for (let i = 0; i < 40 && !(await sorted(5, 4)).includes("wrap"); i++) await new Promise((r) => setTimeout(r, 200));
  const own = (await sorted(4, 2)).filter((l: string) => !l.startsWith("__"));
  assert.deepEqual(own, ["turn", "tie", "empty", "fill", "zip", "_seal"]);
  assert.deepEqual((await sorted(5, 4)).slice(0, 2), ["Box", "wrap"]);
  // The decorator lets the server see nothing but (*args, **kwargs).
  const said = (await s.ask("hover", 6, 5)).contents.value;
  assert.match(said, /def shut\(x, hard: bool = False, \*, why=None\) -> Any/);
  assert.match(said, /`hard`: whether with force/);
  const help = await s.ask("signatureHelp", 6, 12, { context: { triggerKind: 1, isRetrigger: false } });
  assert.match(help.signatures[0].label, /^\(x, hard: bool = False, \*, why=None\)/);
  assert.equal(help.signatures[0].label.slice(...help.signatures[0].parameters[help.activeParameter].label), "hard: bool = False"); // prettier-ignore
  s.close();
  // To run it for the first time makes a folder in it, and that is no reason to read it again.
  const again = () => {
    const out = scratch("ocsr-names");
    const ask = () => execFileSync(join(envs, "mine/bin/python"), [join(root, "server/modules/lsp/python/names.py"), out]); // prettier-ignore
    const first = JSON.parse(String(ask()).split("\n")[0]);
    execFileSync(join(envs, "mine/bin/python"), ["-c", "import tiny.box"]);
    return [first.new.includes("tiny"), JSON.parse(String(ask()).split("\n")[0]).new];
  };
  assert.deepEqual(again(), [true, []]);
});

test("the desk gets to know the packages before anybody opens a file", async (t) => {
  if (!d) return t.skip("no python3");
  const dir = scratch("ocsr-early");
  execFileSync("python3", ["-m", "venv", "--without-pip", join(dir, "env")]);
  const python = join(dir, "env/bin/python");
  await ahead(["/nowhere/bin/python", python], new AbortController().signal);
  const names = new Names(python);
  const said: string[] = [];
  await names.learn((what) => said.push(what));
  assert.deepEqual([names.has("json"), said], [true, [""]], "nothing is left to be read");
});

test("whoever reads the packages stops with the desk, also when the desk is killed", async () => {
  const dir = scratch("ocsr-readers");
  const many = (i: number) => Array.from({ length: 4000 }, (_, k) => `def f${i}_${k}(x): return x.a${k}`).join("\n");
  for (let i = 0; i < 40; i++) put(dir, { [`site/large${i}/__init__.py`]: many(i) });
  const out = join(dir, "names");
  const readers = () =>
    readdirSync("/proc").filter((p) => {
      try {
        return /^\d+$/.test(p) && readFileSync(`/proc/${p}/cmdline`, "utf8").includes(out);
      } catch {
        return false; // it has just ended
      }
    });
  const p = spawn("python3", [join(root, "server/modules/lsp/python/names.py"), out], {
    cwd: "/",
    env: { ...process.env, PYTHONPATH: join(dir, "site") },
    stdio: ["ignore", "pipe", "ignore"],
  });
  await new Promise<void>((done) => p.stdout.on("data", (l) => /"done"/.test(String(l)) && done()));
  assert.ok(readers().length > 1, "several read at once");
  p.kill("SIGKILL");
  for (let i = 0; i < 100 && readers().length; i++) await new Promise((done) => setTimeout(done, 50));
  const left = readers();
  for (const l of left) process.kill(Number(l), "SIGKILL");
  assert.deepEqual(left, []);
});
test("a package that takes its names from hundreds of files is read where it is asked for", async (t) => {
  if (!d) return t.skip("no python3");
  const site = String(execFileSync(join(envs, "mine/bin/python"), ["-c", "import site; print(site.getsitepackages()[0])"])).trim(); // prettier-ignore
  const lazy = (inside: string) =>
    `from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n${inside}else:\n    import sys\n`;
  put(join(site, "transformers"), {
    "__init__.py":
      '"""Models for everybody."""\n' + lazy("    from .cache import Cache as Cache\n    from .models import *\n"),
    "cache.py": "class Cache: ...\n",
    "models/__init__.py": lazy("    from .bert import *\n    from .auto import *\n"),
    "models/bert/__init__.py": lazy("    from .modeling_bert import *\n"),
    "models/bert/modeling_bert.py":
      '__all__ = ["BertModel"]\nclass BertModel:\n    """Reads both ways."""\n    def pool(self) -> int: ...\n',
    "models/auto/__init__.py": lazy("    from .tokenization_auto import *\n"),
    "models/auto/tokenization_auto.py":
      '__all__ = ["AutoTokenizer"]\nclass AutoTokenizer:\n    @classmethod\n    def from_pretrained(cls, pretrained_model_name_or_path, *inputs, **kwargs):\n        return globals()["x"]()\n',
    "tokenization_utils_base.py": "class PreTrainedTokenizerBase:\n    def encode(self, text: str) -> list[int]: ...\n",
  });
  const at = await space("Models");
  await d.api("PUT", "/python/" + at.id, { python: join(envs, "mine/bin/python") }); // this machine may have the real one
  const text =
    "import transformers\nfrom transformers import AutoTokenizer, BertModel, Cache\n\ntok = AutoTokenizer.from_pretrained('x')\ntok.\nBertModel().\nCache()\n";
  const s = await python("a.py", text, at);
  if (!s) return t.skip("basedpyright is not here yet");
  const list = async (line: number, character: number) => labels(await s.ask("completion", line, character));
  for (let i = 0; i < 40 && !(await list(4, 4)).includes("encode"); i++) await new Promise((r) => setTimeout(r, 200));
  assert.ok(
    (await list(4, 4)).includes("encode"),
    "what it gives is known only when it runs, and what all of them have is said",
  );
  assert.ok((await list(5, 12)).includes("pool"));
  assert.match((await s.ask("hover", 5, 2)).contents.value, /Reads both ways/);
  // The names stand in a file of the desk's own. Nobody is led there.
  const [there] = await s.ask("definition", 0, 9);
  assert.match(there.uri, /site-packages\/transformers\/__init__\.py$/);
  assert.match((await s.ask("hover", 0, 9)).contents.value, /Models for everybody/);
  assert.equal((await s.problem((x) => x.code === "reportMissingImports" || x.code === "reportAttributeAccessIssue")) ?? null, null); // prettier-ignore
  s.close();
});

test("what a module makes when it is loaded is there, and what it does not have is a mistake", async (t) => {
  if (!d) return t.skip("no python3");
  const s = await python(
    "made.py",
    "import tiny\nfrom tiny import made\n\nmade.plus(1)\nmade.pluss(1)\nmade.\nmade.minus(2, \n",
  );
  if (!s) return t.skip("basedpyright is not here yet");
  const wrong = await s.problem((x) => /pluss/.test(x.message));
  assert.equal(wrong?.range.start.line, 4);
  assert.equal(
    ((await Promise.race([s.problems(), 0])) as any[]).some((x) => /"plus"/.test(x.message)),
    false,
  );
  let l: string[] = [];
  for (let i = 0; i < 40 && !l.includes("minus"); i++) {
    l = labels(await s.ask("completion", 5, 5));
    await new Promise((r) => setTimeout(r, 100));
  }
  assert.ok(l.includes("plus") && l.includes("minus"), l.join());
  assert.match((await s.ask("hover", 3, 6)).contents.value, /def plus\(x, y=1\)[\s\S]*Says plus\./);
  const help = await s.ask("signatureHelp", 6, 14, { context: { triggerKind: 1, isRetrigger: false } });
  assert.deepEqual([help?.signatures[0].label, help?.activeParameter], ["(x, y=1)", 1]);
  s.close();
});

test("beside the lines stand values, not what a name is all along", () => {
  const lines = ["import torch", "x = torch.ones(2, 2)", "def f(): ...", "y = f(x)"];
  const m: any = { getLineCount: () => lines.length, getLineContent: (n: number) => lines[n - 1] };
  const values = new Map([
    ["torch", "<module 'torch' from '/somewhere/torch/__init__.py'>"],
    ["f", "<function f at 0x7f00>"],
    ["x", "tensor([[1., 1.],\n        [1., 1.]])"],
  ]);
  assert.deepEqual(
    atEnds(m, 1, 4, values).map((x) => [x.line, x.after]),
    [[4, "x = tensor([[1., 1.], [1., 1.]])"]],
  );
});

test("one's own names come before those of a library", () => {
  const text = `class Net(nn.Module):
    size: int = 3
    def __init__(self, n):
        self.hidden = nn.Linear(4, n)
        self.out: nn.Module = nn.Linear(n, 3)
        self.a, self.b = 1, 2
        if self.a == 2: pass
        x = self.other
    async def mix(self, x): ...
def outside(x): ...
`;
  assert.deepEqual([...ownNames(text).keys()], ["size", "hidden", "out", "a", "b", "mix"]);
});

test("what a library says of itself, set as it was meant", () => {
  const google = markdown(
    "Applies a softmax: :math:`\\text{Softmax}(x_i)`.\n\n.. math::\n    \\frac{a}{b}\n\nArgs:\n    input (Tensor): the input\n    dim (int): A dimension along which\n        it is computed.\n\nReturns:\n    a Tensor\n\nExample::\n\n    >>> f(1)\n",
  );
  assert.match(google, new RegExp(`${MATH}[^\\n]*Softmax`));
  assert.match(google, new RegExp(`${DISPLAY}[^\\n]*frac`));
  assert.match(
    google,
    /#### Parameters\n\n- `input` \*Tensor\*: the input\n- `dim` \*int\*: A dimension along which\n? *it is computed\./,
  );
  assert.match(google, /#### Returns\n/);
  assert.match(google, /```python\n>>> f\(1\)\n```/);
  const numpy = markdown(
    "Return evenly spaced numbers.\n\nParameters\n----------\nstart : array_like\n    Where it starts.\nnum : int, optional\n    How many.\n",
  );
  const { first, params } = parts(numpy);
  assert.equal(first, "Return evenly spaced numbers.");
  assert.equal(params.get("num"), "How many.");
  assert.equal(marked("plain words"), "plain words");
  // matplotlib writes in its own way: links with a dot in front, what may be left out in stars, tables, and a property on each line.
  const plot = markdown(
    "Plot *[x]*, *y* groups::\n\n    >>> plot(y)\n\nReturns\n-------\nlist of `.Line2D`\n    A list of lines.\n\nNotes\n-----\nSee `~.axes.Axes.plot` and `.axes.Axes.bar`.\n\n=============   ===============\ncharacter       description\n=============   ===============\n``'.'``         point marker\n``'|'``         vline marker\n=============   ===============\n\nProperties:\nalpha: float or None\ncolor or c: color\nlinewidth or lw: float\nzorder: float\n",
  );
  assert.match(plot, /^Plot `\[x\]`, \*y\* groups:\n/);
  assert.match(plot, /- \*list of Line2D\*: A list of lines\./);
  assert.match(plot, /See `plot` and `Axes\.bar`\./);
  assert.match(
    plot,
    /\| character \| description \|\n\| --- \| --- \|\n\| `'\.'` \| point marker \|\n\| `'\\\|'` \| vline marker \|/,
  );
  assert.match(plot, /Properties:\n\n- `alpha`: float or None\n- `color or c`: color\n/);
  // OpenCV's is made for programs in C++, scipy's modules have a title between two lines, and hypothesis has words that stand for links.
  const cv = markdown(
    "blur(src, k[, dst]) -> dst\n.   @brief Blurs it.\n.   \n.   See #resize and \\f$x^2\\f$.\n.   @code\n.       blur(a, 3);\n.   @endcode\n.   @param src the picture, of\n.   any size.\n.   @param k how much.\n.   @sa  resize\n",
    "blur",
  );
  assert.equal(parts(cv).first, "Blurs it.");
  assert.equal(parts(cv).params.get("src"), "the picture, of any size.");
  assert.match(cv, new RegExp("See `resize` and `" + MATH));
  assert.match(cv, /```cpp\nblur\(a, 3\);\n```/);
  assert.match(cv, /\*\*See also\*\* resize/);
  assert.equal(
    markdown("=====\nStats (:mod:`a.stats`)\n=====\n\nMuch of it."),
    "#### Stats (`a.stats`)\n\nMuch of it.",
  );
  assert.equal(markdown("|@given| says |x| in :doc:`/tutorial/first-steps`."), "`@given` says |x| in first steps.");
  assert.match(
    markdown("Format::\n\n    'b'    # blue markers\n    'or'   # red circles\n"),
    /#### Format\n\n```python\n'b' {4}# blue markers\n'or' {3}# red circles\n```/,
  );
});

test("the editor and Run take the Python that has what a file imports, and the reader can choose one", async (t) => {
  if (!d) return t.skip("no python3");
  const it = await space("Which");
  await d.api("PUT", `/workspaces/${it.id}/file/uses.py`, { text: "import tiny\nprint(tiny.VERSION)\n" });
  const which = async (modules: string, more = "") =>
    (await d.api("GET", `/python/${it.id}?path=uses.py&modules=${modules}${more}`)).data;
  const mine = join(envs, "mine/bin/python");
  assert.equal((await which("tiny")).python, mine);
  assert.equal((await which("tiny")).name, "mine");
  assert.notEqual((await which("json")).python, mine);
  const all = (await which("tiny", "&all=1")).all;
  assert.deepEqual(all.find((k: any) => k.name === "mine").missing, []);
  assert.deepEqual(all.find((k: any) => k.name !== "mine").missing, ["tiny"]);

  assert.equal((await d.api("PUT", `/python/${it.id}`, { python: "/no/such/python" })).status, 404);
  await d.api("PUT", `/python/${it.id}`, { python: mine });
  assert.deepEqual([(await which("json")).python, (await which("json")).chosen], [mine, true]);
  await d.api("PUT", `/python/${it.id}`, {});
  assert.equal((await which("json")).chosen, false);
  assert.notEqual((await which("json")).python, mine);
});

test("an import that is written later finds its Python: names, documentation, parameters and what is missing", async (t) => {
  if (!d) return t.skip("no python3");
  const s = await python("later.py", "x = 1\n");
  if (!s) return t.skip("basedpyright is not here yet");
  s.change("import tiny\nimport tiny.nn as nn\n\nx = tiny.\n");
  // The desk looks for a Python that has it, a moment after it was written.
  let l: string[] = [];
  for (let i = 0; i < 60 && !l.includes("zeros"); i++) {
    l = labels(await s.ask("completion", 3, 9));
    if (!l.includes("zeros")) await new Promise((r) => setTimeout(r, 200));
  }
  assert.ok(l.includes("Tensor") && l.includes("zeros") && l.includes("nn"), l.join());
  assert.ok(!l.includes("math") && !l.includes("os"), "what the library itself needs is not for its readers");

  const text = "import tiny\nimport tiny.nn as nn\n\nx = tiny.zeros(2)\nx.\nlayer = nn.Linear(\n";
  s.change(text);
  const members = (await s.ask("completion", 4, 2)).items;
  const sorted = members.toSorted((a: any, b: any) => (a.sortText < b.sortText ? -1 : 1)).map((i: any) => i.label);
  assert.equal(sorted[0], "shape", sorted.join());

  const lists = (await s.ask("completion", 5, 11)).items;
  const linear = lists.find((i: any) => i.label === "Linear");
  assert.ok(JSON.stringify(linear.data).length < 30, "a name says where it is from only when somebody asks");
  const said = (await s.ask("completionItem/resolve", 5, 11, linear)).documentation.value;
  assert.match(said, /class Linear\(/);
  assert.match(said, new RegExp(`Applies an affine linear transformation to the incoming data: \`${MATH}`));
  assert.match(said, /`in_features`: size of each input sample/);

  const hover = (await s.ask("hover", 5, 13)).contents.value;
  assert.match(hover, /device=None/);
  assert.doesNotMatch(hover, /Unknown|:math:|[^`]``[^`]/);
  assert.match(hover, /#### Shape/);

  const help = await s.ask("signatureHelp", 5, 18, { context: { triggerKind: 1, isRetrigger: false } });
  const [sig] = help.signatures;
  const first = sig.parameters[0];
  assert.equal(sig.label.slice(...first.label), "in_features: int");
  assert.equal(first.documentation.value, "size of each input sample");
  const last = sig.parameters.at(-1);
  assert.equal(sig.label.slice(...last.label), "device=None");
  s.close();
});

test("a text that gets shorter while the desk looks for a module is still answered", async (t) => {
  if (!d) return t.skip("no python3");
  const s = await python("shorter.py", "x = 1\n".repeat(20) + "def (\n");
  if (!s) return t.skip("basedpyright is not here yet");
  assert.ok(await s.problems());
  // What was wrong in the last line is still there to be told when the search is over, and the line is gone.
  s.change("import nowhere_to_be_found\ncount_all = 1\ncou\n");
  await new Promise((r) => setTimeout(r, 900));
  assert.ok(labels(await s.ask("completion", 2, 3)).includes("count_all"));
  s.close();
});

test("while an import is written: only what can stand there, the usual first", async (t) => {
  if (!d) return t.skip("no python3");
  const s = await python("writes.py", "import tiny\n");
  if (!s) return t.skip("basedpyright is not here yet");
  const list = async (line: string) => {
    s.change("import tiny\n" + line);
    const items: any[] = (await s.ask("completion", 1, line.length)).items;
    return items.toSorted((a, b) => (a.sortText < b.sortText ? -1 : 1)).map((i) => i.label);
  };
  let all: string[] = [];
  for (let i = 0; i < 60 && !(all.includes("tiny") && all.includes("math")); i++) {
    all = await list("import ");
    await new Promise((r) => setTimeout(r, 100));
  }
  assert.ok(
    ["tiny", "math", "sys", "json"].every((m) => all.includes(m)),
    all.slice(0, 40).join(),
  );
  assert.ok(all.indexOf("random") < all.indexOf("tiny"), "what everyone uses is above");
  assert.deepEqual(await list("import tiny."), ["box", "made", "nn", "tensor"]);
  assert.deepEqual((await list("from os import pat")).filter((l) => l === "path").length, 1);
  assert.deepEqual(await list("import numpy as "), ["np"]);
  assert.deepEqual(await list("import tiny as "), []);
  s.close();
});

test("a name that is not imported yet comes with its import, in the list and as a fix, also into the right cell", async (t) => {
  if (!d) return t.skip("no python3");
  const text = "import tiny\n\nlayer = Linea\nother = Linear(1, 2)\n";
  const s = await python("brings.py", text);
  if (!s) return t.skip("basedpyright is not here yet");
  const wrong = await s.problem((x) => /Linear/.test(x.message));
  assert.ok(wrong, "the name is not known");
  let one: any;
  for (let i = 0; i < 60 && !one; i++) {
    one = (await s.ask("completion", 2, 13)).items.find((x: any) => x.label === "Linear");
    if (!one) await new Promise((r) => setTimeout(r, 200));
  }
  assert.deepEqual(one.additionalTextEdits, [
    {
      range: { start: { line: 1, character: 0 }, end: { line: 1, character: 0 } },
      newText: "from tiny.nn import Linear\n",
    },
  ]);
  const fixes = await s.ask("codeAction", 3, 8, { range: wrong.range, context: { diagnostics: [wrong] } });
  assert.equal(fixes[0].title, 'Add "from tiny.nn import Linear"');
  s.close();

  const cells = "# %%\nimport tiny\n# %%\nLinea\n";
  const n = (await python("brings_cells.py", cells))!;
  const it = (await n.ask("completion", 3, 5)).items.find((x: any) => x.label === "Linear");
  assert.deepEqual(it.additionalTextEdits[0].range.start, { line: 3, character: 0 });
  n.close();
});

test("one key puts the imports in order: what is missing comes, what nobody uses goes, in cells too", async (t) => {
  if (!d) return t.skip("no python3");
  const change = (text: string, edits: any[]) => {
    const all = text.split("\n");
    const at = (p: { line: number; character: number }) =>
      all.slice(0, p.line).join("\n").length + (p.line ? 1 : 0) + p.character;
    for (const e of edits.toReversed())
      text = text.slice(0, at(e.range.start)) + e.newText + text.slice(at(e.range.end));
    return text;
  };
  for (const [a, b] of [
    ["a\nb\nc", "a\nc"],
    ["a", "x\na"],
    ["a\n", "a\nb"],
    ["a", "a\nb\nc"],
    ["a\nb", "a"],
    ["", "a\n"],
    ["a\nb\nc\nd", "x\nb\nc\ny\nz"],
  ])
    assert.equal(change(a, changes(a, b)), b, JSON.stringify([a, b]));

  const text =
    "import sys\nimport tiny\nimport os\n\nprint(os.name, tiny.zeros(2))\nlayer = Linear(1, 2)\nprint(softmax(layer, dim=1))\n";
  const s = await python("order.py", text);
  if (!s) return t.skip("basedpyright is not here yet");
  const wrong = await s.problem((x) => /"Linear" is not defined/.test(x.message));
  const fixes = await s.ask("codeAction", 5, 8, { range: wrong.range, context: { diagnostics: [wrong] } });
  const all = fixes.find((f: any) => f.title === "Add all 2 missing imports");
  assert.match(change(text, Object.values<any>(all.edit.changes)[0]), /^from tiny\.nn import Linear$/m);
  const r = await s.ask("ocsr/imports", 0, 0);
  assert.equal(
    change(text, r.edits),
    "import os\n\nimport tiny\nfrom tiny.nn import Linear\nfrom tiny.nn.functional import softmax\n\nprint(os.name, tiny.zeros(2))\nlayer = Linear(1, 2)\nprint(softmax(layer, dim=1))\n",
  );
  assert.equal(r.said, "Added Linear and softmax, removed sys");
  s.close();

  const cells =
    "# %%\nimport sys\nimport tiny\n# %%\n%time tiny.zeros(3)\nlayer = Linear(1, 2)\n# %% [markdown]\n# import nothing\n";
  const n = (await python("order_cells.py", cells))!;
  await n.problem((x) => /"Linear" is not defined/.test(x.message));
  const c = await n.ask("ocsr/imports", 0, 0);
  assert.equal(
    change(cells, c.edits),
    "# %%\nimport tiny\n# %%\n%time tiny.zeros(3)\nfrom tiny.nn import Linear\nlayer = Linear(1, 2)\n# %% [markdown]\n# import nothing\n",
  );
  n.close();
});

test("a module that is not here is said in plain words, with the way to get it", async (t) => {
  if (!d) return t.skip("no python3");
  const s = await python(
    "missing.py",
    "import tiny\nimport tinny\nimport tiny.nn.functionel\nimport zzz_nothing\nfrom .beside import x\ntry:\n    import triton\nexcept ImportError:\n    triton = None\nimport helper\n",
  );
  if (!s) return t.skip("basedpyright is not here yet");
  put(here.dir, { "helper.py": "" });
  const said = async (line: number) => {
    const p = await s.problem((x) => x.range.start.line === line && /installed|module|There is no/.test(x.message));
    return p && [p.message, p.severity, (p.fixes ?? []).map((f: any) => f.title).join()];
  };
  assert.deepEqual(await said(1), ["tinny is not installed here. Did you mean tiny?", 1, "Change to tiny"]);
  assert.deepEqual(await said(2), [
    "tiny.nn has no module functionel. Did you mean functional?",
    1,
    "Change to functional",
  ]);
  assert.deepEqual(await said(3), [
    "zzz_nothing is not installed here, and the desk knows no package of that name.",
    1,
    "Write the command that installs zzz_nothing",
  ]);
  assert.deepEqual(await said(4), ["There is no beside.py beside this file.", 1, ""]);
  assert.deepEqual(
    await said(6),
    ["triton is not installed here.", 2, "Install triton"],
    "the program has a way without it",
  );
  s.close();
});

test("what a network returns is known, though torch does not say it; and a wrong call is one", async (t) => {
  if (!d) return t.skip("no python3");
  // As torch has it, made small: the lines that the desk says better, among others that keep their numbers.
  const dir = scratch("ocsr-lent");
  put(dir, {
    "torch/nn/modules/module.py":
      'from collections.abc import Callable, Iterator\nfrom typing import Any, Union, TypeVar, overload\nfrom torch import Tensor\nclass Module:\n    forward: Callable[..., Any]\n    def _wrapped_call_impl(self, *args, **kwargs): ...\n    __call__: Callable[..., Any] = _wrapped_call_impl\n    def __getattr__(self, name: str) -> Union[Tensor, "Module"]: ...\n',
    "torch/nn/modules/container.py":
      "from collections.abc import Iterator\nfrom .module import Module\nclass Sequential(Module):\n    def __iter__(self) -> Iterator[Module]: ...\n    def forward(self, input):\n        return input\n",
  });
  const files = lent(["torch", "numpy"], ["/nowhere", dir]);
  assert.deepEqual(
    [...files.keys()].map((f) => f.slice(dir.length)),
    ["/torch/nn/modules/module.py", "/torch/nn/modules/container.py"],
    "a file that this version does not have is left out",
  );
  for (const [f, text] of files) {
    const before = readFileSync(f, "utf8").split("\n");
    const now = text.split("\n");
    assert.ok(now.length > before.length);
    before
      .slice(0, -1)
      .forEach((l, i) => assert.equal(now[i].slice(0, 12), l.slice(0, 12), "every line keeps its number"));
  }
  assert.equal(lent(["numpy"], [dir]).size, 0);
  assert.equal(clear("out: torch._tensor.Tensor | torch.nn.modules.module._lent.Tensor"), "out: Tensor");
  assert.equal(clear("a torch._tensor.Tensor"), "a torch._tensor.Tensor", "nothing else is touched");

  // And with the real one, where it is installed.
  const s = await python(
    "far/net.py", // the others here want what only the small one has: each file has the Python that it needs
    "import torch\nfrom torch import nn\nfrom torch.utils.data import DataLoader, TensorDataset\n\nclass Net(nn.Module):\n    def __init__(self):\n        super().__init__()\n        self.a = nn.Linear(4, 2)\n        self.more = nn.ModuleList([nn.Linear(2, 2)])\n    def forward(self, x):\n        x = self.a(x)\n        for l in self.more:\n            x = l(x)\n        return x\n\nx = torch.randn(3, 4)\nnet = Net()\nout = net(x)\nfor a, b in DataLoader(TensorDataset(x, x)):\n    a.shape\nnet(x, 3)\n",
  );
  if (!s) return t.skip("basedpyright is not here yet");
  const { missing } = (await d.api("GET", `/python/${here.id}?path=net.py&modules=torch`)).data;
  if (missing.length) return t.skip("no torch here");
  const hover = async (line: number, character: number) =>
    (await s.ask("hover", line, character))?.contents?.value ?? "";
  let said = "";
  for (let i = 0; i < 40 && !/Tensor/.test(said); i++) {
    said = await hover(17, 1);
    await new Promise((r) => setTimeout(r, 100));
  }
  assert.match(said, /out: Tensor/, "without a word about types in the program");
  assert.match(await hover(18, 4), /a: Tensor/);
  const wrong = await s.problem((x) => x.range.start.line === 20);
  assert.match(wrong.message, /Expected 1 positional argument/);
  assert.equal(
    (await s.problems())!.filter((x: any) => x.severity < 3).length,
    1,
    "and nothing else is said to be wrong",
  );
  // What a network takes when it is called is what its `forward` takes.
  const help = await s.ask("signatureHelp", 20, 7, { context: { triggerKind: 1, isRetrigger: false } });
  assert.match(help?.signatures[0].label ?? "", /^\(x\) -> Tensor/);
  // Whoever goes there reads the library's own file.
  const [there] = await s.ask("definition", 4, 14);
  assert.match(there.uri, /torch\/nn\/modules\/module\.py$/);
  s.close();
});

test("in the browser: what is typed before the server is ready is answered, and a formula is a formula", async (t) => {
  if (!d) return t.skip("no python3");
  const it = await space("Window");
  await d.api("PUT", `/workspaces/${it.id}/file/net.py`, {
    text: "import tiny\nimport tiny.nn as nn\n\nnn.Linear(1, 2)\n",
  });
  await d.api("PATCH", "/workspaces/" + it.id, { view: "code", ide: { tabs: ["net.py"], active: "net.py" } });
  const a = await openApp(d, { width: 1536, height: 864 });
  try {
    const p = a.page;
    await a.go("/w/" + it.id);
    await p.locator(".view-line").first().click();
    await p.keyboard.press("Control+End");
    await p.keyboard.type("nn.Li");
    const list = p.locator(".suggest-widget.visible");
    await list.getByText("Linear").first().waitFor({ timeout: 30_000 });
    // What it is stands beside the list, without a key for it.
    const beside = p.locator(".suggest-details-container .suggest-details");
    await beside.getByText("Applies an affine linear").waitFor();
    await beside.locator(".formula .katex").first().waitFor();
    assert.doesNotMatch(await beside.innerText(), /:math:/);
    // Closed once, it stays closed.
    await p.keyboard.press("Control+Space");
    await beside.waitFor({ state: "hidden" });
    await p.keyboard.press("Escape");
    await p.keyboard.type("n");
    await list.getByText("Linear").first().waitFor();
    assert.equal(await beside.isVisible(), false);
    await p.keyboard.press("Escape");

    const status = p.locator("footer[aria-label=Status]");
    await status.getByText(/^Python 3\.\d+ · mine$/).click();
    const menu = p.getByRole("menu").filter({ hasText: "What runs this workspace" });
    await menu.getByRole("menuitemradio", { name: /Whichever has what a file imports/ }).waitFor();
    await menu.getByRole("menuitemradio", { name: /^mine/ }).click();
    await assert.doesNotReject(async () => {
      for (let i = 0; i < 50; i++) {
        if ((await d.api("GET", "/workspaces/" + it.id)).data.python === join(envs, "mine/bin/python")) return;
        await new Promise((r) => setTimeout(r, 100));
      }
      throw new Error("the choice was not kept");
    });
    assert.deepEqual(a.errors, []);
  } finally {
    await a.browser.close();
  }
});
