// One program under the debugger. The server does the work and finds the words; this keeps the breakpoints, remembers what
// is unfolded, and draws where the program stands in the editor.
import type * as M from "monaco-editor/editor/editor.api.js";
import type { Ask, DebugState, Go, Memory, Point, PointState, Shot, Tell, Value, View } from "../../../../shared/debug";
import { langOf } from "../../../../shared/syntax";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { socket } from "../../core/line";
import { fail, toast } from "../../core/toast.svelte";
import { atEnds } from "../../ide/ends";
import { ide } from "../../ide/ide.svelte";
import { runner } from "../run/run.svelte";

export const debugs = new Set(["c", "cpp", "rust", "zig", "python", "javascript", "typescript", "asm"]);
export type Line = { id: number; text: string; kind: "log" | "note" | "bad" | "asked"; value?: Value };
type Kept = {
  points?: Point[];
  watches?: string[];
  globals?: boolean;
  registers?: boolean;
  code?: boolean;
  library?: boolean;
};
type Sink = { write: (text: string, all: boolean) => void; size: () => [number, number]; focus: () => void };
type Asks = Ask extends infer A ? A : never;

class Debugger {
  state = $state.raw<DebugState>({ phase: "idle" });
  shot = $state.raw<Shot | null>(null);
  status = $state.raw<Record<string, PointState>>({});
  lines = $state.raw<Line[]>([]);
  away = $state(false);
  live = $derived(["building", "starting", "running", "stopped"].includes(this.state.phase));
  stopped = $derived(this.state.phase === "stopped" && !!this.shot);
  frame = $derived(this.shot?.frames[this.shot.frame]);
  slow = $state(false);
  private ws: WebSocket | null = null;
  private id = "";
  private n = 1;
  private waits = new Map<number, { ok: (r: any) => void; no: (e: Error) => void }>();
  private queue: string[] = [];
  private tries = 0;
  /** The line was cut in the middle, and what the server says first tells whether the program is still there. */
  private back = false;
  private timer = 0;
  private lag = 0;
  private sink: Sink | null = null;
  private early = "";
  private views: Record<string, Record<string, View>> = {};
  private line = 0;
  private seen = 0;

  /* ── What is kept with the workspace ───────────────────────────────────── */
  kept = $derived((desk.ws?.ide.debug ?? {}) as Kept);
  points = $derived(this.kept.points ?? []);
  watches = $derived(this.kept.watches ?? []);
  keep(change: Partial<Kept>) {
    if (desk.ws) desk.set({ ide: { ...desk.ws.ide, debug: { ...desk.ws.ide.debug, ...change } } });
  }
  private setPoints(points: Point[]) {
    this.keep({ points });
    this.draw();
    if (this.live) this.sync();
  }
  private sync() {
    void this.ask({ do: "points", list: $state.snapshot(this.points) as Point[] }).catch(() => {});
  }
  at(path: string, line: number) {
    return (
      this.points.find((p) => p.kind === "line" && p.path === path && (this.status[p.id]?.line ?? p.line) === line) ??
      this.points.find((p) => p.kind === "line" && p.path === path && p.line === line)
    );
  }
  toggle(path: string, line: number) {
    const old = this.at(path, line);
    this.setPoints(
      old
        ? this.points.filter((p) => p !== old)
        : [...this.points, { id: crypto.randomUUID().slice(0, 8), kind: "line", path, line }],
    );
  }
  put(p: Point) {
    this.setPoints([...this.points.filter((x) => x.id !== p.id), p]);
  }
  drop(p: Point) {
    this.setPoints(this.points.filter((x) => x.id !== p.id));
  }
  watch(expr: string) {
    expr = expr.trim();
    if (!expr || this.watches.includes(expr)) return;
    this.keep({ watches: [...this.watches, expr] });
    this.want();
  }
  unwatch(expr: string) {
    this.keep({ watches: this.watches.filter((w) => w !== expr) });
    this.want();
  }
  show(what: "globals" | "registers" | "code" | "library", on: boolean) {
    this.keep({ [what]: on });
    this.want();
  }

