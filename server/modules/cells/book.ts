// The cells of one file: what each gave, which run and which wait, the session they run in, and the windows that watch.
// The windows say which cells there are and what they are called; what they gave is known here, so it is there again after
// a reload, a lost connection, or in a second window.
import { createHash } from "node:crypto";
import { dirname, join } from "node:path";
import type { WebSocket } from "ws";
import {
  align,
  printOf,
  translate,
  type Asks,
  type Call,
  type CellState,
  type Change,
  type Control,
  type Facts,
  type Failure,
  type Known,
  type Named,
  type Output,
  type Page,
  type Said,
  type SessionState,
  type Shown,
  type Wrong,
} from "../../../shared/cells.ts";
import type { About, Answer, Question } from "../../../shared/know.ts";
import type { Shape } from "../../../shared/types.ts";
import { root } from "../../config.ts";
import { Fail } from "../../http.ts";
import { ranHere } from "../../ran.ts";
import { markdown } from "../lsp/python/docstring.ts";
import { usualFirst } from "../lsp/python/popular.ts";
import { shapesIn } from "../run/shapes.ts";
import { size } from "../run/tty.ts";
import type { Report } from "../run/guard.ts";
import { Controls, controlsIn, kept, type Move } from "./controls.ts";
import { files } from "./files.ts";
import { Kernel } from "./kernel.ts";
import { plain as sayings, type Notebook, type Result } from "./notebook.ts";
import { Paper } from "./paper.ts";
import { opened, saved } from "./saved.ts";
import type { Store } from "./store.ts";

export type Host = {
  store: Store;
  /** Forgets the pictures that nothing shows any more. */ tidy(): void;
  /** Which Python runs a file, by what it imports. */ python(
    dir: string,
    workspace: string,
    text: string,
  ): Promise<string>;
  /** Where `pip install` goes from a Python. */ pip(exe: string, version: string): Promise<object>;
  /** Packages came or went, here. */ packages(paths: string[]): void;
  /** Where a session finds modules besides the usual places. */ path(workspace: string, paths: string[]): void;
  /** Whether a missing module can be added with one click. */ offers(module: string): boolean;
  /** Where a running Python finds what was added since it began. */ site(version: string): string | undefined;
};

const BEAT = 40; // ms between two messages about what changed
const MANY = 300; // outputs of one cell
const KEPT = 100; // cells that were deleted, in case it is undone
// An interrupt that hits os.system() is lost: it is repeated, and then ending the session is offered.
const TRIES = 4;
const AGAIN = 400; // ms
const SOON = 250; // ms; what was cleared stays so long, for what follows to take its place without a flash
const SLOW = 400; // ms; what a control set going and is not done by then is shown as a cell that runs
const CALM = 1000; // ms after the last control was moved
// ms; who writes waits no longer for what the session knows of names, as others have a list as well. What only the session can say, a
// key, what a name is now, may come a moment later: it is asked once, and without an answer there would be nothing at all.
const PROMPT = 100;
const ALONE = 600;

type Out = Paper | Output;
export class Cell {
  id: string;
  /** What it is, as `keyOf` says it. */ key: string;
  facts: Facts = {};
  outputs: Out[] = [];
  /** The next output takes the place of all there are. */ wipe = false;
  /** What was shown under a name, to be shown again in its place. */ named = new Map<string, Output>();
  later = new Map<string, Shown>();
  /** What it ran last, line by line. */ lines: string[] = [];
  /** Not yet told to the windows. */ news = { facts: false, at: new Set<Out>() };
  /** Its results are not those in the file any more. */ ran = false;
  /** A short name for the results it has in the file. */ saw = "";
  /** What went wrong when a control was moved: gone when the next move goes well. */ fault: Failure | null = null;
  constructor(id: string, key: string) {
    this.id = id;
    this.key = key;
  }
  state(): CellState {
    return { id: this.id, facts: this.facts, outputs: this.outputs.map(plain) };
  }
}
const plain = (o: Out): Output => (o instanceof Paper ? o.all() : o);
const short = (r: Result) => createHash("sha1").update(String(r.n)).update(sayings(r.outputs)).digest("base64url");

class Window {
  ws: WebSocket;
  /** Its names for cells that have another here. */ names = new Map<string, string>();
  wants = false;
  /** It has got all there is. Before, it could make nothing of what is new. */ told = false;
  /** Cells and controls it has not heard the last of, because it could not keep up. */ behind = new Set<string>();
  /** Its last move that is known here, and the last it knows to be. */ moved = 0;
  heard = 0;
  constructor(ws: WebSocket) {
    this.ws = ws;
  }
  say(m: Said) {
    if (this.ws.readyState === 1) this.ws.send(JSON.stringify(m));
  }
}

