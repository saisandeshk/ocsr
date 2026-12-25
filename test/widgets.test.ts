// Controls (ipywidgets): their numbers, whose turn it is, how a notebook keeps them, and the real ones over the socket.
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { format, parsed } from "../client/src/features/cells/widgets/format.ts";
import { Controls, kept, type Host, type Move } from "../server/modules/cells/controls.ts";
import { Notebook, type State } from "../server/modules/cells/notebook.ts";
import { Store } from "../server/modules/cells/store.ts";
import { DEAD, type Control } from "../shared/cells.ts";
import { rich, Win } from "./lib/cells.ts";
import { startDesk, type Desk } from "./lib/desk.ts";

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
const VIEW = "application/vnd.jupyter.widget-view+json";
const STATES = "application/vnd.jupyter.widget-state+json";

test("numbers are written as readout_format says, and read as people type them", () => {
  for (const [v, how, want] of [
    [3.14159, ".2f", "3.14"],
    [-2, "d", "−2"],
    [-0.001, ".2f", "0.00"],
    [0.0003, ".3g", "0.000300"],
    [1234567, ",", "1,234,567"],
    [1234567, ",d", "1,234,567"],
    [0.256, ".0%", "26%"],
    [1500, ".2s", "1.5k"],
    [0.00042, ".2e", "4.20e-4"],
    [7, "+d", "+7"],
    [255, "x", "ff"],
    [NaN, ".2f", "NaN"],
    [5, "what is this", "5"],
  ] as const)
    assert.equal(format(v, how), want, `${v} as ${how}`);
  for (const [text, how, want] of [
    [" 0.5 ", "", 0.5],
    ["1e-3", "", 0.001],
    ["1,000", "", 1000],
    ["0,5", "", 0.5],
    ["−2", "", -2],
    ["50%", ".0%", 0.5],
    ["", "", undefined],
    ["abc", "", undefined],
  ] as const)
    assert.equal(parsed(text, how), want, text);
});

describe("whose turn it is", () => {
  const S = (more: Control = {}): Control => ({ _model_name: "IntSliderModel", value: 0, ...more });
  function make(all: Record<string, Control>) {
    const turns: Move[] = [];
    const at = { free: true, watched: true };
    const host: Host = {
      store: new Store(),
      stir() {},
      free: () => at.free,
      watched: () => at.watched,
      turn: (m) => void (turns.push(m), (at.free = false)),
      place() {},
      print() {},
      empty() {},
      close() {},
    };
    const c = new Controls(host);
    c.hear(all, []);
    /** Python is done with it. */
    const done = () => ((at.free = true), c.next());
    return { c, turns, at, done };
  }

  test("only the newest value waits, and a press finds the values of its time", () => {
    const { c, turns, done } = make({ a: S(), b: S(), go: { _model_name: "ButtonModel" } });
    for (let i = 1; i <= 50; i++) c.move({ id: "a", state: { value: i } });
    c.move({ id: "b", state: { value: 1 } });
    c.move({ id: "go", content: { event: "click" } });
    for (let i = 51; i <= 99; i++) c.move({ id: "a", state: { value: i } });
    assert.deepEqual(c.waiting, ["a", "b", "go"]);
    for (let i = 0; i < 6; i++) done();
    assert.deepEqual(
      turns.map((m) => [m.id, m.state?.value]),
      [["a", 1], ["a", 50], ["b", 1], ["go", undefined], ["a", 99]], // prettier-ignore
    );
  });

  test("what Python says of an older value does not move a slider back", () => {
    const { c } = make({ a: S() });
    c.move({ id: "a", state: { value: 1 } });
    c.move({ id: "a", state: { value: 2 } });
    c.hear({ a: { value: 1, description: "A" } }, []);
    assert.deepEqual([c.all.get("a")!.value, c.all.get("a")!.description], [2, "A"]);
  });

  test("a stop calls off what was pressed, not where a slider stands", () => {
    const { c, turns, done } = make({ a: S(), go: { _model_name: "ButtonModel" } });
    c.move({ id: "a", state: { value: 1 } });
    c.move({ id: "a", state: { value: 2 } });
    c.move({ id: "go", content: {} });
    c.move({ id: "a", state: { value: 3 } });
    c.stop();
    for (let i = 0; i < 4; i++) done();
    assert.deepEqual(turns.map((m) => m.state?.value), [1, 3]); // prettier-ignore
  });

  test("jslink ties two, and a player goes no faster than Python follows", async () => {
    const { c, turns, at, done } = make({
      p: { _model_name: "PlayModel", value: 0, min: 0, max: 3, step: 1, interval: 20 },
      s: S(),
      l: { _model_name: "LinkModel", source: ["IPY_MODEL_p", "value"], target: ["IPY_MODEL_s", "value"] },
    });
    c.move({ id: "p", state: { playing: true } });
    await wait(80);
    assert.equal(c.all.get("p")!.value, 0, "Python has not answered yet");
    for (let i = 0; i < 30 && c.all.get("p")!.playing; i++) (done(), await wait(10));
    while (c.waiting.length) done();
    assert.deepEqual([c.all.get("p")!.value, c.all.get("s")!.value], [3, 3]);
    assert.deepEqual(turns.flatMap((m) => (m.id === "s" ? [m.state!.value] : [])), [1, 2, 3]); // prettier-ignore
    // Nobody looks: it rests, and goes on when somebody does.
    at.free = true;
    at.watched = false;
    c.move({ id: "p", state: { playing: true, value: 0 } });
    done();
    await wait(60);
    assert.equal(c.all.get("p")!.value, 0);
    at.watched = true;
    done();
    assert.equal(c.all.get("p")!.value, 1);
    c.end();
    assert.deepEqual([c.all.get("p")!.playing, c.all.get("s")![DEAD]], [false, true]);
  });
});

