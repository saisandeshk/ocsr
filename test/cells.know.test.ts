// What a running session tells while somebody writes: what may be looked at and what must not, and that nobody waits for it.
import assert, { deepStrictEqual as same } from "node:assert";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { Win } from "./lib/cells.ts";
import { patience, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let ws = "";
before(async () => {
  d = await startDesk();
  ws = (await d.api("POST", "/workspaces", { name: "Know" })).data.id;
});
after(() => d.stop());
const dir = () => join(d.home, "workspaces", ws);
const open = (path: string) => new Win(d, ws, path).open();
/** A session in which this has run. */
async function session(path: string, ...cells: string[]) {
  const w = await open(path);
  for (const c of await w.run(...cells)) assert.equal(c.phase, "done", c.text);
  await w.until(() => w.session.phase === "idle");
  return w;
}
/** What each row says about its name. */
const rows = (list: unknown[][]) => Object.fromEntries(list.map((r) => [r[0], r[2]]));
const names = (list: unknown[][]) => list.map((r) => r[0]);

// Everything here that can run says so.
const TRAPS = `rang = []
class Trap:
    plain = 3
    def __init__(self): self.inside = [1, 2]
    @property
    def prop(self): rang.append("property")
    def __getattr__(self, n): rang.append("getattr " + n); return 1
    def __repr__(self): rang.append("repr"); return "x"
    def __str__(self): rang.append("str"); return "x"
    def __len__(self): rang.append("len"); return 1
    def __eq__(self, o): rang.append("eq"); return True
    def __hash__(self): rang.append("hash"); return 1
    def __bool__(self): rang.append("bool"); return True
    def __iter__(self): rang.append("iter"); return iter(())
    def __getitem__(self, k): rang.append("item"); return 1
    def __call__(self, a, b=2): rang.append("call")
class Grab:
    def __getattribute__(self, n): rang.append("getattribute " + n); return 1
class Meta(type):
    def __getattribute__(c, n): rang.append("meta " + n); return type.__getattribute__(c, n)
class Odd(metaclass=Meta):
    x = 1
class Keys(dict):
    def __getitem__(self, k): rang.append("keys"); return 1
    def __iter__(self): rang.append("keys"); return iter(())
    def __len__(self): rang.append("keys"); return 0
class Lazy:
    def __get__(self, o, t): rang.append("get"); return 1
class Holder:
    lazy = Lazy()
from collections import defaultdict
def count():
    rang.append("generator")
    yield 1
trap, grab, odd, keys, holder, made, gen = Trap(), Grab(), Odd, Keys(a=1), Holder(), defaultdict(lambda: rang.append("default")), count()
many = {"trap": trap, "in": [trap, grab]}
keyed = {trap: 1}
rang.clear()`;

describe("a session", { concurrency: true }, () => {
  test("asking changes nothing and runs nothing", async () => {
    const w = await session("traps.py", TRAPS);
    const ends = ["", ".prop", ".inside", ".lazy", ".zzz", "[0]", "['a']", "['trap']", "['trap'].prop", ".x", "()"];
    for (const n of ["trap", "grab", "odd", "keys", "holder", "made", "gen", "many", "keyed"])
      for (const e of ends) {
        await w.tell(n + e);
        for (const text of [".", "._", '["', "[", "("]) await w.list(n + e + text);
        await w.ask({ want: "call", of: n + e, arg: 0, mine: [], made: {} });
      }
    await w.list("tr");
    const [a] = await w.run("rang[:], len(made), len(Out), len(In), next(gen)");
    assert.equal(a.text, "([], 0, 0, 3, 1)");
    // Its fields are there all the same, and what it is not known for is not made up.
    same(rows(await w.list("trap.")), { inside: "list of 2", plain: "int 3", prop: "property" });
    same((await w.tell("trap"))?.rows, [["inside", "[1, 2]"]]);
    for (const no of ["trap.prop", "trap.zzz", "grab.x", "holder.lazy", "made['a']"])
      same(await w.tell(no), undefined, no);
    const inside = [
      ["trap", "Trap"],
      ["in", "[Trap, Grab]"],
    ];
    same((await w.tell("many"))?.rows, inside);
    w.close();
  });

  test("keys of dictionaries, also nested, and names that exec has made", async () => {
    const w = await session("keys.py", `d = {"lr": 0.1, "net": {"in": 4}, 3: "x"}\nexec("hidden = 7")`);
    same(rows(await w.list('d["')), { lr: "float 0.1", net: "dict of 1 key" });
    same(rows(await w.list("d['net']['")), { in: "int 4" });
    same(rows(await w.list("d.get('net')['")), { in: "int 4" });
    same(names(await w.list("d.get('")), ["lr", "net"]);
    same(await w.list("d.get('lr', '"), []);
    same((await w.list("d[")).at(-1), ["3", "key", "str 'x'", 1, "3"]);
    same(rows(await w.list("hid")).hidden, "int 7");
    same((await w.tell("d"))?.what, ["dict", "3 keys"]);
    same(await w.list('d["no"]["'), []);
    w.close();
  });

  test("what is made anew above and never ran is not what the session has", async () => {
    const w = await session("anew.py", "a = 1\nd = {'old': 1}\nb = 2");
    same(rows(await w.list("d = {'old': 1}\nd['")), { old: "int 1" });
    same(await w.list("d = {'new': 1}\nd['"), []);
    same(await w.list("def f(d):\n    d['"), []);
    w.close();
  });

  test("functions: what functools.wraps hides, and what is written in C", async () => {
    const w = await session(
      "calls.py",
      `import functools, math
def seen(f):
    @functools.wraps(f)
    def inner(*a, **k): return f(*a, **k)
    return inner
@seen
def mix(size: int, name="x", *, deep=False):
    """Mixes it.

    At length."""
class Net:
    def fit(self, x, lr=1e-3): pass
    def __call__(self, x, twice=False):
        """Runs it."""
net = Net()`,
    );
    const call = async (of: string, arg: number | string) => {
      const c = (await w.ask({ want: "call", of, arg, mine: [], made: {} }))?.call;
      return c && [c.label, c.parts[c.active], c.doc];
    };
    const sign = "mix(size: int, name='x', *, deep=False)";
    same(await call("mix", 1), [sign, "name='x'", "Mixes it."]);
    same(await call("mix", "deep"), [sign, "deep=False", "Mixes it."]);
    same(await call("net.fit", 1), ["fit(x, lr=0.001)", "lr=0.001", ""]);
    same(await call("net", 0), ["net(x, twice=False)", "x", "Runs it."]);
    same((await call("math.atan2", 1))?.slice(0, 2), ["atan2(y, x, /)", "x"]);
    same(await w.tell("mix"), { what: ["function"], name: "mix", sign, doc: "Mixes it.", rest: true });
    same(names((await w.list("mix(")).slice(0, 3)), ["size=", "name=", "deep="]);
    w.close();
  });

  test("tables: their columns wherever one may be named", async (t) => {
    const w = await open("tables.py");
    const [a] = await w.run(
      `import pandas as pd, numpy as np
df = pd.DataFrame({'age': [1, 2], 'height m': [1.5, None], 'sex': ['f', 'm']}, index=['a', 'b'])
x = np.arange(12.).reshape(3, 4)`,
    );
    if (a.phase === "failed") return t.skip(a.text);
    await w.until(() => w.session.phase === "idle");
    for (const text of [
      'df["',
      "df[df.age > 1]['",
      "df[['age', '",
      'df.loc[:, "',
      'df.groupby("',
      'df.sort_values(by=["',
      'df.rename(columns={"',
      'sns.lineplot(data=df, x="',
    ])
      same(names(await w.list(text)), ["age", "height m", "sex"], text);
    // A name with a space cannot stand behind a point.
    same(names((await w.list("df.")).filter((r) => r[1] === "column")), ["age", "sex"]);
    same(names(await w.list('df.loc["')), ["a", "b"]);
    await w.run(
      `wide = pd.DataFrame(np.zeros((1, 3000)), columns=[f"c {i}" for i in range(3000)])
two = pd.DataFrame([[1, 2.5, 3]], columns=pd.MultiIndex.from_tuples([("p", "x"), ("p", "y"), ("q", "x")]))`,
    );
    await w.until(() => w.session.phase === "idle");
    same(names(await w.list('wide["c 299')).length, 11);
    same(rows(await w.list('two["')), { p: "2 columns", q: "1 column" });
    same(rows(await w.list('two["p"]["')), { x: "int64 column", y: "float64 column" });
    const { what, table } = (await w.tell("df"))!;
    same(what, ["DataFrame", "2 rows × 3 columns"]);
    same([table!.index, table!.rows[1]], [["a", "b"], ["2", "nan", "m"]]); // prettier-ignore
    // Numbers of a column have as many digits behind the point, and none is written as 2.688e+04.
    await w.run("costs = pd.DataFrame({'charge': [26880.0, 9714.25]})");
    await w.until(() => w.session.phase === "idle");
    same((await w.tell("costs"))!.table!.rows, [["26880.00"], ["9714.25"]]);
    same((await w.tell("df['height m']"))?.what, ["Series", "float64", "2 values", "1 missing", "1.5 to 1.5"]);
    const { what: about, value } = (await w.tell("x"))!;
    same(about, ["ndarray", "float64", "(3, 4)", "0 to 11"]);
    assert.equal(value, "[[0, 1,  2,  3],\n [4, 5,  6,  7],\n [8, 9, 10, 11]]");
    w.close();
  });

  test("names of files, from the folder the session stands in", async () => {
    mkdirSync(join(dir(), "data/deep"), { recursive: true });
    writeFileSync(join(dir(), "data/train.csv"), "a,b\n1,2\n");
    writeFileSync(join(dir(), "data/.hidden"), "");
    const w = await open("files.py");
    const list = [
      ["deep/", "folder", "folder", 0],
      ["train.csv", "file", "8 bytes", 0],
    ];
    // There is no session yet: the folder of the file counts.
    same((await w.ask({ want: "files", typed: "data/tr" }))?.list, list);
    await w.run("import os\nos.chdir('data')");
    await w.until(() => w.session.phase === "idle");
    same(await w.list('open("'), list);
    same(await w.list('open("../data/'), list);
    same(await w.list('x = "', true), list);
    same(names(await w.list('open(".')), [".hidden"]);
    for (const none of ['print("', 'open("https://a.b/', 'open("nowhere/']) same(await w.list(none), [], none);
    w.close();
  });

  test("nobody waits: not for a cell, not for a slow answer, not for a session that is gone", async () => {
    const w = await session("busy.py", "import time, ctypes\nd = {'a': 1}");
    const other = await open("busy.py");
    same(rows(await other.list("d['")), { a: "int 1" });
    const at = w.start("time.sleep(1)\nd['b'] = 2");
    await w.until(() => w.session.phase === "busy");
    const began = performance.now();
    same([await w.list("d['"), await w.tell("d"), await other.list("d['")], [[], undefined, []]);
    assert(performance.now() - began < 500, "it waited for the cell");
    await w.done(...at);
    await w.until(() => w.session.phase === "idle");
    same(rows(await w.list("d['")), { a: "int 1", b: "int 2" });
    // Something in the background holds Python. Who writes a name does not wait for it, and those who ask after that not at all.
    const hold = async (ms: number) => {
      await w.run(`import threading\nthreading.Timer(0.1, lambda: ctypes.PyDLL(None).usleep(${ms * 1000})).start()`);
      await new Promise((r) => setTimeout(r, 200));
    };
    await hold(900);
    const slow = performance.now();
    same(await w.list("d"), []);
    const first = performance.now() - slow;
    same(await w.list("d['"), []);
    const second = performance.now() - slow - first;
    assert(first > 90 && first < 200 * patience && second < 50 * patience, `it waited ${first} and ${second} ms`);
    await new Promise((r) => setTimeout(r, 1000));
    // A key is known to the session alone: it may come a moment later.
    await hold(300);
    same(rows(await w.list("d['")), { a: "int 1", b: "int 2" });
    w.say({ do: "end" });
    await w.until(() => w.session.phase === "none");
    same([await w.list("d['"), await other.tell("d")], [[], undefined]);
    w.close();
    other.close();
  });

  test("name? is shown to the one who asked, and is no result", async () => {
    const source = "def f(a):\n    'Does it.'\n    return a\n";
    const w = await session("about.py", source + "first_load = last_load = 1");
    const other = await open("about.py");
    const [a] = await w.run("f??");
    same(a.c.outputs, []);
    await w.until(() => w.about);
    const { cell, ...about } = w.about!;
    same(about, { what: ["function"], name: "f", sign: "f(a)", doc: "Does it.", line: 1, source });
    same([cell, other.about], [w.id(0), undefined]);
    await w.run("class Net:\n    size = 1", "class Net:\n    size = 2\n\nx = [1]", "x?");
    await w.until(() => w.about?.name === "x");
    // What a list is needs no words. This one has some.
    same([w.about!.value, w.about!.doc], ["[1]", ""]);
    const net = (await w.ask({ want: "about", of: "Net", name: "Net", source: true, mine: [], made: {} }))!.about!;
    same([net.source, net.line, net.cell], ["class Net:\n    size = 2\n", 1, w.id(3)]);
    await w.run("*_load?");
    await w.until(() => w.about?.names);
    same(w.about, { name: "*_load", what: ["2 names"], names: ["first_load", "last_load"] });
    const [b] = await w.run("nothing?");
    assert.match(b.wrong[0].text, /^nothing is not known here/);
    w.close();
    other.close();
  });

  test("magics that the session has learned", async () => {
    const w = await session(
      "magics.py",
      `def double(line):
    "Twice as much."
    return 2 * int(line)
get_ipython().register_magic_function(double, "line")`,
    );
    same((await w.ask({ want: "magics" }))?.list, [["double", "line", "Twice as much.", 1]]);
    w.close();
  });

  test("an answer comes at once, however much there is", async () => {
    const w = await session(
      "much.py",
      `big = {f'key {i}': i for i in range(300_000)}
deep = [[[i] * 50] * 50 for i in range(2000)]
text = 'x' * 50_000_000
n = 10 ** 100_000
for i in range(3000): globals()[f'name{i}'] = i`,
    );
    // On a machine that is busy an answer may be too late, and then there is none. It is asked for again.
    const soon = async <T>(ask: () => Promise<T>, has: (a: T) => unknown) => {
      for (let i = 0; ; i++) {
        const a = await ask();
        if (has(a) || i > 20 * patience) return a;
        await new Promise((r) => setTimeout(r, 100));
      }
    };
    for (const n of ["big", "deep", "text", "n"]) assert(await soon(() => w.tell(n), Boolean), n);
    const long = [];
    for (const text of ['big["', 'big["key 29999', "name"])
      long.push(
        await soon(
          () => w.list(text),
          (l) => l.length,
        ),
      );
    same(long.map((l) => l.length), [1000, 11, 1000]); // prettier-ignore
    w.close();
  });
});