export class Book {
  workspace: string;
  /** In the workspace. */ path: string;
  private dir: string;
  private host: Host;
  cells: Cell[] = [];
  gone: Cell[] = [];
  state: SessionState = { phase: "none" };
  names: Named[] = [];
  used = Date.now();
  /** Runs after a cell has ended or was cleared: a notebook keeps its results. */ onResults: () => void = () => {};
  /** The time of the file when it was last read or written here, and each time that only results went into it. */
  at = 0;
  wrote = new Map<number, number>();
  /** What a notebook is written in, when that is not Python. */ private foreign = "";
  private windows = new Set<Window>();
  private kernel: Kernel | null = null;
  private queue: { cell: Cell; source: string; before: Facts }[] = [];
  private running: Cell | null = null;
  private last: Cell | null = null;
  private runs = new Map<number, Cell>();
  private n = 0;
  private touched = new Set<Cell>();
  private timer?: NodeJS.Timeout;
  private patience?: NodeJS.Timeout;
  private pages = new Map<number, (m: any) => void>();
  private questions = new Map<number, (a: Answer | null) => void>();
  /** Questions it has not answered in time. Until it does it is asked nothing more. */ private late =
    new Set<number>();
  /** Where it stood when it last said so: paths begin there. */ private where = "";
  /** The window that ran something last: what a cell asks with `name?` is shown there. */ private asker?: Window;
  private asked = 0;
  private controls: Controls;
  /** Somebody moved a control, and Python does what hangs on it. `cell` shows the control. */
  private turning: { cell: Cell | null; before: Facts; began: number; slow?: NodeJS.Timeout; wrong?: boolean } | null =
    null;
  /** Controls that the windows know to wait. */ private waits = "";
  private calm?: NodeJS.Timeout;
  private swept = 0;

  constructor(workspace: string, dir: string, path: string, host: Host) {
    this.workspace = workspace;
    this.dir = dir;
    this.path = path;
    this.host = host;
    this.controls = new Controls({
      store: host.store,
      stir: () => this.stir(),
      free: () => !!this.kernel?.pid && !this.running && !this.turning && !this.queue.length,
      watched: () => this.watched,
      turn: (m) => this.turn(m),
      place: (c, o) => this.place(c, o),
      print: (c, err, text) => this.write(c, err, text),
      empty: (c) => this.empty(c),
      close: (id) => this.unshow(id),
    });
  }
  get alive() {
    return !!this.kernel;
  }
  get watched() {
    return this.windows.size > 0;
  }
  /** Every place where something is shown: cells, and the Outputs in them. */
  private get places(): Cell[] {
    return [...this.cells, ...this.gone, ...this.controls.sheets.values()];
  }
  /** Everything shown here that is in the store. */
  *refs(): Iterable<string> {
    yield* this.controls.refs();
    for (const c of this.places) {
      yield* Object.values(c.facts.files ?? {});
      for (const o of c.outputs)
        if (!(o instanceof Paper) && o.t === "show")
          for (const d of [...Object.values(o.data), o.dark, o.live, o.script])
            if (d && typeof d === "object") yield d.ref;
    }
  }

  /* ── Windows ─────────────────────────────────────────────────────────── */

  /** Where its file was taken from: pictures beside it are still there. */ from?: string;
  watch(ws: WebSocket) {
    const w = new Window(ws);
    this.windows.add(w);
    ws.on("message", (b) => {
      this.used = Date.now();
      try {
        this.hear(w, JSON.parse(String(b)));
      } catch (e: any) {
        if (!(e instanceof Fail)) console.error(e);
        w.say({ fail: e.message });
      }
    });
    ws.on("close", () => {
      this.windows.delete(w);
      this.used = Date.now();
    });
  }
  tell(m: Said) {
    for (const w of this.windows) w.say(m);
  }
  private hear(w: Window, m: Asks) {
    if (m.do === "cells") this.sync(w, m.cells, m.first);
    else if (m.do === "run") {
      this.asker = w;
      this.run(m.cells.map((c) => ({ cell: this.find(w, c.id), source: String(c.source) })));
    } else if (m.do === "know") void this.know(m.ask).then((a) => w.say({ knows: { n: m.n, a } }));
    else if (m.do === "stop") this.stop();
    else if (m.do === "end") this.end();
    else if (m.do === "clear") this.clear(m.ids.map((id) => this.find(w, id)));
    else if (m.do === "answer") this.answer(String(m.text));
    else if (m.do === "move") {
      w.moved = Number(m.n);
      this.controls.night = !!m.night;
      this.controls.move({ id: String(m.id), ...(m.state ? { state: m.state } : { content: m.content ?? {} }) });
    } else if (m.do === "names") {
      w.wants = m.on;
      if (m.on) this.look(w);
    }
  }
  private find(w: Window, id: string): Cell {
    id = w.names.get(id) ?? id;
    const c = this.cells.find((c) => c.id === id) ?? this.gone.find((c) => c.id === id);
    if (!c) throw new Fail(404, "That cell is not known here.");
    return c;
  }
  /** A window says which cells there are. Those it has no name of ours for are found by what is in them. */
  sync(w: Window, list: Known[], first = false) {
    const all = [...this.cells, ...this.gone];
    const by = new Map(all.map((c) => [c.id, c]));
    const used = new Set<Cell>();
    const now = list.map((k) => {
      const c = by.get(w.names.get(k.id) ?? k.id);
      if (!c || used.has(c)) return null;
      used.add(c);
      if (k.key !== undefined) c.key = k.key;
      return c;
    });
    const fresh = list.map((_, i) => i).filter((i) => !now[i]);
    const free = all.filter((c) => !used.has(c));
    const to = first
      ? align(free.map((c) => c.key), fresh.map((i) => list[i].key ?? "")) // prettier-ignore
      : fresh.map((i) => free.findLastIndex((c) => c.key === list[i].key));
    const same: Record<string, string> = {};
    fresh.forEach((i, j) => {
      const c = free[to[j]];
      if (c && !used.has(c)) {
        used.add(c);
        now[i] = c;
        if (list[i].key !== undefined) c.key = list[i].key!;
        w.names.set(list[i].id, c.id);
        same[list[i].id] = c.id;
      } else now[i] = new Cell(list[i].id, list[i].key ?? "");
    });
    const before = this.cells;
    this.cells = now as Cell[];
    const kept = new Set(this.cells);
    this.gone = [...this.gone, ...before].filter((c) => !kept.has(c)).slice(-KEPT);
    if (first) {
      w.told = true;
      w.say({
        same,
        ...(this.from ? { from: this.from } : {}),
        all: [
          ...this.cells.filter((c) => c.facts.phase || c.facts.files || c.outputs.length),
          ...this.controls.sheets.values(),
        ].map((c) => c.state()),
        controls: Object.fromEntries(this.controls.all),
        waits: this.waits ? this.waits.split(" ") : [],
        session: this.state,
        now: Date.now(),
      });
    } else if (fresh.length)
      w.say({ same, cells: this.cells.filter((c) => Object.values(same).includes(c.id)).map(whole) });
    // A player rests when nobody looks.
    if (first) this.controls.next();
  }

