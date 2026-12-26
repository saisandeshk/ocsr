// What a program prints again and again becomes a curve, whatever it looks like, and what lines of Python made is told with its
// shape. The first half is about reading, the second about real programs in a desk.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { num, scale, smooth, ticks } from "../client/src/features/run/plot.ts";
import { Curves } from "../server/modules/run/curves.ts";
import { changed, charts, counter, named, read, type Before, type Table } from "../shared/curves.ts";
import type { RunState, Shape } from "../shared/types.ts";
import { root, startDesk, type Desk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

/** A program that prints these lines, as pictures. */
function drawn(lines: string[], program = "") {
  const c = new Curves(program, () => {});
  c.push(Buffer.from(lines.join("\r\n") + "\r\n"));
  c.look();
  return { tables: c.tables, charts: charts(c.tables) };
}
const times = <T>(n: number, f: (i: number) => T) => Array.from({ length: n }, (_, i) => f(i));
const says = (l: string) => {
  const r = read(l);
  return r && Object.fromEntries(r.names.map((n, i) => [n || i, r.values[i]]));
};

describe("lines with numbers", () => {
  test("the names stand before their numbers", () => {
    assert.deepEqual(says("step 320 loss 1.4182"), { step: 320, loss: 1.4182 });
    assert.deepEqual(says("Epoch [3/10], Step [100/600], Loss: 0.3521"), { epoch: 3, step: 100, loss: 0.3521 });
    assert.deepEqual(says("{'loss': 2.34, 'learning_rate': 5e-05, 'epoch': 0.1}"), {
      loss: 2.34,
      "learning rate": 5e-5,
      epoch: 0.1,
    });
    assert.deepEqual(says("2026-12-27 01:55:12,345 - INFO - iter 20: train loss 1.2, val loss 2.5, acc 93.2%"), {
      iter: 20,
      "train loss": 1.2,
      "val loss": 2.5,
      acc: 93.2,
    });
    assert.deepEqual(says("\x1b[32mstep 1\x1b[0m the loss is 2"), { step: 1, loss: 2 });
    assert.equal(says("no numbers in here"), null);
    assert.equal(says("epoch=3 loss=nan")!.loss, NaN);
  });
  test("a progress bar is read past its bar and its clock", () => {
    const lines = times(
      30,
      (i) =>
        ` ${i * 3}%|${"█".repeat(i)}${" ".repeat(30 - i)}| ${i}/30 [00:0${i % 10}<00:09, 9${i % 10}.1it/s, loss=${(3 - i / 20).toFixed(2)}]`,
    );
    const c = new Curves("", () => {});
    c.push(Buffer.from(lines.join("\r")));
    c.look();
    const [chart, ...more] = charts(c.tables);
    assert.equal(chart.title, "loss");
    assert.equal(chart.lines[0].points.length, 29);
    assert.deepEqual(chart.lines[0].points[3], [3, 2.85]);
    assert.deepEqual(more, []);
  });
  test("a number without a name gets the one it has in the program", () => {
    assert.deepEqual(named("for k in range(9):\n    print(k, loss.item())", 2), ["k", "loss"]);
    assert.deepEqual(named("print(f'{i:7d}/{max_steps:7d}: {loss.item():.4f}')", 3), ["i", "max steps", "loss"]);
    assert.deepEqual(named(`print("a, b", round(losses["val"].mean().item(), 3), end="")`, 1), ["val"]);
    assert.deepEqual(named("print(sum(losses) / len(losses))", 1), ["losses"]);
    assert.deepEqual(named("print(k, 1.5 / (k + 1))", 2), ["k", ""]);
    const { charts: c } = drawn(
      times(8, (i) => `${i} ${(2 / (i + 1)).toFixed(4)}`),
      "print(k, loss.data)",
    );
    assert.equal(c[0].lines[0].name, "loss");
    assert.deepEqual(c[0].lines[0].points[1], [1, 1]);
  });
});

describe("from numbers to pictures", () => {
  test("the same measure shares a picture, and another scale gets its own", () => {
    const { charts: c } = drawn(
      times(
        12,
        (i) =>
          `step ${i * 100}: train loss ${(4 - i / 5).toFixed(3)}, val loss ${(4.1 - i / 6).toFixed(3)}, acc ${i * 7}%, lr ${(1e-3 / (i + 1)).toExponential(2)}, time 12.${i}ms`,
      ),
    );
    assert.deepEqual(
      c.map((x) => [x.title, x.x, x.lines.map((l) => l.name)]),
      [
        ["loss", "step", ["train loss", "val loss"]],
        ["accuracy%", "step", ["acc"]],
        ["lr", "step", ["lr"]],
      ],
    );
  });
  test("lists of whole numbers, tables of constants and a few lines are no curves", () => {
    for (const lines of [
      times(30, (i) => String(i * i)),
      times(30, (i) => `prime ${2 * i + 1}`),
      times(30, () => "took 1.5 of 3"),
      times(3, (i) => `loss ${i + 0.5}`),
    ])
      assert.deepEqual(drawn(lines).charts, []);
  });
  test("steps that begin again with every epoch are counted by their lines", () => {
    const { tables, charts: c } = drawn(
      times(20, (i) => `epoch ${Math.floor(i / 5)} batch ${i % 5} loss ${(3 - i / 10).toFixed(2)}`),
    );
    assert.equal(tables[0].names[counter(tables[0])], "epoch");
    assert.equal(c[0].lines[0].points.length, 20);
  });
  test("it says from which step on a loss is no number any more", () => {
    const { charts: c } = drawn(times(10, (i) => `step ${i} loss ${i < 6 ? 5 + i : "nan"}`));
    assert.equal(c[0].lines[0].lost, 6);
    assert.equal(c[0].lines[0].points.length, 6);
  });
  test("a long run keeps its shape with fewer points, and a flood costs next to nothing", () => {
    const c = new Curves("", () => {});
    for (let i = 0; i < 5000; i++) c.push(Buffer.from(`step ${i} loss ${(10 / (i + 1)).toFixed(5)}\r\n`));
    c.look();
    const rows = c.tables[0]?.rows ?? [];
    assert.ok(rows.length > 100 && rows.length <= 1200, String(rows.length));
    assert.deepEqual(rows[0], [0, 10]);
    const flood = Buffer.from("7 1.5\r\n".repeat(1_000_000));
    const began = performance.now();
    c.push(flood);
    assert.ok(performance.now() - began < 1500);
  });
  test("round numbers beside a scale, and a line through noise", () => {
    assert.deepEqual(ticks(scale([0.9, 4.3], [0, 100]), 3), [1, 2, 3, 4]);
    assert.deepEqual(ticks(scale([0.001, 10], [0, 100], true), 4), [0.001, 0.01, 0.1, 1, 10]);
    assert.equal(num(0.00005), "5e−5");
    assert.equal(num(12345), "12.3K");
    assert.equal(num(1.41823), "1.418");
    assert.equal(smooth(times(100, (i) => [i, i / 10])), null);
    const noisy = times(200, (i) => [i, (i * 7919) % 13] as [number, number]);
    const soft = smooth(noisy)!;
    assert.ok(Math.max(...soft.map((p) => p[1])) < 9);
  });
});

test("what was changed between two runs", () => {
  assert.equal(changed("a = 1\nopt = AdamW(p, lr=3e-3)\n", "a = 1\nopt = AdamW(p, lr=1e-2)\n"), "lr 3e-3 → 1e-2");
  assert.equal(changed("--lr 0.1\nx", "--lr 0.5\nx"), "lr 0.1 → 0.5");
  assert.equal(changed("dim = 32\nx\nlr = 1", "dim = 64\nx\nlr = 2"), "dim 32 → 64, lr 1 → 2");
  assert.equal(changed("a\nb\n", "a\nc\nd\nb\n"), "2 lines more");
  assert.equal(changed("a\nb", "a\nb"), "");
  assert.equal(changed("a  \nb", "a\nb"), "");
});

/* ── What the lines of a program made ───────────────────────────────────────────────────────────────────────────────── */
const ARRAYS = `class Array:
    def __init__(self, *shape):
        self.shape = shape

    def __matmul__(self, other):
        if self.shape[-1] != other.shape[0]:
            raise ValueError("shapes do not match")
        return Array(*self.shape[:-1], *other.shape[1:])


def layer(x, w):
    x = x @ w
    x = x @ Array(
        x.shape[-1],
        7,
    )
    n, d = x.shape
    return x


for step in range(50):
    out = layer(Array(8, 4), Array(4, 5))
    if step == 40:
        late = out @ Array(7, 9)
pair = Array(2, 3), Array(2, 3)
`;
/** Every Python here that is not too old. */
const pythons = [
  "/usr/bin/python3",
  ...(existsSync(join(homedir(), ".local/share/uv/python"))
    ? readdirSync(join(homedir(), ".local/share/uv/python")).map((n) =>
        join(homedir(), ".local/share/uv/python", n, "bin/python3"),
      )
    : []),
].filter((p) => existsSync(p));

describe("the recorder of shapes", () => {
  /** Runs a program with it, by itself. */
  function record(python: string, program: string, more: Record<string, string> = {}) {
    const dir = scratch("ocsr-shapes");
    mkdirSync(join(dir, "room"));
    for (const [name, text] of Object.entries({ ...more, "main.py": program })) writeFileSync(join(dir, name), text);
    const file = join(dir, "room", "shapes.jsonl");
    let said = "";
    try {
      said = execFileSync(python, ["-u", "main.py"], {
        cwd: dir,
        encoding: "utf8",
        stdio: "pipe",
        env: {
          PATH: process.env.PATH,
          PYTHONPATH: join(root, "native/along"),
          OCSR_SHAPES: file,
          OCSR_SHAPES_OF: dir,
        },
      });
    } catch (e: any) {
      said = e.stdout + e.stderr;
    }
    const lines = existsSync(file)
      ? readFileSync(file, "utf8")
          .trim()
          .split("\n")
          .map((l) => JSON.parse(l))
      : [];
    const last = new Map<string, unknown>();
    for (const l of lines) last.set(`${l.l} ${l.k}`, l.v);
    return { said, lines, last };
  }
  for (const python of new Set(pythons))
    test(`each line with what it made: ${execFileSync(python, ["--version"], { encoding: "utf8" }).trim()}`, () => {
      const { last, said, lines } = record(python, ARRAYS + "import math; bad = out @ pair[0 if math.inf else 1]\n");
      const one = (key: string) =>
        (last.get(key) as [string, string, string][] | undefined)?.map((v) => v.slice(0, 2).join(" "));
      assert.deepEqual(one("11 given"), ["x (8, 4)", "w (4, 5)"]);
      assert.deepEqual(one("12 set"), ["x (8, 5)"]);
      assert.deepEqual(one("16 set"), ["x (8, 7)"]); // at the end of a statement of several lines
      assert.deepEqual(one("17 set"), ["n 8", "d 7"]);
      assert.deepEqual(one("18 back"), [" (8, 7)"]);
      assert.deepEqual(one("22 set"), ["out (8, 7)"]);
      assert.deepEqual(one("24 set"), ["late (8, 9)"]); // long after the other lines are left alone
      assert.deepEqual(one("25 set"), ["pair 2 × (2, 3)"]);
      assert.match(said, /ValueError: shapes do not match/);
      const calls = lines
        .filter((l) => l.k === "crash")
        .map((l) => [l.l, ...l.v.map((v: any) => `${v.name} ${v.text}`)]);
      assert.deepEqual(calls, [
        [26, "out (8, 7)", "pair 2 × (2, 3)"],
        [7, "self (8, 7)", "other (2, 3)"], // `raise` itself names nothing
      ]);
      assert.ok(lines.length < 200, `${lines.length} lines`);
    });
  test("a program that works without arrays is left in peace, and so is what it prints", () => {
    const { said, lines } = record(
      "/usr/bin/python3",
      "import sys\nx = [1, 2]\nprint(len(x), sys.excepthook is None)\n",
    );
    assert.equal(said, "2 False\n");
    assert.deepEqual(lines, []);
  });
  test("a module of the reader's own says what its functions made, and is not read before one of them runs", () => {
    const more = {
      "arrays.py": ARRAYS.slice(0, ARRAYS.indexOf("for step")),
      "idle.py": "shape = 1\ndef never():\n    return shape\n",
    };
    const main = "import idle\nfrom arrays import Array, layer\nshape = layer(Array(2, 4), Array(4, 5))\n";
    const { lines } = record("/usr/bin/python3", main, more);
    const in_ = (f: string) => lines.filter((l) => l.f.endsWith(f)).map((l) => `${l.l} ${l.k}`);
    assert.ok(in_("arrays.py").includes("16 set") && in_("arrays.py").includes("18 back"), String(in_("arrays.py")));
    assert.deepEqual(in_("main.py"), ["3 set"]);
    assert.deepEqual(in_("idle.py"), []);
  });
  test("loops that do little are not slower for it", () => {
    const program = `import time\nshape = 0\nt = time.perf_counter()\nfor i in range(2_000_000):\n    shape += i\nprint(time.perf_counter() - t)\n`;
    const plain = () => +execFileSync("/usr/bin/python3", ["-c", program], { encoding: "utf8" });
    const usual = Math.min(plain(), plain(), plain());
    const watched = Math.min(...times(3, () => +record("/usr/bin/python3", program).said));
    // Before Python 3.12 all of it ends after a while instead.
    assert.ok(watched < usual * 1.6 + 0.25, `${watched} against ${usual}`);
  });
});

describe("in a desk", () => {
  let d: Desk;
  let w = "";
  before(async () => {
    d = await startDesk();
    w = (await d.api("POST", "/workspaces", { name: "curves" })).data.id;
  });
  after(() => d?.stop());
  /** Runs a file to its end and gives back everything that a window heard. */
  async function run(path: string, text: string) {
    writeFileSync(join(d.home, "workspaces", w, path), text);
    const ws = new WebSocket(`${d.base.replace("http", "ws")}/ws/run/${w}`, {
      headers: { Authorization: "Bearer " + d.key },
    } as any);
    await new Promise((ok, no) => ((ws.onopen = ok), (ws.onerror = no)));
    let state: RunState | undefined;
    const shapes = new Map<number, Shape>();
    const tables: Table[] = [];
    let begun = false;
    await new Promise<void>((done, fail) => {
      const late = setTimeout(() => fail(new Error("Waited too long: " + JSON.stringify(state))), 30_000);
      ws.onmessage = (e) => {
        if (typeof e.data !== "string") return;
        const m = JSON.parse(e.data);
        if (m.state?.phase === "building") begun = true;
        if (!begun) return;
        for (const s of m.shapes?.[path] ?? []) shapes.set(s.line, s);
        for (const t of m.curves ?? [])
          tables[t.table] = { ...t, rows: [...(tables[t.table]?.rows.slice(0, t.from) ?? []), ...t.rows] };
        if (m.state) state = m.state;
        if (m.state?.phase === "done") (clearTimeout(late), done());
      };
      ws.send(JSON.stringify({ do: "run", n: 1, request: { path }, cols: 80, rows: 24 }));
    });
    ws.close();
    return { state: state!, shapes, charts: charts(tables) };
  }
  test("the shapes come with the line they belong to, and stand where the program stopped", async () => {
    const { state, shapes } = await run(
      "net.py",
      ARRAYS.replace('raise ValueError("shapes do not match")', "return 1 / 0") + "bad = out @ pair[0]\n",
    );
    assert.equal(shapes.get(24)?.text, "late = out @ Array(7, 9)");
    assert.equal(state.crash?.what, "ZeroDivisionError");
    const more = await run("other.py", "from net import Array\n" + "a = Array(2, 3)\nb = a.shape\n".repeat(1));
    assert.equal(more.state.ok, false); // net.py fails when it is imported, too
  });
  test("the names of the line that failed say what they held", async () => {
    const { state } = await run(
      "fails.py",
      ARRAYS.replace("self.shape[-1] != other.shape[0]", "False") +
        "w = Array(3, 3)\nw.shape = None\nbad = len(w.shape) + out.shape[0]\n",
    );
    assert.equal(state.crash?.line, 28);
    assert.deepEqual(state.crash?.frames[0].values, [{ name: "out", text: "(8, 7)" }]);
  });
  test("a program that writes nonsense in the place of the recorder harms nobody", async () => {
    const lines = [
      '{"f": 1}',
      "[]",
      "null",
      "not JSON",
      '{"f": "/etc/passwd", "l": 1, "k": "set", "v": [["a", "b", "c"]]}',
    ];
    const own = (v: string, k = "set") => `{"f": "' + os.path.abspath(__file__) + '", "l": 2, "k": "${k}", "v": ${v}}`;
    lines.push(own('"boom"'), own('[["a", 1, 2]]'), own('[["x", "(1, 2)`", ""]]'), own("7", "crash"));
    const text = `import os\nx = 1\nopen(os.environ["OCSR_SHAPES"], "a").write('${lines.join("\\n")}\\n')\nx / 0\n`;
    const { state, shapes } = await run("nonsense.py", text);
    assert.equal(state.crash?.what, "ZeroDivisionError");
    assert.deepEqual(
      [...shapes.values()].map((s) => [s.line, s.text, s.of]),
      [[2, "x = 1", [["x", "(1, 2) ", ""]]]],
    );
  });
  test("a check says what the lines made in the first test that fails, or in the last one", async () => {
    const at = (n: string) => join(d.home, "workspaces", w, "tests", n);
    mkdirSync(at(""), { recursive: true });
    writeFileSync(
      at("test_double.py"),
      `import numpy as np
from solution import double


def test_one():
    assert double(np.zeros((2, 3))).shape == (2, 3)


def test_two():
    assert double(np.zeros((4, 5))).shape == (4, 5)


def test_three():
    assert double(np.zeros(6)).shape == (6,)
`,
    );
    const check = async (text: string) => {
      writeFileSync(at("solution.py"), text);
      const { data } = await d.api("POST", `/check/${w}`, { path: "tests/solution.py" });
      if (data.missing) return null; // no numpy here
      return {
        ...data,
        shapes: data.shapes?.["tests/solution.py"]?.map((s: Shape) => `${s.line} ${s.of.map((o) => o[1])}`),
      };
    };
    const good = await check(
      "import numpy as np\n\n\ndef double(x):\n    y = np.concatenate([x, x])\n    return y[: len(x)]\n",
    );
    if (!good) return;
    assert.equal(good.passed, 3);
    assert.deepEqual(good.shapes, ["4 (6,)", "5 (12,)", "6 (6,)"]);
    const bad = await check(
      "import numpy as np\n\n\ndef double(x):\n    y = np.concatenate([x, x])\n    return y if len(x) == 4 else x\n",
    );
    assert.equal(bad.passed, 2);
    assert.deepEqual(bad.shapes, ["4 (4, 5)", "5 (8, 5)", "6 (8, 5)"]);
  });
  test("curves of any program, and the runs before with what was changed", async () => {
    const program = (rate: string) => `for i in range(12):\n    print("step", i * 10, "loss", ${rate} / (i + 1))\n`;
    const first = await run("train.py", program("4.5"));
    assert.deepEqual(first.charts[0].lines[0].points[1], [10, 2.25]);
    await run("train.py", program("3.5"));
    const { data } = await d.api("GET", `/run/${w}/curves?path=train.py`);
    const list = data as Before[];
    assert.equal(list.length, 2);
    assert.match(list[0].change, /4\.5 → 3\.5/);
    assert.equal(list[1].change, null);
    const old = await d.api("GET", `/run/${w}/curves/${list[1].at}?path=train.py`);
    assert.match(old.data.program, /4\.5/);
    const shell = await run("count.sh", 'for i in 1 2 3 4 5 6; do echo "round $i score 0.$i"; done\n');
    assert.equal(shell.charts[0]?.lines[0].name, "score");
  });
});