describe("in a notebook", () => {
  const view = (id: string) => ({
    data: { [VIEW]: { model_id: id, version_major: 2, version_minor: 0 }, "text/plain": ["IntSlider()"] },
    metadata: {},
    output_type: "display_data",
  });
  const state = (model_name: string, s: Record<string, unknown>): State => ({
    model_module: "@jupyter-widgets/controls",
    model_module_version: "2.0.0",
    model_name,
    state: s,
  });
  const theirs = {
    box: state("VBoxModel", { children: ["IPY_MODEL_k", "IPY_MODEL_out"] }),
    k: state("IntSliderModel", { value: 4, description: "k <é>" }),
    out: state("OutputModel", { outputs: [{ name: "stdout", output_type: "stream", text: ["k is 4\n"] }] }),
    // Nothing shows it: it is somebody's all the same.
    lost: state("IntSliderModel", { value: 1e3 }),
  };
  const code = (source: string, outputs: unknown[]) => ({
    cell_type: "code",
    execution_count: 1,
    metadata: {},
    outputs,
    source: [source],
  });
  const book = (widgets?: object) => ({
    cells: [code("f", widgets ? [view("box")] : []), code("g", [])],
    metadata: { kernelspec: { name: "python3" }, ...(widgets ? { widgets } : {}) },
    nbformat: 4,
    nbformat_minor: 4,
  });
  const colab = book({ [STATES]: { state: theirs, version_major: 2, version_minor: 0 } });
  const ours = { mine: state("IntSliderModel", { value: 7 }) };
  const run = { outputs: [view("mine")], n: 2, controls: ours };
  const none = { outputs: [], n: null };

  for (const [name, write] of Object.entries({
    jupyter: (nb: object) => JSON.stringify(nb, null, 1) + "\n",
    "two spaces": (nb: object) => JSON.stringify(nb, null, 2),
    "one line": (nb: object) => JSON.stringify(nb),
    "metadata first": ({ metadata, ...nb }: any) => JSON.stringify({ metadata, ...nb }, null, 1),
  }))
    test(`${name}: ours come and go, and the rest keeps every letter`, () => {
      const file = write(colab);
      const first = new Notebook(file).filled(new Map([[1, run]]));
      const now = JSON.parse(first);
      assert.deepEqual(now.metadata.widgets[STATES].state, { ...theirs, ...ours });
      const outputs = new Map([[1, run]]);
      assert.equal(new Notebook(first).filled(outputs), first, "written once");
      const moved = { mine: state("IntSliderModel", { value: 8 }) };
      const then = new Notebook(first).filled(new Map([[1, { ...run, controls: moved }]]));
      assert.equal(JSON.parse(then).metadata.widgets[STATES].state.mine.state.value, 8);
      // Cleared again, and the file is what it was, but for the number of the run.
      const cleared = new Notebook(first).filled(new Map([[1, { outputs: [], n: 1 }]]));
      assert.equal(cleared, file);
      // Theirs goes with the result that showed it, and what nothing has shown stays.
      const left = JSON.parse(new Notebook(first).filled(new Map([[0, none]])));
      assert.deepEqual(Object.keys(left.metadata.widgets[STATES].state), ["lost", "mine"]);
      // A cell that is taken out of the text takes its controls along.
      const text = new Notebook(first).with("# %%\nf\n");
      assert.deepEqual(JSON.parse(text).metadata.widgets[STATES].state, theirs);

      const bare = write(book());
      const made = new Notebook(bare).filled(new Map([[1, run]]));
      assert.equal(made, write({ ...book(), cells: [code("f", []), { ...code("g", [view("mine")]), execution_count: 2 }], metadata: { ...book().metadata, widgets: { [STATES]: { state: ours, version_major: 2, version_minor: 0 } } } })); // prettier-ignore
      assert.equal(new Notebook(made).filled(new Map([[1, { outputs: [], n: 1 }]])), bare);
    });

  test("what is read stands still, down to what an Output held and the bytes of a picture", () => {
    const store = new Store();
    const picture = {
      ...state("ImageModel", { format: "png" }),
      buffers: [{ data: "AAEC", encoding: "base64", path: ["value"] }],
    };
    const all = { ...theirs, picture };
    const k = kept(
      { widgets: { [STATES]: { state: all } } },
      ["box", "picture", "constructor"],
      store,
      () => undefined,
    );
    assert.deepEqual(Object.keys(k.all).sort(), ["box", "k", "out", "picture"]);
    assert(Object.values(k.all).every((c) => c[DEAD]));
    assert.deepEqual([k.all.k._model_name, k.all.k.value], ["IntSliderModel", 4]);
    assert.deepEqual(k.sheets.out, [{ t: "text", lines: ["k is 4"] }]);
    assert.deepEqual([...store.get((k.all.picture.value as any).ref)!.body], [0, 1, 2]);
    for (const odd of [null, {}, { widgets: { [STATES]: [] } }, { widgets: { [STATES]: { state: { k: 5 } } } }])
      assert.deepEqual(kept(odd, ["k"], store, () => undefined).all, {});
  });
});