  /* ── The connection ────────────────────────────────────────────────────── */
  private connect() {
    const id = desk.ws?.id;
    if (!id || (this.ws && this.id === id && this.ws.readyState < 2)) return;
    clearTimeout(this.timer);
    this.id = id;
    let me = "";
    try {
      me = sessionStorage.getItem("ocsr:window") || crypto.randomUUID().slice(0, 8);
      sessionStorage.setItem("ocsr:window", me);
    } catch {}
    const ws = (this.ws = socket(`/ws/debug/${id}?window=${me}`));
    ws.onopen = () => {
      this.tries = 0;
      this.back = this.away;
      this.away = false;
      for (const m of this.queue.splice(0)) ws.send(m);
      if (!this.back) return;
      this.sync(); // the points and what is unfolded may have changed meanwhile
      this.want();
    };
    ws.onmessage = (e) => this.ws === ws && this.hear(JSON.parse(e.data));
    ws.onclose = () => {
      if (this.ws !== ws) return;
      this.ws = null;
      for (const w of this.waits.values()) w.no(new Error("Your machine is not answering."));
      this.waits.clear();
      this.queue = [];
      if (this.live) {
        this.away = true;
        this.timer = window.setTimeout(() => this.connect(), Math.min(6000, 300 * 1.7 ** this.tries++));
      }
    };
  }
  ask<T = any>(m: Asks): Promise<T> {
    this.connect();
    // A step that is made when the line is back, minutes after the key, surprises more than it helps.
    if (this.away) return Promise.reject(new Error("Your machine is not answering."));
    return new Promise((ok, no) => {
      const n = this.n++;
      this.waits.set(n, { ok, no });
      const s = JSON.stringify({ ...m, n });
      if (this.ws?.readyState === 1) this.ws.send(s);
      else this.queue.push(s);
    });
  }
  tell(m: Asks) {
    if (this.ws?.readyState === 1) this.ws.send(JSON.stringify(m));
  }
  private want() {
    if (this.ws)
      void this.ask({
        do: "want",
        views: this.views,
        watches: $state.snapshot(this.watches),
        globals: !!this.kept.globals,
        registers: !!this.kept.registers,
        code: !!this.kept.code,
        library: !!this.kept.library,
      }).catch(() => {});
  }
  private hear(m: Tell & { re?: number; ok?: any; error?: string }) {
    if (m.re) {
      const w = this.waits.get(m.re);
      this.waits.delete(m.re);
      if (m.error) w?.no(new Error(m.error));
      else w?.ok(m.ok);
      return;
    }
    if (m.say === "state") {
      const was = this.state.phase;
      const lost = this.back && m.state.phase === "idle";
      this.back = false;
      this.state = m.state;
      clearTimeout(this.lag);
      this.slow = false;
      if (m.state.phase === "running" || m.state.phase === "starting")
        this.lag = window.setTimeout(() => {
          this.slow = true;
          if (this.state.phase === "running") {
            this.shot = null;
            this.draw();
          }
        }, 250);
      if (lost) toast("Debugging has ended, because the desk was started again.");
      if (m.state.phase === "ended" || lost) {
        this.shot = null;
        this.status = {};
        this.draw();
        if (was !== "ended" && m.state.bad && m.state.title && ide.panel !== "debug")
          toast(m.state.title, { kind: "bad" });
      }
      if (m.state.waiting === "input") this.sink?.focus();
    } else if (m.say === "shot") {
      const fresh = m.shot.n !== this.seen;
      this.seen = m.shot.n;
      this.shot = m.shot;
      void this.go_(fresh);
      this.draw();
    } else if (m.say === "points") {
      this.status = Object.fromEntries(m.list.map((p) => [p.id, p]));
      this.draw();
    } else if (m.say === "out") {
      if (this.sink) this.sink.write(m.data, !!m.all);
      else this.early = m.all ? m.data : this.early + m.data;
    } else if (m.say === "log") this.log(m.text, m.kind);
  }
  log(text: string, kind: Line["kind"], value?: Value) {
    this.lines = [...this.lines.slice(-400), { id: ++this.line, text, kind, value }];
  }
  attach(s: Sink) {
    this.sink = s;
    if (this.early) {
      s.write(this.early, true);
      this.early = "";
    }
    return () => {
      if (this.sink === s) this.sink = null;
    };
  }