  /* ── The file of a notebook ──────────────────────────────────────────── */

  get file() {
    return join(this.dir, this.path);
  }
  /** Takes the results from the file, but for cells that gave others since. */
  fill(nb: Notebook) {
    this.foreign = nb.foreign && String(nb.metadata.kernelspec?.display_name ?? nb.foreign.slice(1));
    const all = [...this.cells, ...this.gone];
    const to = align(
      all.map((c) => c.key),
      nb.cells.map((c) => c.key),
    );
    const cells = nb.cells.map((s, i) => {
      if (to[i] >= 0) return all[to[i]];
      const c = new Cell(Math.random().toString(36).slice(2, 12), s.key);
      this.gone.push(c); // until a window says that it is there
      return c;
    });
    const results = nb.cells.map((s): Result => ({ outputs: s.outputs, n: s.value("execution_count") ?? null }));
    const by = new Map(results.map((r, i) => [r.n, cells[i].id]));
    const number = (n: number) => by.get(n);
    const read: Out[] = [];
    cells.forEach((c, i) => {
      const saw = short(results[i]);
      const files = nb.cells[i].kind !== "code" && !c.facts.files && nb.cells[i].value("attachments");
      if (files) {
        c.facts = { files: Object.fromEntries(Object.entries(files).flatMap(([name, d]) => this.picture(name, d))) };
        this.touch(c);
      }
      if (nb.cells[i].kind !== "code" || c.ran || c.saw === saw || c.facts.phase === "waiting" || c === this.running)
        return;
      const { outputs, n } = results[i];
      c.saw = saw;
      c.outputs = opened(outputs, this.host.store, number);
      read.push(...c.outputs);
      c.named.clear();
      const phase = c.outputs.some((o) => !(o instanceof Paper) && o.t === "error") ? "failed" : "done";
      c.facts = n !== null || outputs.length ? { phase, n, ran: printOf(nb.cells[i].source) } : {};
      c.outputs.forEach((o) => this.touch(c, o));
      this.touch(c);
    });
    this.controls.restore(kept(nb.metadata, controlsIn(read), this.host.store, number));
  }
  /** A picture that a notebook keeps beside a text cell. */
  private picture(name: string, data: unknown): [string, string][] {
    const [type, text] = Object.entries(data ?? {}).find(([k, v]) => /^image\/[\w.+-]+$/.test(k) && v) ?? [];
    return type ? [[name, this.host.store.put(type, Buffer.from([text].flat().join(""), "base64")).ref]] : [];
  }
  /** What was run since the file was last written, for the cells of a text. `done`: it is in the file now. */
  results(keys: string[]) {
    const to = align(
      this.cells.map((c) => c.key),
      keys,
    );
    const by = new Map<number, Result>();
    const took: [Cell, string][] = [];
    const number = (id: string) => this.cells.find((c) => c.id === id)?.facts.n;
    to.forEach((i, j) => {
      const c = this.cells[i];
      if (!c?.ran || c === this.running || c.facts.phase === "waiting") return;
      const n = c.facts.n ?? null;
      const shown = controlsIn(c.outputs);
      const r: Result = { outputs: saved(c.outputs, this.host.store, n, number), n };
      if (shown.length) r.controls = this.controls.saved(shown, (s) => saved(s.outputs, this.host.store, null, number));
      by.set(j, r);
      took.push([c, short(r)]);
    });
    return { by, done: () => took.forEach(([c, saw]) => ((c.ran = false), (c.saw = saw))) };
  }

