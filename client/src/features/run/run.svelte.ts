// Running from the desk: one run for each workspace, seen by every window that has it open. This holds the connection,
// what the run is doing, how each file likes to be run, and what a run draws in the editor.
import { charts, type Before, type Table } from "../../../../shared/curves";
import type { Fix, Plot, Problem, RunOptions, RunState } from "../../../../shared/types";
import { langOf } from "../../../../shared/syntax";
import { api } from "../../core/api";
import { Post } from "../../core/post";
import { desk } from "../../core/desk.svelte";
import { emit, on } from "../../core/events.svelte";
import { socket } from "../../core/line";
import { fail, toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { terminals } from "../terminal/terminals.svelte";
import { getLibrary } from "./libraries";

/** How a file is run, remembered with the workspace. `box`: its input comes from `stdin`, not from typing. */
export type Kept = {
  args?: string;
  stdin?: string;
  box?: boolean;
  options?: RunOptions;
  /** The course a lesson's program came from, also when it is not run the lesson's way. */ lesson?: string;
};
/** What runs, and stops, in another way than as a program: by language. */
export const ways = new Map<string, { title: string; run: () => unknown; stop: () => unknown; busy: () => boolean }>();
/** The query of a problem. It runs on the tables of that problem (server/modules/run/query.py), and not in PostgreSQL. */
export const onTables = (path: string) => /^practice\/[^/]+\/solution\.sql$/.test(path);
export const runs = new Set([
  "c",
  "cpp",
  "python",
  "rust",
  "zig",
  "go",
  "javascript",
  "typescript",
  "java",
  "bash",
  "sql",
  "asm",
  "make",
]);
const compiled = new Set(["c", "cpp", "rust", "zig", "go", "asm"]);
const header = /\.(h|hh|hpp|hxx)$/;
/** The panel that draws the output. */
type Sink = {
  receive: (data: string | ArrayBuffer) => void;
  size: () => [number, number];
  focus: () => void;
  clear: () => void;
};

class Runner {
  state = $state.raw<RunState | null>(null);
  /** When the program began, by this window's clock. */
  began = $state(0);
  /** The server cannot be reached while something runs there. */
  away = $state(false);
  /** Stop was pressed while the way to the program was cut. */ stopping = $state(false);
  busy = $derived(this.state?.phase === "building" || this.state?.phase === "running");
  private last = $state<string | null>(null);
  /** The file Run means now: the one in front, or the last one that ran when that is not a program. */
  path = $derived.by(() => {
    const p = ide.active;
    return p && ide.tab && !ide.tab.virtual && (runs.has(langOf(p)) || header.test(p)) ? p : this.last;
  });
  problems = $state.raw<Problem[]>([]);
  private ws: WebSocket | null = null;
  private id = "";
  private tries = 0;
  private timer = 0;
  private post = new Post();
  private sink: Sink | null = null;
  private early: (string | ArrayBuffer)[] = [];
  private pressed = 0;
  private touched = 0;
  private lent = false;
  private later = 0;

  /* ── How a file is run ─────────────────────────────────────────────────── */
  kept(path = this.path): Kept {
    return (path && desk.ws?.ide.run?.[path]) || {};
  }
  keep(change: Partial<Kept>, path = this.path) {
    if (path && desk.ws)
      desk.set({ ide: { ...desk.ws.ide, run: { ...desk.ws.ide.run, [path]: { ...this.kept(path), ...change } } } });
  }
  option(change: Partial<RunOptions>, path = this.path) {
    this.keep(
      { options: Object.fromEntries(Object.entries({ ...this.kept(path).options, ...change }).filter(([, v]) => v)) },
      path,
    );
  }

  /* ── The connection ────────────────────────────────────────────────────── */
  private connect() {
    const id = desk.ws?.id;
    if (!id) return;
    clearTimeout(this.timer);
    this.id = id;
    const ws = (this.ws = socket(`/ws/run/${id}`));
    ws.binaryType = "arraybuffer";
    ws.onopen = () => {
      this.tries = 0;
      this.away = this.stopping = false;
      this.post.open(ws);
    };
    ws.onmessage = (e) => {
      if (this.ws !== ws) return;
      if (typeof e.data !== "string" || e.data.startsWith('{"replay"')) return this.pass(e.data);
      const m = JSON.parse(e.data);
      if (m.got) this.post.got(m.got);
      else if (m.state) this.hear(m.state);
      else if (m.shapes) emit("shapes", m.shapes);
      else if (m.curves) this.draw(m.curves);
      else if (m.built) {
        if (!this.busy) this.report(m.built.problems);
      } else if (m.error) {
        this.state = null;
        toast(m.error, { kind: "bad" });
      }
    };
    ws.onclose = () => {
      if (this.ws !== ws || desk.ws?.id !== id) return;
      this.away = this.busy;
      this.timer = window.setTimeout(() => this.connect(), Math.min(8000, 300 * 1.7 ** this.tries++));
    };
  }
  private leave() {
    const ws = this.ws;
    this.ws = null;
    this.id = "";
    ws?.close();
    clearTimeout(this.timer);
    this.state = null;
    this.problems = [];
    this.last = null;
    this.plots = null;
    this.tables = [];
    this.before = [];
    this.asked = "";
    this.early = [];
    this.post = new Post();
    this.away = this.stopping = false;
    this.sink?.clear();
  }
  private pass(data: string | ArrayBuffer) {
    if (this.sink) return this.sink.receive(data);
    if (typeof data === "string") this.early = [];
    this.early.push(data);
  }
  /** The output panel takes what the program prints. What came before it was ready is handed over. */
  attach(s: Sink) {
    this.sink = s;
    if (this.early.length) for (const d of this.early.splice(0)) s.receive(d);
    else if (this.state?.id && this.ws) {
      const ws = this.ws;
      this.connect();
      ws.close();
    }
    return () => {
      if (this.sink === s) this.sink = null;
    };
  }
  /** Another panel that shows the run takes the keys when the program asks for input. Its field stands in `[data-typist]`. */
  lend(focus: () => void) {
    this.typist = focus;
    if (this.lent && this.state?.waiting) focus();
    return () => {
      if (this.typist === focus) this.typist = null;
    };
  }
  private typist: (() => void) | null = null;
  send(m: object) {
    if ("do" in m || "in" in m) this.post.send(m);
    else if (this.ws?.readyState === 1) this.ws.send(JSON.stringify(m));
  }

  /** What was typed into each program the last time it ran, so that recording it does not ask again. */
  typed = new Map<string, string>();
  type(text: string) {
    const path = this.state?.path;
    if (!path || !this.busy) return;
    let s = this.typed.get(path) ?? "";
    for (const c of text.replace(/\x1b\[[\d;]*[~A-Za-z]/g, ""))
      if (c === "\x7f" || c === "\b") {
        if (s && !s.endsWith("\n")) s = s.slice(0, -1);
      } else if (c === "\r" || c === "\n") s += "\n";
      else if (c >= " " || c === "\t") s += c;
    this.typed.set(path, s.slice(-100_000));
  }

  /* ── Doing ─────────────────────────────────────────────────────────────── */
  /** `more`: options for this once. */
  async run(path = this.path, more?: Partial<RunOptions>) {
    if (!desk.ws) return;
    if (!path)
      return void toast(
        ide.active
          ? `${ide.active.split("/").pop()} is not something that runs. Open a program first.`
          : "Open a program to run it.",
      );
    const lang = langOf(path);
    const k = this.kept(path);
    const e = ide.editor;
    const s = lang === "sql" && path === ide.active ? e?.getSelection() : null;
    const m = e?.getModel();
    const only =
      s && m && !s.isEmpty() ? [m.getOffsetAt(s.getStartPosition()), m.getOffsetAt(s.getEndPosition())] : undefined;
    this.pressed = performance.now();
    this.last = path;
    this.typed.delete(path);
    this.state = { id: "", path, lang, phase: "building" };
    this.away = this.tries > 0;
    ide.unmark("run");
    const panel = more?.watch ? "kernel" : "output";
    if (ide.panel !== panel) ide.show(panel);
    await ide.saveAll();
    const [cols, rows] = this.sink?.size() ?? [80, 24];
    this.send({
      do: "run",
      request: {
        path,
        args: k.args,
        stdin: k.box ? (k.stdin ?? "") : undefined,
        options: k.options || more ? { ...$state.snapshot(k.options), ...more } : undefined,
      },
      cols,
      rows,
      only,
    });
  }
  stop() {
    this.stopping = this.away;
    this.send({ do: "stop" });
  }
  installing = $state(false);
  /** Gets the packages that the last run did not find, then runs the program again. */
  async install() {
    const { path, lang, missing, more = [] } = this.state!;
    this.installing = true;
    try {
      const names = [missing!, ...more];
      const at = { workspace: desk.ws!.id, path };
      if (lang === "python") await api.post("/python/add", { modules: names, ...at });
      else await api.post("/packages/add", { names, ...at });
      await this.run(this.state?.path);
    } catch (e) {
      fail(e);
    } finally {
      this.installing = false;
    }
  }
  /** What the last run did not find has come in another way. Nothing that the compiler said for want of it still holds. */
  came(names: string[]) {
    const s = this.state;
    const lacks = [s?.library, s?.missing, ...(s?.more ?? [])];
    if (!s || this.busy || !names.some((n) => lacks.includes(n))) return;
    const [missing, ...more] = lacks.slice(1).filter((n) => n !== undefined && !names.includes(n)) as string[];
    this.state = { ...s, library: undefined, missing, more: more.length ? more : undefined };
    if (!missing) this.report([]);
  }
  /** How far a library is that is being fetched. */
  library = $state("");
  /** Gets a header, a library or 32-bit C for the desk alone, then runs the program again. */
  async fetch(what: string) {
    this.library = "Looking for it";
    try {
      await getLibrary(what, (said) => (this.library = said));
      await this.run(this.state?.path);
    } catch (e) {
      fail(e);
    } finally {
      this.library = "";
    }
  }
  /** Puts a command to a prompt. You press Enter. */
  byHand(command: string) {
    return terminals.put(command);
  }
  /** The last figures drawn, and by what. They stay until the same program has run again. */
  plots = $state.raw<{ path: string; list: Plot[] } | null>(null);
  showPlots() {
    ide.openView("plots", { title: "Plots", beside: true, focus: false, load: () => import("./Plots.svelte") });
  }
  /** What it prints again and again with other numbers, and what earlier runs of it printed, the latest first. */
  tables = $state.raw<Table[]>([]);
  before = $state.raw<Before[]>([]);
  charts = $derived(charts(this.tables));
  private asked = "";
  private draw(more: (Table & { table: number; from: number; rows: (number | null)[][] })[]) {
    const tables = [...this.tables];
    for (const { table, from, rows, form, names, units } of more) {
      const now = rows.map((r) => r.map((n) => n ?? NaN));
      tables[table] = {
        form,
        names,
        units,
        rows: from ? [...(tables[table]?.rows.slice(0, from) ?? []), ...now] : now,
      };
    }
    this.tables = tables.filter(Boolean);
    if (this.charts.length) void this.recall();
  }
  /** Asks for the earlier runs once when the first curve appears, and again when this one is among them. */
  private async recall() {
    const s = this.state;
    const ws = desk.ws?.id;
    const turn = `${s?.id} ${s?.phase}`;
    if (!s?.id || !ws || this.asked === turn) return;
    this.asked = turn;
    const list = await api
      .get<Before[]>(`/run/${ws}/curves?path=${encodeURIComponent(s.path)}`)
      .catch(() => [] as Before[]);
    if (this.asked !== turn) return;
    this.before = list.map((b) => ({
      ...b,
      tables: b.tables.map((t) => ({ ...t, rows: t.rows.map((r) => r.map((n) => n ?? NaN)) })),
    }));
  }
  /** Puts the example database in, or takes everything out. */
  database(what: "bookshop" | "empty") {
    if (ide.panel !== "output") ide.show("output");
    this.send({ do: what, path: this.path, cols: this.sink?.size()[0] ?? 80 });
  }

  private hear(s: RunState) {
    const was = this.state;
    const fresh = was?.id !== s.id;
    this.state = s;
    this.last ??= s.path;
    if (s.plots) this.plots = { path: s.path, list: s.plots };
    else if (s.phase === "done" && s.path === this.plots?.path) this.plots = null;
    if (s.plots && !was?.plots && !fresh) this.showPlots();
    if (s.phase === "running" && (fresh || was?.phase !== "running")) this.began = performance.now();
    if (fresh) {
      ide.unmark("run");
      this.lent = false;
      this.tables = [];
      if (was?.path !== s.path) this.before = [];
      emit("running", s);
    }
    if (s.phase !== "building" && (fresh || s.problems !== was?.problems || s.phase !== was?.phase))
      this.report(s.problems ?? [], s.phase === "done" ? s : undefined);
    // A program that asks for input gets the keyboard, unless you have gone on typing somewhere else. Afterwards you have it back.
    if (
      s.waiting &&
      !was?.waiting &&
      !this.lent &&
      performance.now() - this.pressed < 4000 &&
      this.touched < this.pressed + 60
    ) {
      this.lent = true;
      if (this.typist) this.typist();
      else this.sink?.focus();
    }
    if (s.phase === "done" && (fresh || was?.phase !== "done")) {
      if (this.charts.length) void this.recall();
      emit("ran", s);
    }
    if (s.phase === "done" && this.lent) {
      this.lent = false;
      if (document.activeElement?.closest(".xterm, [data-typist]")) ide.editor?.focus();
    }
  }

  /* ── In the editor ─────────────────────────────────────────────────────── */
  /** What the last build said, whether it was for a run or for the tests. */
  report(list: Problem[], s?: RunState) {
    this.problems = list;
    ide.setProblems("build", list);
    const c = s?.crash;
    if (!c?.path || !c.line) return;
    ide.mark("run", c.path, [
      { line: c.line, whole: true, class: "crash" },
      {
        line: c.line,
        after: `${c.what}. ${c.why || ""}`.replaceAll("`", "").trim().slice(0, 180),
        afterClass: "crash-says",
      },
    ]);
  }
  /** Squiggles for what the compiler said. When a language server says the same, it is left to say it. */
  squiggle() {
    const m = ide.monaco;
    if (!m) return;
    const own = new Set(this.problems);
    const others = ide.problems.filter((p) => !own.has(p));
    const level = { error: 8, warning: 4, info: 2, hint: 1 };
    for (const model of m.editor.getModels()) {
      const path = ide.pathOf(model.uri);
      if (!path) continue;
      const lines = model.getLineCount();
      m.editor.setModelMarkers(
        model,
        "build",
        this.problems
          .filter((p) => p.path === path && p.line <= lines && !others.some((o) => echo(o, p)))
          .map((p) => ({
            severity: level[p.severity],
            message: p.message,
            source: p.source,
            code: p.code,
            startLineNumber: p.line,
            startColumn: p.column,
            endLineNumber: Math.min(p.endLine ?? p.line, lines),
            endColumn: p.endColumn ?? model.getLineMaxColumn(p.line),
            relatedInformation: p.notes
              ?.filter((n) => n.path && n.line)
              .map((n) => ({
                resource: ide.uri(n.path!),
                message: n.message,
                startLineNumber: n.line!,
                startColumn: n.column ?? 1,
                endLineNumber: n.line!,
                endColumn: (n.column ?? 1) + 1,
              })),
          })),
      );
    }
  }
  async fix(f: Fix) {
    const paths = [...new Set(f.edits.map((e) => e.path))];
    const first = f.edits[0];
    if (!first) return;
    await ide.open(first.path, { line: first.line, column: first.column });
    for (const p of paths) if (!ide.model(p)) await ide.open(p, { focus: false });
    for (const p of paths)
      ide.model(p)?.pushEditOperations(
        [],
        f.edits
          .filter((e) => e.path === p)
          .map((e) => ({
            range: { startLineNumber: e.line, startColumn: e.column, endLineNumber: e.endLine, endColumn: e.endColumn },
            text: e.text,
          })),
        () => null,
      );
  }

  listen() {
    addEventListener("pointerdown", () => (this.touched = performance.now()), true);
    addEventListener(
      "keydown",
      (e) => {
        if (!["Control", "Shift", "Alt", "Meta"].includes(e.key) && !(e.key === "Enter" && (e.ctrlKey || e.metaKey)))
          this.touched = performance.now();
      },
      true,
    );
    // Its last run goes with the workspace, at once: the next one has none of its files.
    on("desk", () => {
      if (this.id && this.id !== desk.ws?.id) this.leave();
    });
    on("ide", () => {
      if (this.id === desk.ws?.id) return;
      // The program was seen a moment ago, and Run may have been pressed since: that waits for the connection.
      if (this.id) this.leave();
      this.connect();
    });
    ide.onChange((path) => {
      if (this.state?.crash?.path === path) ide.unmark("run");
    });
    // Once a program has run, saving any of its files builds it again: its problems stay true, and the next Run has nothing to wait for.
    on("saved", ({ path }) => {
      const s = this.state;
      if (
        !s?.id ||
        this.busy ||
        !compiled.has(s.lang) ||
        !(path === s.path || s.files?.includes(path) || header.test(path)) ||
        (s.buildMs ?? 0) > 4000
      )
        return;
      clearTimeout(this.later);
      this.later = window.setTimeout(() => {
        const o = this.kept(s.path).options;
        if (!this.busy) this.send({ do: "build", request: { path: s.path, options: o && $state.snapshot(o) } });
      }, 120);
    });
    $effect.root(() => {
      $effect(() => {
        if (!desk.ws && this.id) this.leave();
      });
      $effect(() => {
        void this.problems;
        void ide.problems;
        void ide.tabs.length;
        void ide.active;
        this.squiggle();
      });
    });
  }
}
/** Whether two sources mean the same thing: clangd and gcc often do. */
export const echo = (a: Problem, b: Problem) =>
  a.path === b.path && a.line === b.line && a.severity === b.severity && Math.abs(a.column - b.column) < 24;
export const runner = new Runner();
