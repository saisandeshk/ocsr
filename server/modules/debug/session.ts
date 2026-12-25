// One program being debugged, for one window. It outlives a dropped connection for a minute, never the server.
import { randomUUID } from "node:crypto";
import { mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";
import type { Ask, DebugState, Go, Point, PointState, Shot, Tell, Value } from "../../../shared/debug.ts";
import type { RunRequest } from "../../../shared/types.ts";
import { cache } from "../../config.ts";
import { Fail } from "../../http.ts";
import type { Start } from "../../python.ts";
import { ranHere } from "../../ran.ts";
import { build, NotBuilt, reached, type Built } from "./build.ts";
import type { Engine, Hooks, Look, Seen, Spot, Why } from "./engine.ts";
import { Gdb } from "./gdb.ts";
import { Node } from "./node.ts";
import { Python } from "./python.ts";
import { Screen, sweep, waiting } from "./screen.ts";
import { ending, unreached, why } from "./words.ts";

export type Tools = {
  python(file: string, dir: string, also: string[]): Promise<Start>;
  zig(): Promise<string>;
  linked?(systems: Iterable<string>): string[];
  debugpy(python: string): Promise<string>;
};

export class Session {
  state: DebugState = { phase: "idle" };
  private tell: (m: Tell) => void;
  private workspace: string;
  private dir: string;
  private tools: Tools;
  private busy: () => boolean;
  private engine?: Engine;
  private screen?: Screen;
  private built?: Built;
  private mark = "";
  private run = 0;
  private stopping = false;
  private size?: [number, number];
  private request?: RunRequest;
  private points: Point[] = [];
  private poll?: NodeJS.Timeout;
  private near = new Set<string>();
  private first?: boolean;
  private shot?: Shot;
  private n = 0;
  private reason?: Why;
  private last?: number;
  private once?: Point;
  /** How many of Rust's panics were seen on this screen. */
  private panics = 0;
  /** Whether it has stopped anywhere yet. */
  private halted = false;
  private libraries = false;
  private stepping?: Go;
  private leaving?: string;
  private want = { views: {} as Look["views"], watches: [] as string[], globals: false, registers: false, code: false };
  /** The text of every value at the stop it was last seen, by frame: that is what "changed" compares with. */
  private seen = new Map<string, { text: string; n: number; was?: string }>();

  constructor(o: { workspace: string; dir: string; tools: Tools; tell: (m: Tell) => void; busy: () => boolean }) {
    this.workspace = o.workspace;
    this.dir = o.dir;
    this.tools = o.tools;
    this.tell = o.tell;
    this.busy = o.busy;
  }
  get live() {
    return !!this.engine || this.state.phase === "building";
  }

  private set(s: Partial<DebugState> & { phase: DebugState["phase"] }) {
    this.state = { path: this.state.path, lang: this.state.lang, can: this.state.can, request: this.request, ...s };
    this.tell({ say: "state", state: this.state });
  }
  /** Everything a window that joins now has to know. */
  replay(tell: (m: Tell) => void) {
    tell({ say: "state", state: this.state });
    if (this.screen?.kept) tell({ say: "out", data: this.screen.kept, all: true });
    if (this.state.phase === "stopped" && this.shot) tell({ say: "shot", shot: this.shot });
  }

  async handle(a: Ask): Promise<unknown> {
    switch (a.do) {
      case "launch":
        this.points = a.points;
        this.size = a.size ?? this.size;
        this.request = a.request;
        this.first = a.first;
        return this.launch();
      case "restart":
        if (!this.request) throw new Fail(400, "Nothing has run yet.");
        return this.launch();
      case "stop":
        return this.stop();
      case "want": {
        const { do: _, library, ...want } = a;
        const before = JSON.stringify([
          this.want.watches,
          this.want.globals,
          this.want.registers,
          this.want.code,
          this.want.views,
        ]);
        Object.assign(this.want, want);
        if (library !== undefined && library !== this.libraries) {
          this.libraries = library;
          if (this.state.phase === "stopped") await this.engine?.library(library);
        }
        if (
          this.state.phase === "stopped" &&
          before !==
            JSON.stringify([this.want.watches, this.want.globals, this.want.registers, this.want.code, this.want.views])
        )
          await this.look(this.spot());
        return;
      }
      case "points":
        this.points = a.list;
        return this.sync();
      case "input":
        this.screen?.write(a.data);
        return;
      case "size":
        this.size = [a.cols, a.rows];
        this.screen?.resize(a.cols, a.rows);
        return;
      case "pause":
        if (this.state.phase === "running") await this.engine!.pause();
        return;
    }
    const e = this.engine;
    if (!e || this.state.phase !== "stopped") throw new Fail(409, "The program is not paused.");
    const at = this.spot();
    switch (a.do) {
      case "go":
        return this.go(() => e.go(a.how, a.thread ?? at.thread, a.instruction), a.how);
      case "to":
        this.once = { id: "once", kind: "line", path: a.path, line: a.line };
        {
          const [s] = (await this.sync()).filter((x) => x.id === "once");
          if (!s?.ok) {
            this.once = undefined;
            await this.sync();
            throw new Fail(400, "The program has no code on that line.");
          }
        }
        return this.go(() => e.go("continue", at.thread), "continue");
      case "jump":
        await e.jump(a.path, a.line, { thread: at.thread });
        this.reason = { kind: "jump" };
        this.n++;
        return this.look({ thread: at.thread });
      case "show":
        return this.look(
          {
            thread: a.thread ?? at.thread,
            frame: a.thread !== undefined && a.thread !== at.thread ? a.frame : (a.frame ?? at.frame),
          },
          a.depth,
        );
      case "hover":
        return e.hover(a.expr, at, a.views ?? {});
      case "set":
        await e.set(a.id, a.value, at);
        return this.look(at);
      case "console": {
        const n = this.n;
        const r = await e.console(a.text, at, a.views ?? {});
        if (this.state.phase === "stopped" && this.n === n) await this.look(at);
        return r;
      }
      case "memory":
        return e.memory(a.at, a.offset, a.count, at);
      case "source":
        return { text: this.source(a.file) };
    }
  }
  private spot(): Spot {
    return this.shot ? { thread: this.shot.thread, frame: this.shot.frame } : {};
  }
  private source(file: string) {
    if (!this.shot?.frames.some((f) => f.file === file)) throw new Fail(400, "That file is not part of what is shown."); // only files the debugger itself pointed at
    try {
      if (statSync(file).size < 4 << 20) return readFileSync(file, "utf8");
    } catch {
      /* it was compiled on another machine */
    }
    throw new Fail(404, `The source of ${file.split("/").pop()} is not on this machine.`);
  }

  private async launch() {
    ranHere(this.dir);
    this.close();
    const run = ++this.run;
    const r = this.request!;
    this.seen.clear();
    this.shot = undefined;
    this.once = undefined;
    this.last = undefined;
    this.stopping = false;
    this.state = { phase: "building" };
    this.tell({ say: "out", data: "", all: true });
    this.set({ phase: "building", path: r.path });
    let built: Built;
    try {
      built = await build(this.workspace, this.dir, r, this.tools);
    } catch (e: any) {
      if (run !== this.run) return;
      if (e instanceof NotBuilt)
        this.tell({ say: "out", data: e.output.replace(/\r?\n/g, "\r\n").replaceAll(this.dir + "/", ""), all: true });
      else if (!(e instanceof Fail)) console.error(e);
      this.set({
        phase: "ended",
        title: e instanceof NotBuilt ? e.message : "This cannot be debugged",
        detail: e instanceof NotBuilt ? undefined : e.message,
        bad: true,
      });
      return;
    }
    if (run !== this.run) return;
    this.built = built;
    this.near = reached(built, this.dir);
    this.mark = randomUUID();
    this.panics = 0;
    this.halted = false;
    const screen = (this.screen = new Screen(
      this.size,
      (data) => this.screen === screen && this.tell({ say: "out", data }),
    ));
    screen.full = this.busy;
    const mine =
      <A extends unknown[]>(f: (...a: A) => void) =>
      (...a: A) => {
        if (run === this.run) f(...a);
      }; // a debugger that was replaced has nothing more to say
    const hooks: Hooks = {
      stopped: mine((w) => void this.stopped(w).catch((e) => run === this.run && this.note(e.message, "bad"))),
      ended: mine((e) => this.ended(e)),
      log: mine((text, kind, id) => text && this.tell({ say: "log", text, kind, id })),
      points: mine((list) => this.tell({ say: "points", list: this.ours(list) })),
    };
    const engine = (this.engine =
      built.kind === "native"
        ? new Gdb(hooks, built.lang)
        : built.kind === "python"
          ? new Python(hooks, this.tools)
          : new Node(hooks));
    this.set({ phase: "starting", lang: built.lang, can: engine.can });
    let stdin: string | undefined;
    if (r.stdin !== undefined) {
      const d = join(cache, "debug", this.workspace);
      mkdirSync(d, { recursive: true });
      stdin = join(d, `input-${this.mark}.txt`);
      writeFileSync(stdin, r.stdin);
    }
    const env = Object.fromEntries(
      Object.entries({
        ...process.env,
        TERM: "xterm-256color",
        COLORTERM: "truecolor",
        ...built.env,
        OCSR_DEBUG: this.mark,
        OCSR_WORKSPACE: this.workspace,
      }).filter(
        ([k, v]) => v !== undefined && !/^(OCSR_(HOME|CACHE|PORT)|NODE_OPTIONS|INVOCATION_ID|JOURNAL_STREAM)$/.test(k),
      ),
    ) as Record<string, string>;
    const points = this.stops.filter((p) => p.kind !== "data" || p.lasting);
    const start = this.first ?? !points.some((p) => this.expects(p));
    try {
      await engine.start({ built, screen, first: start, stdin, dir: this.dir, env, points, library: this.libraries });
      if (run === this.run && this.state.phase === "starting") this.running();
    } catch (e: any) {
      if (run !== this.run) return;
      this.close();
      this.set({ phase: "ended", title: "The debugger did not start", detail: e.message, bad: true });
      if (!(e instanceof Fail)) console.error(e);
    }
  }

  /** Whether the program is to stop there. A breakpoint in some other program is no reason to run past the reader. */
  private expects(p: Point) {
    if (p.off || p.log || p.kind === "exception") return false;
    return p.kind !== "line" || this.near.has(join(this.dir, p.path!));
  }
  private running() {
    this.set({ phase: "running" });
    clearInterval(this.poll);
    let same = 0;
    let was: DebugState["waiting"];
    // Once it has been quiet for a moment, find out why: it may be waiting for its reader.
    this.poll = setInterval(() => {
      const pid = this.engine?.pid();
      const now = pid && this.state.phase === "running" ? waiting(pid, this.screen!.path) : undefined;
      same = now === was ? same + 1 : 0;
      was = now;
      const say = now === "input" ? (same >= 1 ? now : undefined) : now === "threads" && same > 8 ? now : undefined;
      if (say !== this.state.waiting) this.set({ phase: "running", waiting: say });
    }, 150);
  }
  private async go(f: () => Promise<unknown>, how: Go) {
    const rows = this.shot?.frames;
    this.last = this.shot?.thread;
    this.stepping = how;
    this.leaving = (rows?.find((x) => x.mine) ?? rows?.[0])?.name;
    this.running();
    try {
      await f();
    } catch (e) {
      if (this.state.phase === "running") {
        clearInterval(this.poll);
        this.set({ phase: "stopped" });
        this.tell({ say: "shot", shot: this.shot! });
      }
      throw e;
    }
  }

  private async stopped(w: Why) {
    clearInterval(this.poll);
    this.screen?.flush();
    this.reason = w;
    this.n++;
    const run = this.run;
    const e = this.engine!;
    const panic = this.stops.find((p) => p.kind === "exception" && p.name === "panic");
    const how = this.stepping;
    this.stepping = undefined;
    if (w.kind === "step" && how === "out") w.out = this.leaving;
    if (this.once) {
      this.once = undefined;
      if (w.kind === "point" && w.points?.every((p) => p === "once")) this.reason = { ...w, kind: "step" };
      void this.sync().catch(() => {});
    }
    if (panic && w.points?.includes(panic.id)) {
      // Rust has just printed why. That may still be on its way through the terminal.
      const said = () => [...(this.screen?.kept ?? "").matchAll(/panicked at [^\r\n]*:\r?\n([^\r\n]+)\r?\n/g)];
      for (let i = 0; i < 50 && said().length <= this.panics; i++) await new Promise((r) => setTimeout(r, 10));
      this.panics = said().length;
      w.message = said().at(-1)?.[1];
    }
    const seen = await e.look({ ...this.want, thread: w.thread, depth: 40 });
    if (run !== this.run || this.engine !== e) return;
    // Stepping past the end of main lands in the C library, where there is nothing to see. Let the program finish.
    if (w.kind === "step" && how && !seen.deeper && !seen.frames.some((f) => f.mine)) {
      this.running();
      return void (await e.go("continue", w.thread));
    }
    this.state = { ...this.state, phase: "stopped", waiting: undefined };
    this.halted = true;
    this.show(seen);
    if (w.gone) this.points = this.points.filter((p) => p.lasting || !w.points?.includes(p.id));
  }
  private async look(at: Spot, depth = Math.max(40, this.shot?.frames.length ?? 0)) {
    const n = this.n;
    const seen = await this.engine!.look({ ...this.want, ...at, depth });
    if (n === this.n && this.state.phase === "stopped") this.show(seen);
  }

  /** Marks what changed, makes paths the workspace's own, finds the words, and sends it. */
  private show(seen: Seen) {
    const { key, points, ...rest } = seen;
    const n = this.n;
    const compare = (rows: Value[], scope: string) => {
      for (const r of rows) {
        const id = scope + r.id;
        const text = r.remark ? "" : r.text + (r.peek ?? "") + (r.note ?? "");
        const old = this.seen.get(id);
        if (!old || old.n !== n)
          this.seen.set(id, { text, n, was: old && old.text && text && old.text !== text ? old.text : undefined });
        const now = this.seen.get(id)!;
        if (now.text !== text) now.text = text;
        if (now.was !== undefined) {
          r.changed = true;
          r.was = now.was;
        }
        if (r.inside) compare(r.inside, scope);
      }
    };
    if (this.seen.size > 20_000) for (const [k, v] of this.seen) if (v.n < n - 1) this.seen.delete(k);
    compare(rest.locals, key + "|");
    compare(rest.watches, "");
    if (Array.isArray(rest.globals)) compare(rest.globals, "");
    if (rest.registers) compare(rest.registers, rest.frame ? key : "");
    const own = (p?: string) => (p?.startsWith(this.dir + "/") ? relative(this.dir, p) : undefined);
    const frames = rest.frames.map((f) => {
      const path = own(f.path);
      return { ...f, mine: f.mine && !!path, path, file: path ? undefined : f.path };
    });
    const threads = rest.threads.map((t) => ({ ...t, path: own(t.path) }));
    this.shot = {
      ...rest,
      n,
      frames,
      threads,
      ...(rest.code ? { code: { ...rest.code, path: own(rest.code.path ?? undefined) } } : {}),
      ...why(this.reason ?? { kind: "pause" }, seen, this.stops, this.last, this.screen?.kept),
    };
    this.tell({ say: "state", state: this.state });
    this.tell({ say: "shot", shot: this.shot });
    if (points) this.tell({ say: "points", list: this.ours(points) });
  }
  /** Where the program stops: what was asked for, and always the failure nobody handles. */
  private get stops(): Point[] {
    const name = this.engine?.always;
    if (!name || this.points.some((p) => p.kind === "exception" && p.name === name)) return this.points;
    return [...this.points, { id: name, kind: "exception", name }];
  }
  private async sync() {
    if (!this.engine || !["running", "stopped"].includes(this.state.phase)) return [];
    const list = await this.engine.points(
      this.once ? [...this.stops, this.once] : this.stops,
      this.state.phase === "stopped" ? this.spot() : {},
    );
    this.tell({ say: "points", list: this.ours(list) });
    return list;
  }
  /** What became of each breakpoint. One that belongs to another program did not fail: it waits for its own. */
  private ours(list: PointState[]) {
    return list.filter(
      (s) =>
        s.id !== "once" &&
        (s.ok ||
          !this.points.some((p) => p.id === s.id && p.kind === "line" && !this.near.has(join(this.dir, p.path!)))),
    );
  }
  private note(text: string, kind: "note" | "bad") {
    this.tell({ say: "log", text, kind });
  }

  private ended(e: { code: number | null; signal?: string | null }) {
    this.finish();
    const end = ending(e, this.stopping, this.screen?.kept);
    // A program that runs past all of its breakpoints looks as if the debugger did not work.
    const passed = this.halted || end.bad || this.stopping ? [] : this.points.filter((p) => this.expects(p));
    this.set({ phase: "ended", ...end, ...(passed.length && { detail: unreached(passed, this.state.path) }) });
  }
  private stop() {
    if (this.state.phase === "idle" || this.state.phase === "ended") return;
    this.stopping = true;
    const building = !this.engine;
    this.close();
    if (building) this.run++;
    this.set({ phase: "ended", title: "Stopped" });
  }
  private finish() {
    clearInterval(this.poll);
    const e = this.engine;
    const m = this.mark;
    this.engine = undefined;
    this.screen?.flush();
    e?.end();
    if (m) {
      sweep(m);
      setTimeout(() => sweep(m), 300).unref();
    }
    const s = this.screen;
    setTimeout(() => s?.close(), 50);
  }
  /** Ends everything that belongs to the program: the debugger, the program, its children. */
  close() {
    this.run++;
    if (this.engine) this.finish();
  }
}