  /* ── Doing ─────────────────────────────────────────────────────────────── */
  /** `first`: stop at the first line, or never there. Left out: there when nothing else would stop it, neither a breakpoint nor
      the crash its last run ended with. */
  async launch(first?: boolean, path = runner.path ?? this.state.path) {
    if (!path || !debugs.has(langOf(path)))
      return void toast(
        path ? `${path.split("/").pop()} is not something the debugger can run.` : "Open a program to debug it.",
      );
    if (runner.state?.path === path && runner.state.crash) first ??= false;
    await ide.saveAll();
    if (ide.panel !== "debug") ide.show("debug");
    this.lines = [];
    this.shot = null;
    this.views = {};
    this.state = { phase: "building", path };
    const k = runner.kept(path);
    const { lesson: _, warnings: __, ...options } = k.options ?? {};
    this.connect();
    this.want();
    try {
      await this.ask({
        do: "launch",
        first,
        request: { path, args: k.args, stdin: k.box ? (k.stdin ?? "") : undefined, options: $state.snapshot(options) },
        points: $state.snapshot(this.points) as Point[],
        size: this.sink?.size(),
      });
    } catch (e: any) {
      this.state = { phase: "ended", path, title: "The debugger did not start", detail: e.message, bad: true };
    }
  }
  go(how: Go, instruction = false) {
    if (!this.stopped) return;
    void this.ask({ do: "go", how, instruction: instruction || undefined }).catch(fail);
  }
  pause() {
    void this.ask({ do: "pause" }).catch(fail);
  }
  stop() {
    void this.ask({ do: "stop" }).catch(fail);
  }
  async restart() {
    await ide.saveAll();
    this.lines = [];
    void this.ask({ do: "restart" }).catch(fail);
  }
  to(path: string, line: number) {
    if (this.stopped) void this.ask({ do: "to", path, line }).catch(fail);
  }
  jump(path: string, line: number) {
    if (this.stopped) void this.ask({ do: "jump", path, line }).catch(fail);
  }
  pick(o: { thread?: number; frame?: number }) {
    if (this.stopped) void this.ask({ do: "show", ...o }).then(() => this.go_(true), fail);
  }
  set(id: string, value: string) {
    return this.ask({ do: "set", id, value });
  }
  /** Unfolds a value, or changes how it is shown. By function, so that it is still so the next time round the loop. */
  view(v: Value, change: View) {
    const own = /^(locals|args|returned)\b/.test(v.id) ? (this.frame?.name ?? "*") : "*";
    const of = (this.views[own] ??= {});
    of[v.id] = { ...of[v.id], ...change };
    this.want();
  }
  viewOf(v: Value): View {
    return { ...this.views["*"]?.[v.id], ...this.views[this.frame?.name ?? ""]?.[v.id] };
  }
  async say(text: string) {
    text = text.trim();
    if (!text) return;
    this.log(text, "asked");
    try {
      const r = await this.ask<{ text?: string; value?: Value }>({ do: "console", text });
      if (r?.value) this.log("", "log", r.value);
      else if (r?.text) this.log(r.text, "log");
    } catch (e: any) {
      this.log(e.message, "bad");
    }
  }
  memory(at: string, offset: number, count: number) {
    return this.ask<Memory>({ do: "memory", at, offset, count });
  }