  /* ── What changed, a few times a second ──────────────────────────────── */

  private touch(c: Cell, o?: Out) {
    if (o) c.news.at.add(o);
    else c.news.facts = true;
    this.stir(c);
  }
  private stir(c?: Cell) {
    if (c) this.touched.add(c);
    this.timer ??= setTimeout(() => this.flush(), BEAT);
  }
  private flush() {
    clearTimeout(this.timer);
    this.timer = undefined;
    const cells = [...this.touched].map((c) => changes(c));
    this.touched.clear();
    const controls = this.controls.news;
    this.controls.news = {};
    const waits = this.running || this.turning?.cell?.facts.phase === "running" ? this.controls.waiting.join(" ") : "";
    const names = [...cells.map((c) => c.id), ...Object.keys(controls)];
    const news: Said = {
      ...(cells.length ? { cells } : {}),
      ...(Object.keys(controls).length ? { controls } : {}),
      ...(waits !== this.waits ? { waits: waits ? waits.split(" ") : [] } : {}),
    };
    this.waits = waits;
    const text = Object.keys(news).length ? JSON.stringify({ ...news, now: Date.now() } satisfies Said) : "";
    let slow = false;
    for (const w of this.windows) {
      if (w.ws.readyState !== 1 || !w.told) continue;
      // What follows knows of its moves up to this one.
      if (text && w.heard !== w.moved) w.say({ heard: (w.heard = w.moved) });
      // A window at the end of a thin line gets the last of what it missed, not everything on the way there.
      if (w.ws.bufferedAmount > (w.behind.size ? 64 << 10 : 1 << 20)) {
        for (const id of names) w.behind.add(id);
        slow = true;
      } else if (w.behind.size) {
        for (const id of names) w.behind.add(id);
        w.say({ ...news, ...this.missed(w.behind), now: Date.now() });
        w.behind.clear();
      } else if (text) w.ws.send(text);
    }
    // What is much takes longer to draw than to say.
    if (slow || text.length > 64 << 10)
      this.timer = setTimeout(() => this.flush(), slow ? 200 : Math.min(400, BEAT + text.length / 1000));
  }
  private missed(names: Set<string>): Said {
    const cells = this.places.filter((c) => names.has(c.id));
    const others = [...names].filter((id) => this.controls.all.has(id) || !cells.some((c) => c.id === id));
    return {
      waits: this.waits ? this.waits.split(" ") : [],
      cells: cells.map(whole),
      controls: Object.fromEntries(
        others.map((id): [string, Control | null] => [id, this.controls.all.get(id) ?? null]),
      ),
    };
  }
  private session(change: Partial<SessionState>) {
    this.state = { ...this.state, ...change };
    this.flush();
    this.tell({ session: this.state });
  }

  /* ── Running ─────────────────────────────────────────────────────────── */