describe("the real ones", () => {
  let d: Desk;
  let ws = "";
  let lacks: string | false = false;
  before(async () => {
    d = await startDesk();
    ws = (await d.api("POST", "/workspaces", { name: "Controls" })).data.id;
    lacks = await rich(d, ws, "ipywidgets", "tqdm", "matplotlib");
  });
  after(() => d.stop());
  const real = (name: string, f: () => Promise<void>) =>
    test(name, async (t) => (lacks ? t.skip(lacks) : f())); // prettier-ignore
  const win = (path: string) => new Win(d, ws, path).open();
  const printed = (w: Win, id: string) => w.cells.get(id)?.outputs.flatMap((o) => (o.t === "text" ? o.lines : [o.t]));

  real("interact: a drag runs the function a few times and always the last, and two windows see the same", async () => {
    const w = await win("drag.py");
    await w.run(
      "import time\nfrom ipywidgets import interact\nran = []\n@interact(k=(0, 100))\ndef f(k=5):\n    ran.append(k); time.sleep(.02); print('k is', k)",
    );
    const [k, out] = [w.named("k"), w.named("Output")];
    await w.until(() => printed(w, out)?.join() === "k is 5");
    let n = 0;
    for (let i = 1; i <= 100; i++) {
      n = w.move(k, { value: i });
      if (i % 4 === 0) await wait(4);
    }
    await w.until(() => w.heard === n && printed(w, out)?.join() === "k is 100");
    const [ran] = await w.run("len(ran), ran[-1]");
    const [, times, last] = /\((\d+), (\d+)\)/.exec(ran.text)!;
    assert(+times > 2 && +times < 40, `${times} times`);
    assert.equal(last, "100");
    // The other way: Python moves it.
    const w2 = await win("drag.py");
    assert.equal(w2.controls.get(k)!.value, 100, "a second window finds it where it stands");
    await w.run("f.widget.children[0].value = 33");
    await w2.until(() => w2.controls.get(k)!.value === 33 && printed(w2, out)?.join() === "k is 33");
    w2.move(k, { value: 34 });
    await w.until(() => w.controls.get(k)!.value === 34 && printed(w, out)?.join() === "k is 34");
    w.say({ do: "end" });
    await w.until(() => [...w.controls.values()].every((c) => c[DEAD]));
    assert.equal(w.controls.get(k)!.value, 34, "it stays where it was");
    w.move(k, { value: 1 });
    await wait(50);
    assert.deepEqual([w.controls.get(k)!.value, w.fails], [34, []]);
    w.close();
    w2.close();
  });

  real("a window hears of nothing before it has all there is", async () => {
    const w = await win("early.py");
    const source = "import time\nfor i in range(12): print(i, flush=True); time.sleep(.03)";
    const [i] = w.start(source);
    const w2 = new Win(d, ws, "early.py");
    let early = 0;
    w2.ws.on("message", (b) => (early += +("cells" in JSON.parse(String(b)))));
    await w.done(i);
    assert.equal(early, 0);
    await w2.open([source]);
    assert.equal(w2.cell(0)!.outputs.flatMap((o) => (o.t === "text" ? o.lines : [])).length, 12);
    w.close();
    w2.close();
  });

  real("Output takes what is printed and shown in it, in callbacks too, and is not empty in between", async () => {
    const w = await win("out.py");
    const [a] = await w.run(
      [
        "import ipywidgets as W",
        "from IPython.display import clear_output, HTML, display",
        "out = W.Output(); b = W.Button(description='Go'); s = W.IntSlider(description='s'); n = 0",
        "def go(_):",
        "    global n; n += 1",
        "    with out: print('pressed', n)",
        "b.on_click(go)",
        "@out.capture()",
        "def moved(c):",
        "    clear_output(wait=True); print('now', 10 // (5 - c.new))",
        "s.observe(moved, 'value')",
        "with out: print('in'); display(HTML('<b>x</b>'))",
        "print('beside')",
        "W.VBox([b, s, out])",
      ].join("\n"),
    );
    assert.deepEqual(a.c.outputs.map((o) => (o.t === "text" ? o.lines : o.t)), [["beside"], "show"]); // prettier-ignore
    const out = w.named("Output");
    await w.until(() => printed(w, out)?.length === 2);
    for (let i = 0; i < 5; i++) w.move(w.named("Go"));
    await w.until(() => printed(w, out)?.at(-1) === "pressed 5");
    assert.deepEqual(printed(w, out), ["in", "show", ...[1, 2, 3, 4, 5].map((i) => "pressed " + i)]);
    let empty = 0;
    w.ws.on("message", () => (empty += +!printed(w, out)!.length));
    for (const [value, says] of [
      [1, "now 2"],
      [4, "now 10"],
      [5, "error"],
      [6, "now -10"],
    ] as const) {
      w.move(w.named("s"), { value });
      await w.until(() => printed(w, out)?.join() === says);
    }
    assert.equal(empty, 0);
    assert.equal(a.phase, "done");
    w.close();
  });

  real("an error in a callback stands under the control, and Stop ends one that does not end", async () => {
    const w = await win("wrong.py");
    const [a] = await w.run(
      "import ipywidgets as W, time\ns = W.IntSlider(description='s')\ndef f(c):\n    while c.new == 5: time.sleep(.01)\n    1 / (c.new - 3)\ns.observe(f, 'value')\ns",
    );
    const wrong = () => w.cell(0)!.outputs.flatMap((o) => (o.t === "error" ? o.wrong : []));
    w.move(w.named("s"), { value: 3 });
    await w.until(() => wrong().length);
    assert.deepEqual([wrong()[0].name, wrong()[0].calls.at(-1)!.line], ["ZeroDivisionError", 5]);
    w.move(w.named("s"), { value: 4 });
    await w.until(() => !wrong().length);
    w.move(w.named("s"), { value: 5 });
    await w.until(() => w.cell(0)!.facts.phase === "running");
    w.move(w.named("s"), { value: 7 });
    await w.until(() => w.waits.length);
    w.say({ do: "stop" });
    await w.until(() => w.cell(0)!.facts.phase === "done" && !w.waits.length && w.session.phase === "idle");
    const [value] = await w.run("s.value");
    assert.deepEqual([value.text, w.controls.get(w.named("s"))!.value, a.phase], ["7", 7, "done"]);
    w.close();
  });

  real("lines that were asked to be black can be seen on a dark page, and are black again afterwards", async () => {
    const w = await win("contour.py");
    const [a] = await w.run(
      [
        "import matplotlib.pyplot as plt, numpy as np",
        "from ocsr_cells.figures import turned",
        "f, ax = plt.subplots(); c = ax.contour([[0, 1], [1, 0]], levels=[.5], colors='k')",
        "edge = lambda: (f.canvas.draw(), c.get_edgecolor()[0][:3].tolist())[1]",
        "before = edge()",
        "with turned(f): dark = edge()",
        "after = edge(); plt.close()",
        "before, min(dark) > .8, after",
      ].join("\n"),
    );
    assert.equal(a.text, "([0.0, 0.0, 0.0], True, [0.0, 0.0, 0.0])");
    w.close();
  });

  real("a bar of tqdm, and what a notebook keeps of it and of a slider", async () => {
    const path = join(d.home, "workspaces", ws, "kept.ipynb");
    const source =
      "from tqdm.notebook import tqdm\nimport ipywidgets as W\nfor _ in tqdm(range(3000), desc='Epoch'): pass\nW.IntSlider(description='s', max=9)";
    const cell = {
      cell_type: "code",
      execution_count: null,
      metadata: {},
      outputs: [],
      source: source.split(/(?<=\n)/),
    };
    writeFileSync(path, JSON.stringify({ cells: [cell], metadata: {}, nbformat: 4, nbformat_minor: 4 }, null, 1));
    const read = () => JSON.parse(readFileSync(path, "utf8"));
    const w = await new Win(d, ws, "kept.ipynb").open([source]);
    w.again([{ i: 0, source }]);
    const [a] = await w.done(0);
    assert.deepEqual(a.c.outputs.map((o) => o.t), ["show", "show"]); // prettier-ignore
    const bar = [...w.controls.values()].find((c) => c._model_name === "FloatProgressModel")!;
    assert.deepEqual([bar.value, bar.max, bar.bar_style], [3000, 3000, "success"]);
    const s = w.named("s");
    w.move(s, { value: 6 });
    const states = () => read().metadata.widgets?.[STATES].state as Record<string, State>;
    await w.until(() => states()?.[s]?.state.value === 6);
    assert.equal(Object.values(states()).filter((x) => x.model_name === "HTMLModel").length, 2);
    assert(Object.values(states()).every((x) => !(DEAD in x.state) && x.model_module.startsWith("@jupyter-widgets/")));
    w.close();
    // Read by somebody who has only the file.
    writeFileSync(path.replace("kept", "again"), readFileSync(path));
    const w2 = await new Win(d, ws, "again.ipynb").open([source]);
    await w2.until(() => w2.controls.has(s));
    assert.deepEqual([w2.controls.get(s)!.value, w2.controls.get(s)![DEAD]], [6, true]);
    w2.close();
  });
});
