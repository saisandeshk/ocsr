// Cells: the session behind them, over the same socket the window uses.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { Paper } from "../server/modules/cells/paper.ts";
import { Got, wheel, Win } from "./lib/cells.ts";
import { patience, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let ws = "";
before(async () => {
  d = await startDesk();
  ws = (await d.api("POST", "/workspaces", { name: "Cells" })).data.id;
});
after(() => d.stop());
const dir = () => join(d.home, "workspaces", ws);

const win = (path: string, sources?: string[], workspace = ws) => new Win(d, workspace, path).open(sources);

describe("a session", { concurrency: true }, () => {
  test("cells share their names, run in order, and give their last value", async () => {
    const w = await win("a.py");
    const [a, b, c] = await w.run("x = 20\nprint('set')", "x += 1", "x * 2");
    assert.deepEqual([a.text, b.text, c.text], ["set\n", "", "42"]);
    assert.deepEqual([a.c.facts.n, b.c.facts.n, c.c.facts.n], [1, 2, 3]);
    assert(c.c.facts.ms! >= 0 && !c.c.facts.old && c.c.outputs[0].t === "show" && c.c.outputs[0].value);
    await w.until(() => w.session.phase === "idle");
    assert.match(w.session.python!, /^3\.\d+/);
    w.close();
  });

  test("what is printed keeps its order, whoever writes it", async () => {
    const w = await win("order.py");
    const [a] = await w.run(
      "import os, sys\nfor i in range(20):\n    print('python', i)\n    os.write(1, b'raw %d\\n' % i)\n    os.system(f'echo shell {i}')",
    );
    const want = Array.from({ length: 20 }, (_, i) => `python ${i}\nraw ${i}\nshell ${i}\n`).join("");
    assert.equal(a.text, want);
    w.close();
  });

  test("await, asyncio.run and tasks that go on", async () => {
    const w = await win("await.py");
    const [a, b, c, e] = await w.run(
      "import asyncio\nasync def f(x):\n    await asyncio.sleep(0.01)\n    return x\nawait f(1)",
      "asyncio.run(f(2))",
      "asyncio.get_event_loop().run_until_complete(f(3))",
      "t = asyncio.create_task(f(4))\nr = await asyncio.gather(f(5), t)\nr",
    );
    assert.deepEqual([a.text, b.text, c.text, e.text], ["1", "2", "3", "[5, 4]"]);
    w.close();
  });

  test("an error names the lines, also those of functions from other cells, and stops the queue", async () => {
    const w = await win("wrong.py");
    const at = w.start("def half(x):\n    return x / 0", "y = 1\nhalf(y)", "print('never')");
    const [, b] = await w.done(at[0], at[1]);
    assert.equal(b.phase, "failed");
    const [e] = b.wrong;
    assert.deepEqual([e.name, e.text], ["ZeroDivisionError", "division by zero"]);
    assert.deepEqual(
      e.calls.map((c) => [c.cell, c.line, c.own]),
      [
        [w.id(1), 2, true],
        [w.id(0), 2, true],
      ],
    );
    assert.equal(e.calls[1].text!.slice(e.calls[1].from, e.calls[1].to), "x / 0");
    await w.until(() => w.session.phase === "idle");
    assert.equal(w.cell(2)?.facts.phase, undefined);
    w.close();
  });

  test("a package that asks for versions older than this Python gets the newest, and the cell says so", async (t) => {
    const { id } = (await d.api("POST", "/workspaces", { name: "Pins" })).data;
    const { dir } = (await d.api("GET", "/workspaces/" + id)).data;
    execFileSync("python3", ["-m", "venv", "--without-pip", join(dir, ".venv")]);
    const at = join(dir, "shelf");
    wheel(at, "ocsr_book", "1.0", { needs: ["numpy==1.23.5"] });
    wheel(at, "numpy", "1.23.5", { tag: "cp38-cp38-win32" });
    wheel(at, "numpy", "99.0");
    const w = await new Win(d, id, "a.py").open();
    const pip = (what: string) => `%pip install -q --no-index --find-links ./shelf ${what}`;
    const [a] = await w.run(`${pip("ocsr_book==1.0")}\nimport numpy, ocsr_book\nnumpy.version, ocsr_book.version`);
    if (/could not be (fetched|downloaded)/.test(a.text)) return t.skip("uv is not here yet");
    assert.match(
      a.text,
      /^ocsr-book asks for numpy 1\.23\.5, which was never made for Python 3\.\d+\. The newest versions are taken instead\.\n/,
    );
    assert.match(a.text, /\('99\.0', '1\.0'\)$/);
    // Without a version it would be the one of years ago, which asked for nothing.
    wheel(at, "ocsr_old", "0.9");
    wheel(at, "ocsr_old", "2.0", { needs: ["numpy==1.23.5"] });
    const [e] = await w.run(`${pip("ocsr_old")}\nimport ocsr_old\nocsr_old.version`);
    assert.match(e.text, /^ocsr-old asks for numpy 1\.23\.5.*instead\.\n'2\.0'$/);
    // Of many packages, those that were asked for are named.
    const many = Array.from({ length: 12 }, (_, i) => `ocsr_part${i}`);
    for (const name of many) wheel(at, name, "1.0");
    wheel(at, "ocsr_whole", "3.1", { needs: many });
    const [f] = await w.run(pip("ocsr_whole").replace(" -q", ""));
    const bare = (s: string) => s.replace(/\x1b\[[\d;]*m/g, "");
    assert.match(bare(f.text), /\n \+ ocsr-whole==3\.1\n {3}and 12 others\n$/);
    assert.doesNotMatch(f.text, /part3|hardlink/);
    const [g] = await w.run("%pip uninstall ocsr_part0 ocsr_part1");
    assert.match(bare(g.text), /\n - ocsr-part0==1\.0\n - ocsr-part1==1\.0\n$/, "a few are all named");
    // Code that starts pip by itself means the same one, in every way it is done.
    wheel(at, "ocsr_one", "1.0");
    wheel(at, "ocsr_two", "1.0");
    wheel(at, "ocsr_three", "1.0", { needs: ["numpy==1.23.5"] });
    const from = `"--no-index", "--find-links", "./shelf"`;
    const [h] = await w
      .run(
        `import subprocess, sys, os, importlib.util\nsubprocess.check_call([sys.executable, "-m", "pip", "install", "-q", ${from}, "ocsr_one"])\nimport ocsr_one\nocsr_one.version`,
        `r = subprocess.run(["pip", "install", ${from}, "ocsr_three==1.0"], capture_output=True, text=True)\nimport ocsr_three\nr.returncode, "ocsr-three==1.0" in r.stdout + r.stderr`,
        `os.system("pip install -q --no-index --find-links ./shelf ocsr_two && echo fine")\nimport ocsr_two\nocsr_two.version`,
        `subprocess.run([sys.executable, "-c", "print(6 * 7)"], capture_output=True, text=True).stdout`,
      )
      .then((all) => [all.map((x) => x.text.trim())]);
    assert.equal(h[0], "'1.0'");
    assert.match(h[1], /asks for numpy 1\.23\.5[^]*\(0, True\)$/);
    assert.match(h[2], /^fine\n'1\.0'$/);
    assert.equal(h[3], "'42\\n'");
    // Who asks for it themselves hears that there is none.
    const [b] = await w.run(pip("numpy==1.23.5"));
    assert.match(
      b.wrong[0].text,
      /numpy 1\.23\.5 was never made for Python 3\.\d+\. Without a version you get the newest\./,
    );
    const [c] = await w.run(pip("there_is_none"));
    assert.equal(c.phase, "failed");
    w.close();
  });
  test("a missing module says whether the desk can add it", async () => {
    const w = await win("missing.py");
    const [a, b] = [(await w.run("import catboost"))[0], (await w.run("import there_is_no_such_thing"))[0]];
    assert.deepEqual([a.wrong[0].missing, a.wrong[0].offer], ["catboost", true]);
    assert.deepEqual([b.wrong[0].missing, b.wrong[0].offer], ["there_is_no_such_thing", undefined]);
    w.close();
  });

  test("a stop reaches a loop, a sleep, an await and a shell, and the names stay", async () => {
    const w = await win("stop.py");
    await w.run("import time, asyncio, os\nx = 'still here'");
    for (const code of [
      "while True: pass",
      "time.sleep(30)",
      "await asyncio.sleep(30)",
      "!sleep 30",
      "os.system('sleep 30')\ntime.sleep(30)",
      "while True: print('line')",
      "input('?')",
    ]) {
      const [i, j] = w.start(code, "print('waits')");
      await w.until(() => w.cell(i)?.facts.phase === "running" && Date.now() - w.cell(i)!.facts.began! > 60);
      w.say({ do: "stop" });
      const [a] = await w.done(i);
      assert.equal(a.phase, "stopped", code);
      assert(a.c.facts.ms! < 5000 * patience, code);
      await w.until(() => w.session.phase === "idle");
      assert.equal(w.cell(j)?.facts.phase, undefined, code);
      assert.equal((await w.run("x"))[0].text, "'still here'", code);
    }
    w.close();
  });

  test("code that does not listen can be ended for real", async () => {
    const w = await win("deaf.py");
    const [i] = w.start("import signal, time\nsignal.signal(signal.SIGINT, signal.SIG_IGN)\nwhile True: time.sleep(1)");
    await w.until(() => w.cell(i)?.facts.phase === "running" && Date.now() - w.cell(i)!.facts.began! > 200);
    w.say({ do: "stop" });
    await w.until(() => w.session.stopping);
    w.say({ do: "end" });
    const [a] = await w.done(i);
    assert.equal(a.phase, "stopped");
    await w.until(() => w.session.phase === "none");
    const [b] = await w.run("'afresh'");
    assert.deepEqual([b.text, b.c.facts.n], ["'afresh'", 1]);
    w.close();
  });

  test("when Python itself ends, the cell says how, and the next run begins afresh", async () => {
    const w = await win("crash.py");
    const [a] = await w.run("import os\nprint('before', flush=True)\nos._exit(3)");
    assert.match(a.text, /^before\n: The code ended Python itself, with exit code 3\./);
    await w.until(() => w.session.phase === "ended");
    const [b] = await w.run("def f():\n    import ctypes\n    ctypes.string_at(0)\nf()");
    assert.match(b.wrong[0].text, /crashed \(segmentation fault\)/);
    assert.deepEqual(
      b.wrong[0].calls.slice(0, 2).map((c) => [c.cell, c.line]),
      [
        [w.id(1), 4],
        [w.id(1), 3],
      ],
    );
    assert.equal(b.c.outputs.length, 1);
    assert.equal((await w.run("1 + 1"))[0].text, "2");
    w.close();
  });

  test("a program left running keeps printing, and goes when the session goes", async () => {
    const w = await win("child.py");
    const [a] = await w.run(
      "!sleep 1000 & echo $!\nimport subprocess\np = subprocess.Popen(['sleep', '1001'])\nprint(p.pid)",
    );
    const pids = a.text.trim().split(/\s+/).map(Number);
    assert.equal(pids.length, 2, a.text);
    const alive = () => pids.filter((p) => readState(p));
    assert.equal(alive().length, 2);
    w.say({ do: "end" });
    await w.until(() => !alive().length);
    w.close();
  });
  const readState = (pid: number) => {
    try {
      return !/^\d+ \(.*\) Z/.test(readFileSync(`/proc/${pid}/stat`, "utf8"));
    } catch {
      return false;
    }
  };

  test("two files have two sessions", async () => {
    const [a, b] = await Promise.all([win("one.py"), win("two.py")]);
    await Promise.all([a.run("x = 1"), b.run("x = 2")]);
    const [[x], [y]] = await Promise.all([a.run("x"), b.run("x")]);
    assert.deepEqual([x.text, y.text], ["1", "2"]);
    a.close();
    b.close();
  });

  test("a window that comes later sees everything, and what it ran goes on without it", async () => {
    const cells = ["import time\nfor i in range(3):\n    print(i, flush=True)\n    time.sleep(0.15)", "y = 5\ny"];
    const w = await win("later.py", cells);
    w.again(cells.map((source, i) => ({ i, source })));
    await w.until(() => w.cell(0)?.outputs.length);
    w.close();
    await new Promise((r) => setTimeout(r, 200));
    const v = await win("later.py", ["# new", ...cells]);
    const [a, b] = await v.done(1, 2);
    assert.deepEqual([a.text, b.text], ["0\n1\n2\n", "5"]);
    assert.equal(Object.keys(v.same).length, 2);
    v.close();
  });

  test("a deleted cell that comes back brings its results", async () => {
    const w = await win("undo.py", ["1 + 1", "2 + 2"]);
    w.again([
      { i: 0, source: "1 + 1" },
      { i: 1, source: "2 + 2" },
    ]);
    await w.done(0, 1);
    const [a, b] = [w.id(0), w.id(1)];
    w.say({ do: "cells", cells: [{ id: b }] });
    w.say({ do: "cells", cells: [{ id: "again", key: "code\0\x001 + 1" }, { id: b }] });
    await w.until(() => w.same.again);
    assert.equal(w.same.again, a);
    w.close();
  });

  test("progress bars stay one line, and prints between them stand apart", async () => {
    const w = await win("bar.py");
    const [a] = await w.run(
      "import sys\nfor i in range(5):\n    print(f'\\rstep {i}', end='', file=sys.stderr)\n    print('loss', i)\nprint(file=sys.stderr)",
    );
    assert.deepEqual(
      a.c.outputs.map((o) => (o.t === "text" ? [o.err, o.lines] : o)),
      [
        [true, ["step 4"]],
        [undefined, ["loss 0", "loss 1", "loss 2", "loss 3", "loss 4"]],
      ],
    );
    w.close();
  });

  test("endless output keeps its beginning and its end, and nobody waits for it", async () => {
    const w = await win("flood.py");
    const [a] = await w.run("for i in range(300_000): print('line', i)", "'after'");
    const o = a.c.outputs[0];
    assert(o.t === "text");
    assert.equal(o.lines[0], "line 0");
    assert.equal(o.lines.at(-1), "line 299999");
    assert.equal(o.lines.length + o.gap!.lines, 300_000);
    assert.equal(o.lines[o.gap!.at], `line ${o.gap!.at + o.gap!.lines}`);
    assert(o.lines.length < 3000);
    w.close();
  });

  test("display, in place and cleared", async () => {
    const w = await win("display.py");
    const [a, b, c] = await w.run(
      "from IPython.display import display, HTML, clear_output\nh = display(HTML('<b>one</b>'), display_id=True)",
      "h.update(HTML('<b>two</b>'))\nprint('ok')",
      "import time\nfor i in range(4):\n    clear_output(wait=True)\n    print('round', i)\n    time.sleep(0.02)",
    );
    assert.equal(b.text, "ok\n");
    assert.equal(c.text, "round 3\n");
    const first = new Got(w.cell(0)!).c.outputs[0];
    assert(first.t === "show" && first.data["text/html"] === "<b>two</b>");
    assert(a.phase === "done");
    w.close();
  });

  test("magics", async () => {
    const w = await win("magic.py");
    const all = await w.run(
      "name = 'world'\n!echo hello {name} $name; echo oops >&2",
      "files = !printf 'a\\nb'\nfiles",
      "%%bash\nfor i in 1 2; do echo $i; done",
      "%%writefile made/../made.txt\none\ntwo",
      "!cat made.txt",
      "%matplotlib inline\n%load_ext autoreload\n%autoreload 2\n%config InlineBackend.figure_format = 'retina'",
      "%timeit -n 10 -r 2 1 + 1",
      "%%time\nz = 3\nz",
      "%env WHO=me",
      "import os; os.environ['WHO']",
    );
    const t = all.map((g) => g.text);
    assert.equal(t[0], "hello world world\noops\n");
    assert.equal(t[1], "['a', 'b']");
    assert.equal(t[2], "1\n2\n");
    assert.equal(t[4], "one\ntwo\n");
    assert.equal(t[5], "");
    assert.match(t[6], /^[\d.]+ [nµm]?s ± .* each \(2 runs, 10 loops each\)\n$/);
    assert.match(t[7], /^[\d.]+ [nµm]s\n3$/);
    assert.equal(t[9], "'me'");
    const [u] = await w.run("%matplotlb inline");
    assert.deepEqual([u.phase, u.wrong[0].name], ["failed", ""]);
    assert.match(u.wrong[0].text, /^There is no %matplotlb here\./);
    assert.match(
      (await w.run("len?"))[0].c.outputs.map((o) => (o.t === "show" ? o.data["text/markdown"] : "")).join(),
      /number of items/,
    );
    w.close();
  });

  test("what the owner changes in a file of theirs counts with autoreload", async () => {
    writeFileSync(join(dir(), "mine.py"), "def f():\n    return 'old'\nclass C:\n    def g(self): return 'old'\n");
    const w = await win("reload.py");
    const [a] = await w.run("%load_ext autoreload\n%autoreload 2\nfrom mine import f, C\nc = C()\nf() + c.g()");
    assert.equal(a.text, "'oldold'");
    writeFileSync(join(dir(), "mine.py"), "def f():\n    return 'new!'\nclass C:\n    def g(self): return 'new!'\n");
    const [b] = await w.run("f() + c.g() + C().g()");
    assert.equal(b.text, "'new!new!new!'");
    w.close();
  });

  test("input asks, and the answer stands there afterwards", async () => {
    const w = await win("input.py");
    const [i] = w.start("name = input('Name? ')\nimport getpass\nlen(getpass.getpass()) + len(name)");
    await w.until(() => w.cell(i)?.facts.asks);
    assert.deepEqual(w.cell(i)!.facts.asks, { prompt: "Name? ", secret: false });
    w.say({ do: "answer", text: "Ada" });
    await w.until(() => w.cell(i)?.facts.asks?.secret);
    w.say({ do: "answer", text: "four" });
    const [a] = await w.done(i);
    assert.equal(a.text, "Name? Ada\nPassword: ········\n7");
    w.close();
  });

  test("names and tables", async () => {
    const w = await win("names.py");
    await w.run(
      "import numpy as np\na = np.arange(6000).reshape(2, 1000, 3)\ntext = 'x' * 1000\ndef f(): pass\n_hidden = 1",
    );
    w.say({ do: "names", on: true });
    await w.until(() => w.names.length);
    assert.deepEqual(
      w.names.map((n) => [n.name, n.type, n.size, n.table]),
      [
        ["a", "ndarray", "2 × 1,000 × 3", true],
        ["text", "str", "1,000", undefined],
      ],
    );
    const page = async (from: number) => {
      const r = await d.api("GET", `/cells/page/${ws}?path=names.py&of=%3Da&from=${from}&count=2`);
      assert.equal(r.status, 200, JSON.stringify(r.data));
      return r.data;
    };
    const p = await page(1000);
    assert.deepEqual([p.total, p.index, p.rows[1]], [2000, ["1, 0", "1, 1"], ["3003", "3004", "3005"]]);
    const [t] = await w.run("a[0, :2]");
    assert(t.c.outputs[0].t === "show" && t.c.outputs[0].table?.about === "2 × 3");
    w.close();
  });

  test("a figure is a picture twice as fine, with one for the dark", async () => {
    const w = await win("figure.py");
    const [a] = await w.run("import matplotlib.pyplot as plt\nplt.plot([1, 2])\nplt.title('x')", "1");
    assert.equal(a.c.outputs.length, 1);
    const [o] = a.c.outputs;
    assert(o.t === "show" && typeof o.data["image/png"] === "object" && o.dark && o.size![0] > 400 && o.size![0] < 700);
    const r = await fetch(`${d.base}/api/cells/data/${o.dark.ref}`, { headers: { Authorization: "Bearer " + d.key } });
    const b = Buffer.from(await r.arrayBuffer());
    assert.equal(r.headers.get("content-type"), "image/png");
    assert(Math.abs(b.readUInt32BE(16) / 2 - o.size![0]) <= 1);
    w.close();
  });

  test("a session belongs to its file, wherever that goes, and ends with the workspace", async () => {
    mkdirSync(join(dir(), "sub"), { recursive: true });
    writeFileSync(join(dir(), "sub/moves.py"), "# %%\nx = 1\n");
    const w = await win("sub/moves.py");
    const [a] = await w.run("import os\nx = 7\nos.getcwd()");
    assert.match(a.text, /\/sub'$/);
    await d.api("POST", `/workspaces/${ws}/files`, { do: "move", path: "sub", to: "other" });
    const v = await win("other/moves.py");
    assert.equal((await v.run("x"))[0].text, "7");
    w.close();
    v.close();
    const { id } = (await d.api("POST", "/workspaces", { name: "Short" })).data;
    const s = await win("s.py", [], id);
    const [p] = await s.run("import os\nos.getpid()");
    const gone = new Promise((r) => s.ws.once("close", r));
    await d.api("DELETE", `/workspaces/${id}`);
    await gone;
    await s.until(() => !readState(Number(p.text)));
  });
});

describe("paper", () => {
  const lines = (...text: string[]) => {
    const p = new Paper();
    for (const t of text) p.write(t);
    return p.all().lines;
  };
  test("writes over its line, moves up, and keeps colors", () => {
    assert.deepEqual(lines("10%\r20%\r100%\n", "x"), ["100%", "x"]);
    assert.deepEqual(lines("long line\rab\x1b[K"), ["ab"]);
    assert.deepEqual(lines("a\nb\nc\n\x1b[2A\x1b[2KB\x1b[2E", "d"), ["a", "B", "c", "d"]);
    assert.deepEqual(lines("\x1b[1;31mred\x1b[39m bold\x1b[0m\nplain"), [
      "\x1b[1;31mred\x1b[0m\x1b[1m bold\x1b[0m",
      "plain",
    ]);
    assert.deepEqual(lines("\x1b[38;5;2", "00mx\x1b[m"), ["\x1b[38;5;200mx\x1b[0m"]);
    assert.deepEqual(lines("one\ttwo\bO"), ["one     twO"]);
    assert.deepEqual(lines("\x1b]0;title\x07x\x1b(B"), ["x"]);
  });
});