  run(list: { cell: Cell; source: string }[]) {
    if (this.foreign) throw new Fail(400, `This notebook is written for ${this.foreign}. Only Python runs here.`);
    for (const { cell, source } of list) {
      const has = this.queue.find((q) => q.cell === cell);
      if (has) has.source = source;
      else if (cell !== this.running) {
        const before = cell === this.turning?.cell ? this.turning.before : cell.facts;
        this.queue.push({ cell, source, before });
        cell.facts = { ...before, phase: "waiting" };
        this.touch(cell);
      }
    }
    this.next();
  }
  private next() {
    if (this.running || this.turning || this.state.phase === "starting") return;
    if (!this.queue.length) return this.controls.next();
    if (!this.kernel) return void this.start();
    const { cell, source } = this.queue.shift()!;
    this.running = this.last = cell;
    const n = ++this.n;
    this.runs.set(n, cell);
    cell.facts = { phase: "running", n, began: Date.now(), ran: printOf(source), old: cell.outputs.length > 0 };
    cell.lines = source.split("\n");
    cell.wipe = true;
    cell.ran = true;
    this.touch(cell);
    this.session({ phase: "busy", stopping: false });
    const t = translate(source);
    this.kernel.run({
      n,
      source,
      code: t.code,
      how: t.how,
      site: this.host.site(this.state.python!),
      ...(/\.py$/i.test(this.path) ? { file: join(this.dir, this.path) } : {}),
    });
  }
  private async start() {
    ranHere(this.dir);
    this.state = { phase: "starting" };
    this.tell({ session: this.state });
    this.n = 0;
    this.runs.clear();
    const at = dirname(join(this.dir, this.path));
    try {
      const python = await this.host.python(at, this.dir, this.cells.map((c) => c.key).join("\n"));
      if ((this.state.phase as string) !== "starting") return;
      const kernel: Kernel = await Kernel.start(
        python,
        { dir: this.dir, workspace: this.workspace, at },
        {
          text: (err, text) => this.kernel === kernel && this.print(err, text),
          say: (m) => this.kernel === kernel && this.said(m),
          end: (r, code) => this.kernel === kernel && this.ended(r, code),
        },
      );
      if ((this.state.phase as string) !== "starting") return kernel.end();
      this.kernel = kernel;
    } catch (e: any) {
      this.fail(e.message);
      this.session({ phase: "ended", why: e.message });
    }
  }
  /** Nothing can run: those that wait say why. */
  private fail(why: string) {
    const [first] = this.queue;
    this.drop();
    if (!first) return;
    first.cell.facts = { ...first.cell.facts, phase: "failed" };
    this.place(first.cell, { t: "error", wrong: [{ name: "", text: why, calls: [] }] });
    this.touch(first.cell);
  }
  /** Those that wait do so no more. */
  private drop() {
    for (const q of this.queue) {
      q.cell.facts = q.before;
      this.touch(q.cell);
    }
    this.queue = [];
  }
  stop() {
    this.drop();
    this.controls.stop();
    if (this.state.phase === "starting") return this.end();
    if (!this.running && !this.turning) return;
    clearInterval(this.patience);
    let n = 0;
    const again = () =>
      n++ < TRIES ? this.kernel?.interrupt() : (clearInterval(this.patience), this.session({ stopping: true }));
    again();
    this.patience = setInterval(again, AGAIN);
  }
  end() {
    this.drop();
    const { kernel, running } = this;
    this.kernel = null;
    kernel?.end();
    if (running) this.finish(running, { phase: "stopped" });
    this.over();
    this.session({ phase: "none", stopping: false, python: undefined, exe: undefined, why: undefined });
  }
  /** Python is gone, whatever the reason. */
  private over() {
    this.running = null;
    this.settle();
    this.controls.end();
    clearInterval(this.patience);
    this.patience = undefined;
    for (const f of this.pages.values()) f({ gone: true });
    this.pages.clear();
    for (const f of this.questions.values()) f(null);
    this.questions.clear();
    this.late.clear();
    this.where = "";
    for (const c of this.places)
      for (const o of c.outputs)
        if (!(o instanceof Paper) && o.t === "show" && o.table) {
          delete o.table;
          this.touch(c, o);
        }
    this.names = [];
    for (const w of this.windows) if (w.wants) w.say({ names: [] });
  }
  private ended(r: Report | null, code: number) {
    const cell = this.running ?? this.turning?.cell;
    this.kernel = null;
    let calls: Call[] = [];
    let why =
      r?.why === "memory"
        ? `It held ${size(r.peakKb * 1024)} of memory, all this machine can spare, and was ended.`
        : r?.signal || code < 0
          ? "Python was ended from outside."
          : code === 127
            ? "Python could not be started."
            : `The code ended Python itself, with exit code ${r?.code ?? code}.`;
    if (cell) {
      const paper = cell.outputs.findLast((o): o is Paper => o instanceof Paper && o.err);
      const last = paper?.cut(/^Fatal Python error: /);
      if (last) {
        if (paper!.empty) cell.outputs = cell.outputs.filter((o) => o !== paper);
        const how = /^Fatal Python error: (.*)/.exec(last)![1];
        why = `Python itself crashed (${how[0].toLowerCase()}${how.slice(1)}), in code that is not Python: a library, most often.`;
        calls = this.crash(last);
      }
      why += " What the cells had made is gone; the next run begins afresh.";
      this.place(cell, { t: "error", wrong: [{ name: "", text: why, calls }] });
      if (this.running) this.finish(cell, { phase: "failed" });
    }
    this.drop();
    this.over();
    this.session({ phase: "ended", why, stopping: false });
  }
  /** Where faulthandler says it was, the outermost call first. */
  private crash(text: string): Call[] {
    const here = /(?:Current t|T)hread [^\n]*\(most recent call first\):\n((?:  File [^\n]*\n?)*)/;
    const lines = (
      /Current thread/.test(text) ? here.exec(text.slice(text.indexOf("Current thread"))) : here.exec(text)
    )?.[1];
    const ours = join(root, "native/cells");
    return [...(lines ?? "").matchAll(/File "(.*)", line (\d+) in (.*)/g)]
      .filter((m) => !m[1].startsWith(ours) && !/\/asyncio\//.test(m[1]))
      .map((m) =>
        this.call({
          name: m[3],
          line: +m[2],
          ...(/^<cell /.test(m[1]) ? { cell: parseInt(m[1].slice(6)), own: true } : { path: m[1] }),
        }),
      )
      .reverse();
  }
  /** Python knows cells by their run, the windows by their name. */
  private call(c: Omit<Call, "cell"> & { cell?: number }): Call {
    const { cell, ...rest } = c;
    return cell === undefined ? rest : { ...rest, cell: this.runs.get(cell)?.id };
  }
  private finish(cell: Cell, facts: Partial<Facts>) {
    this.wiped();
    const { began, ...rest } = cell.facts;
    cell.facts = { ms: Date.now() - (began ?? Date.now()), ...rest, ...facts, old: false, asks: undefined };
    this.touch(cell);
    this.running = null;
    clearInterval(this.patience);
    this.patience = undefined;
    this.tidy();
    this.onResults();
  }
  /** Nothing came: what stood there from before goes now. */
  private wiped() {
    for (const c of this.places) if (c.wipe) this.empty(c);
  }
  private tidy() {
    this.swept = Date.now();
    this.controls.tidy(controlsIn([...this.cells, ...this.gone].flatMap((c) => c.outputs)));
    this.host.tidy();
  }

  /* ── Controls ────────────────────────────────────────────────────────── */

  private turn(m: Move) {
    const shows = (c: Cell) => this.controls.within(controlsIn(c.outputs)).has(m.id);
    const cell = this.cells.find(shows) ?? this.gone.find(shows) ?? null;
    this.turning = { cell, before: cell?.facts ?? {}, began: Date.now() };
    this.kernel!.turn({ ...m, night: this.controls.night });
    // One long turn after another is one long run.
    if (this.state.phase === "busy") this.long();
    else this.turning.slow = setTimeout(() => this.long(), SLOW);
  }
  /** It takes its time, or asks something: now it looks like the cell at work that it is, and can be stopped. */
  private long() {
    const { cell, before, began, slow } = this.turning!;
    clearTimeout(slow);
    if (cell && cell.facts === before) {
      cell.facts = { ...before, phase: "running", began };
      this.touch(cell);
    }
    if (this.state.phase !== "busy") this.session({ phase: "busy", stopping: false });
  }
  private turned(m: any) {
    const { cell, wrong } = this.turning!;
    if (m.error?.length) this.fault(cell ?? this.last, m.error);
    else if (!wrong && cell?.fault) this.take(cell, cell.fault);
    this.wiped();
    if (cell) cell.ran = true;
    this.settle();
    clearInterval(this.patience);
    this.patience = undefined;
    this.next();
    if (this.state.phase === "busy" && !this.running && !this.turning) this.session({ phase: "idle", stopping: false });
    else this.flush(); // at once: somebody's hand is on it
    if (Date.now() - this.swept > 5000) this.tidy();
    clearTimeout(this.calm);
    this.calm = setTimeout(() => this.rest(), CALM);
  }
  /** The turn is over, however it went. */
  private settle() {
    if (!this.turning) return;
    const { cell, before, slow } = this.turning;
    clearTimeout(slow);
    this.turning = null;
    if (cell?.facts.phase !== "running") return;
    cell.facts = before;
    this.touch(cell);
  }
  /** The hand rests: the file gets what became of the results, and lists of names are looked up again. */
  rest() {
    if (!this.calm) return;
    clearTimeout(this.calm);
    this.calm = undefined;
    this.tidy();
    this.onResults();
    this.glance();
  }
  /** What went wrong outside of any Output stands under the control, in the place of what went wrong before. */
  private fault(cell: Cell | null, error: any[]) {
    if (!cell) return;
    const o: Failure = { t: "error", wrong: error.map((w) => this.wrong(w)) };
    const at = cell.outputs.indexOf(cell.fault!);
    if (at < 0) this.place(cell, o);
    else {
      cell.outputs[at] = o;
      this.touch(cell, o);
    }
    cell.fault = o;
    if (this.turning) this.turning.wrong = true;
  }
  private take(cell: Cell, o: Out) {
    const at = cell.outputs.indexOf(o);
    if (at < 0) return;
    cell.outputs.splice(at, 1);
    cell.outputs.slice(at).forEach((x) => cell.news.at.add(x));
    this.touch(cell);
  }
  /** A control was closed: nothing shows it any more. */
  private unshow(id: string) {
    for (const c of this.places)
      for (const o of [...c.outputs]) if (!(o instanceof Paper) && o.t === "show" && o.control === id) this.take(c, o);
  }

  /* ── What Python says ────────────────────────────────────────────────── */

  /** Where that goes which is printed and shown now. */
  private get here() {
    return this.controls.into ?? this.turning?.cell ?? this.running ?? this.last;
  }
  /** A line of a cell has made something: of the one that runs, or of one before, where a function was written that it calls. */
  private made({ n, line, kind, of }: { n: number } & Shape) {
    const cell = this.runs.get(n);
    // Of a cell that has run again since, only the last run counts.
    if (!cell || cell.facts.n !== n) return;
    const text = cell.lines[line - 1]?.trim() ?? "";
    const rest = (cell.facts.made ?? []).filter((s) => s.line !== line || s.kind !== kind);
    if (rest.length > 1000) return;
    cell.facts = { ...cell.facts, made: [...rest, { line, text, kind, of: shapesIn(of) }] };
    this.touch(cell);
  }
  private said(m: any) {
    const cell = this.here;
    if (m.t === "hello") {
      this.kernel!.pid = m.pid;
      this.kernel!.exe = m.exe;
      this.session({ phase: "idle", python: m.version, exe: m.exe, since: Date.now() });
      this.next();
    } else if (m.t === "names") {
      this.names = m.list;
      for (const w of this.windows) if (w.wants) w.say({ names: m.list });
    } else if (m.t === "page") {
      this.pages.get(m.ask)?.(m);
      this.pages.delete(m.ask);
    } else if (m.t === "know") {
      this.questions.get(m.ask)?.(m.r);
      this.late.delete(m.ask);
    } else if (m.t === "about") this.asker?.say({ about: this.about(m.about) });
    else if (m.t === "ask")
      void this.host.pip(this.kernel!.exe, this.state.python!).then(
        (to) => this.kernel?.send({ do: "answer", ...to }),
        (e) => this.kernel?.send({ do: "answer", why: e.message }),
      );
    else if (m.t === "packages") this.host.packages(m.paths);
    else if (m.t === "controls") this.controls.hear(m.news, m.gone);
    else if (m.t === "into") this.controls.into = m.id ? this.controls.sheet(m.id) : null;
    else if (m.t === "twin") {
      for (const c of this.places) {
        const o = c.later.get(m.key);
        if (!o) continue;
        const twin = this.host.store.put("image/png", Buffer.from(m.data, "base64"));
        if (m.night) o.dark = twin;
        else o.data = { ...o.data, "image/png": twin };
        delete o.later;
        c.later.delete(m.key);
        this.touch(c, o);
        c.ran = true;
        this.onResults();
      }
    } else if (m.t === "turned") this.turned(m);
    else if (m.t === "path") this.host.path(this.workspace, m.paths);
    else if (m.t === "made") this.made(m);
    else if (!cell) return;
    else if (m.t === "show") this.show(cell, m);
    else if (m.t === "error")
      if (this.turning && !this.controls.into) this.fault(cell, m.error);
      else this.place(cell, { t: "error", wrong: m.error.map((w: any) => this.wrong(w)) });
    else if (m.t === "clear") {
      cell.wipe = true;
      if (!m.wait) setTimeout(() => cell.wipe && this.empty(cell), SOON);
    } else if (m.t === "input") {
      if (this.turning) this.long();
      const asks = this.running ?? this.turning?.cell ?? cell;
      asks.facts = { ...asks.facts, asks: { prompt: m.prompt, secret: m.secret } };
      this.touch(asks);
    } else if (m.t === "done") {
      const cell = this.running!;
      if (m.error?.length) this.place(cell, { t: "error", wrong: m.error.map((w: any) => this.wrong(w)) });
      this.finish(cell, { phase: m.ok ? "done" : m.stopped ? "stopped" : "failed", ms: m.ms });
      if (!m.ok) this.drop();
      if (!this.queue.length) this.session({ phase: "idle", stopping: false });
      this.next();
      this.glance();
    }
  }
  private wrong(w: Omit<Wrong, "calls"> & { calls: any[] }): Wrong {
    return {
      ...w,
      calls: w.calls.map((c) => this.call(c)),
      ...(w.missing && this.host.offers(w.missing) ? { offer: true } : {}),
    };
  }
  /** Before anything new: what was to be replaced goes. */
  private empty(cell: Cell) {
    cell.wipe = false;
    cell.fault = null;
    cell.outputs = [];
    cell.named.clear();
    cell.later.clear();
    cell.news.at.clear();
    if (cell.facts.old) cell.facts = { ...cell.facts, old: false };
    this.touch(cell);
  }
  private place(cell: Cell, o: Out) {
    if (cell.wipe) this.empty(cell);
    if (cell.outputs.length >= MANY) {
      // Of endless pictures, the first and the last ones.
      const cut = MANY / 3;
      const note = cell.outputs[cut];
      const n = note instanceof Paper || note.t !== "text" || !note.gap ? 0 : note.gap.lines;
      cell.outputs.splice(cut, 2, { t: "text", lines: [], gap: { at: 0, lines: n + (n ? 1 : 2) } });
      cell.outputs.slice(cut).forEach((x) => cell.news.at.add(x));
    }
    cell.outputs.push(o);
    this.touch(cell, o);
  }
  print(err: boolean, text: string) {
    if (this.here) this.write(this.here, err, text);
  }
  private write(cell: Cell, err: boolean, text: string) {
    if (cell.wipe) this.empty(cell);
    const last = cell.outputs.at(-1);
    let paper = last instanceof Paper && last.err === err ? last : null;
    if (!paper && /^[\r\n]/.test(text)) {
      // A progress bar goes on, and ends, where it began, whatever else was printed meanwhile.
      const own = cell.outputs.findLast((o): o is Paper => o instanceof Paper && o.err === err);
      if (own?.open) paper = own;
    }
    if (!paper) this.place(cell, (paper = new Paper(err)));
    paper.write(text);
    this.stir(cell);
  }
  private show(cell: Cell, m: any) {
    const { store } = this.host;
    const facts = m.facts ?? {};
    const o: Shown = {
      ...store.shown(m.data),
      ...(m.value ? { value: true } : {}),
      ...(m.size ? { size: m.size } : {}),
      ...(m.table ? { table: m.table } : {}),
      ...(facts.later ? { later: true } : {}),
      ...(facts.dark ? { dark: store.put("image/png", Buffer.from(facts.dark, "base64")) } : {}),
      ...(facts.script ? { script: store.file("text/javascript", facts.script) } : {}),
    };
    if (m.update) {
      // Wherever it was shown: in this cell, or in one long before.
      for (const c of this.places) {
        const old = c.named.get(m.id);
        if (!old) continue;
        const { value } = old as Shown;
        for (const k of Object.keys(old)) delete (old as any)[k];
        Object.assign(old, o, value ? { value } : {});
        this.touch(c, old);
      }
      return;
    }
    this.place(cell, o);
    if (m.id) cell.named.set(m.id, o);
    if (facts.later) cell.later.set(facts.later, o);
  }
  private answer(text: string) {
    const cell = this.running ?? this.turning?.cell;
    if (!cell?.facts.asks) return;
    const { prompt, secret } = cell.facts.asks;
    cell.facts = { ...cell.facts, asks: undefined };
    this.touch(cell);
    this.print(false, `${prompt}${secret ? "·".repeat(8) : text}\n`);
    this.kernel?.send({ do: "answer", text });
  }
  clear(cells: Cell[]) {
    for (const c of cells) {
      if (c === this.running) {
        this.empty(c);
        continue;
      }
      this.empty(c);
      c.facts = {};
      c.ran = true;
    }
    this.onResults();
  }

  /* ── Looking in ──────────────────────────────────────────────────────── */

  /** What the session knows of what somebody writes. It has a moment for the answer, and is not asked while it is at work. */
  private async know(q: Question): Promise<Answer | null> {
    const { kernel } = this;
    const rests = !!kernel?.pid && this.state.phase === "idle" && !this.turning && !this.late.size;
    const got = !rests || q.want === "files" ? null : await this.question(kernel, q);
    if (got?.about) got.about = this.about(got.about);
    // It may stand there alone for a moment, before the language server has answered.
    if (got?.list && q.want === "list" && q.at === "attr") {
      const mine = got.list.filter((r) => r[3]);
      got.list = [...mine, ...usualFirst(got.list.filter((r) => !r[3]), (r) => r[0])]; // prettier-ignore
    }
    for (const x of [got?.tell, got?.call]) if (x?.doc) x.doc = markdown(x.doc);
    if (got?.files) this.where = got.files;
    const typed = got?.files || (!got && (q.want === "files" || (q.want === "list" && q.file)));
    return typed ? { list: await files(this.where || dirname(this.file), (q as { typed: string }).typed) } : got;
  }
  private question(kernel: Kernel, q: Question) {
    const ask = ++this.asked;
    return new Promise<(Answer & { files?: string }) | null>((done) => {
      const timer = setTimeout(
        () => {
          this.late.add(ask);
          answer(null);
        },
        // Who asks for all there is can wait for a file to be read.
        q.want === "about" ? 1000 : q.want === "list" && (q.at === "name" || q.at === "attr") ? PROMPT : ALONE,
      );
      const answer = (a: any) => {
        clearTimeout(timer);
        this.questions.delete(ask);
        done(a);
      };
      this.questions.set(ask, answer);
      kernel.send({ do: "know", ask, ...q });
    });
  }
  private about(a: Omit<About, "cell"> & { cell?: unknown }): About {
    const cell = this.runs.get(a.cell as number)?.id;
    // How it is called stands above its description already.
    return { ...a, cell, ...(a.doc ? { doc: markdown(a.doc, /\w+$/.exec(a.name ?? "")?.[0]) } : {}) };
  }

  /** Those who show the names want to know what became of them. */
  private glance() {
    const w = [...this.windows].find((w) => w.wants);
    if (w) this.look(w);
  }
  private look(w: Window) {
    if (this.kernel?.pid) this.kernel.send({ do: "names" });
    else w.say({ names: [] });
  }
  page(of: string, from: number, count: number): Promise<Page> {
    if (!this.kernel) throw new Fail(410, "The session it lived in has ended.");
    const ask = ++this.asked;
    return new Promise((done, fail) => {
      const late = setTimeout(() => {
        this.pages.delete(ask);
        fail(new Fail(409, "Python is at work. The table comes when the running cell is done."));
      }, 3000);
      this.pages.set(ask, (m) => {
        clearTimeout(late);
        if (m.page) done(m.page);
        else fail(new Fail(410, m.why ?? "It is no longer there."));
      });
      this.kernel!.send({ do: "page", ask, of, from, count });
    });
  }
  /** The file is gone, or the desk stops. */
  close(why = "The file is gone.") {
    this.end();
    clearTimeout(this.timer);
    clearTimeout(this.calm);
    for (const w of this.windows) w.ws.close(4004, why);
  }
}

/** A cell as a window needs it that knows nothing of it. */
const whole = (c: Cell): Change => ({
  id: c.id,
  facts: c.facts,
  count: c.outputs.length,
  at: c.outputs.map((o, i) => [i, plain(o)]),
});
function changes(c: Cell): Change {
  const { facts, at } = c.news;
  const out: Change = { id: c.id, count: c.outputs.length };
  if (facts) out.facts = c.facts;
  c.outputs.forEach((o, i) => {
    if (at.has(o)) {
      (out.at ??= []).push([i, plain(o)]);
      if (o instanceof Paper) o.news();
    } else if (o instanceof Paper) {
      const news = o.news();
      if (news) (out.text ??= []).push({ i, ...news });
    }
  });
  c.news = { facts: false, at: new Set() };
  return out;
}