  /* ── In the editor ─────────────────────────────────────────────────────── */
  private async go_(move: boolean) {
    const f = this.frame;
    if (!f || !move) return;
    const to = f.path ?? f.file;
    if (to && f.line) await ide.open(to, { line: f.line, focus: false, preview: true, still: true }).catch(() => {});
    this.draw();
  }
  draw() {
    ide.unmark("points");
    ide.unmark("stopped");
    ide.unmark("values");
    const by = new Map<string, Point[]>();
    for (const p of this.points) if (p.kind === "line" && p.path) by.set(p.path, [...(by.get(p.path) ?? []), p]);
    for (const [path, list] of by)
      ide.mark(
        "points",
        path,
        list.map((p) => {
          const s = this.status[p.id];
          return {
            line: s?.line ?? p.line!,
            glyph: [
              "point",
              p.off ? "off" : "",
              s && !s.ok ? "lost" : "",
              p.log ? "says" : p.if || p.hits ? "asks" : "",
            ]
              .filter(Boolean)
              .join(" "),
            hover:
              s && !s.ok
                ? s.why || "This line has no code."
                : [p.if && `Stops when \`${p.if}\``, p.hits && `Stops the ${p.hits} time`, p.log && `Prints: ${p.log}`]
                    .filter(Boolean)
                    .join("\n\n") || undefined,
          };
        }),
      );
    const s = this.shot;
    if (!s || this.state.phase !== "stopped") return;
    const f = s.frames[s.frame];
    const to = f?.path ?? f?.file;
    if (!f || !to || !f.line) return;
    ide.mark("stopped", to, [
      {
        line: f.line,
        whole: true,
        class: s.frame === 0 ? (s.bad ? "stopped bad" : "stopped") : "stopped above",
        glyph: s.frame === 0 ? "here" : "caller",
        ruler: "--path",
      },
    ]);
    this.values(to, f.from ?? Math.max(1, f.line - 60), f.line, s.locals);
  }
  private values(path: string, from: number, line: number, rows: Value[]) {
    const m = ide.model(path);
    const known = new Map(rows.filter((r) => !r.remark).map((r) => [r.name, r.peek && !r.null ? r.peek : r.text]));
    if (m) ide.mark("values", path, atEnds(m, from, line, known));
  }
  private follow(m: M.editor.ITextModel) {
    const path = ide.pathOf(m.uri);
    if (!path) return;
    m.onDidChangeContent((e) => {
      const mine = this.points.filter((p) => p.kind === "line" && p.path === path);
      if (!mine.length || e.isFlush) return;
      let moved = false;
      const next = this.points.map((p) => {
        if (!mine.includes(p)) return p;
        let line = p.line!;
        for (const c of e.changes) {
          const gone = c.range.endLineNumber - c.range.startLineNumber;
          const came = c.text.split("\n").length - 1;
          if (gone === came) continue;
          if (
            c.range.startLineNumber < line ||
            (c.range.startLineNumber === line &&
              c.range.startColumn === 1 &&
              came > gone &&
              /^\s*$/.test(m.getLineContent(line).slice(0, 0)))
          )
            line =
              c.range.endLineNumber <= line
                ? line + came - gone
                : Math.max(c.range.startLineNumber, Math.min(line, c.range.startLineNumber + came));
        }
        if (line !== p.line) moved = true;
        return line === p.line ? p : { ...p, line: Math.max(1, line) };
      });
      if (moved) {
        this.keep({ points: next });
        if (!this.live) this.draw();
      }
    });
  }
  listen() {
    on("ide", () => {
      const m = ide.monaco;
      if (!m) return;
      if (this.id !== desk.ws?.id) {
        this.ws?.close();
        this.ws = null;
        this.id = "";
        this.state = { phase: "idle" };
        this.shot = null;
        this.lines = [];
        this.status = {};
      }
      this.draw();
      if (this.taught) return;
      this.taught = true;
      m.editor.getModels().forEach((x) => this.follow(x));
      m.editor.onDidCreateModel((x) => this.follow(x));
      this.hover(m);
    });
    ide.onGutter((line, path) => {
      if (path[0] === "/" || !debugs.has(langOf(path))) return false;
      this.toggle(path, line);
      return true;
    });
    ide.onMenu(({ path, line }) => (debugs.has(langOf(path)) && path[0] !== "/" ? this.menu(path, line) : []));
  }
  private taught = false;
  edit = $state.raw<Point | null>(null);
  /** Asks when to stop at a line, or what to print there. */
  shape(path: string, line: number, prints = false) {
    const p = this.at(path, line) ?? { id: crypto.randomUUID().slice(0, 8), kind: "line", path, line };
    this.edit = { ...p, ...(prints ? { log: p.log ?? "" } : {}) };
  }
  private menu(path: string, line: number) {
    const p = this.at(path, line);
    return [
      { label: p ? "Remove the breakpoint" : "Stop here (breakpoint)", keys: "F9", run: () => this.toggle(path, line) },
      {
        label: p?.if || p?.hits ? "Change its condition" : "Stop here only when…",
        keys: "Shift+F9",
        run: () => this.shape(path, line),
      },
      { label: "Print something here instead", run: () => this.shape(path, line, true) },
      ...(this.stopped
        ? [
            { label: "Run to this line", keys: "Mod+F10", run: () => this.to(path, line) },
            ...(this.state.can?.jump
              ? [{ label: "Go on from this line instead", run: () => this.jump(path, line) }]
              : []),
          ]
        : []),
    ];
  }
  /** Point at a name while the program stands still, and see what it holds. */
  private hover(m: typeof M) {
    m.languages.registerHoverProvider([...debugs], {
      provideHover: async (model, at) => {
        if (!this.stopped) return null;
        const line = model.getLineContent(at.lineNumber);
        const word = model.getWordAtPosition(at);
        if (!word) return null;
        let from = word.startColumn - 1;
        for (
          let m = /([A-Za-z_]\w*(?:\[[^\][]*\])*)(?:\.|->)$/.exec(line.slice(0, from));
          m;
          m = /([A-Za-z_]\w*(?:\[[^\][]*\])*)(?:\.|->)$/.exec(line.slice(0, from))
        )
          from = m.index;
        const expr = line.slice(from, word.endColumn - 1);
        const v = await this.ask<Value>({ do: "hover", expr }).catch(() => null);
        if (!v || v.remark) return null;
        const lang = langOf(model.uri.path);
        return {
          range: new m.Range(at.lineNumber, from + 1, at.lineNumber, word.endColumn),
          contents: [
            { value: "```" + lang + `\n${expr} = ${v.text}${v.peek ? "  " + v.peek : ""}\n` + "```" },
            { value: [v.type, v.changed && v.was ? `it was ${v.was}` : ""].filter(Boolean).join(" · ") },
          ],
        };
      },
    });
  }
}
export const dbg = new Debugger();
