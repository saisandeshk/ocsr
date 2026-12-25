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
  type Facts,
  type Known,
  type Named,
  type Output,
  type Page,
  type Said,
  type SessionState,
  type Shown,
  type Wrong,
} from "../../../shared/cells.ts";
import { root } from "../../config.ts";
import { Fail } from "../../http.ts";
import { size } from "../run/tty.ts";
import type { Report } from "../run/guard.ts";
import { Kernel } from "./kernel.ts";
import { plain as sayings, type Notebook, type Result } from "./notebook.ts";
import { Paper } from "./paper.ts";
import { opened, saved } from "./saved.ts";
import type { Store } from "./store.ts";

export type Host = {
  store: Store;
  /** Forgets the pictures that nothing shows any more. */ tidy(): void;
  /** Which Python runs a file, by what it imports. */ python(dir: string, imports: string): Promise<string>;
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

type Out = Paper | Output;
export class Cell {
  id: string;
  /** What it is, as `keyOf` says it. */ key: string;
  facts: Facts = {};
  outputs: Out[] = [];
  /** The next output takes the place of all there are. */ wipe = false;
  /** What was shown under a name, to be shown again in its place. */ named = new Map<string, Output>();
  later = new Map<string, Shown>();
  /** Not yet told to the windows. */ news = { facts: false, at: new Set<Out>() };
  /** Its results are not those in the file any more. */ ran = false;
  /** A short name for the results it has in the file. */ saw = "";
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
  /** Cells it has not heard the last of, because it could not keep up. */ behind = new Set<string>();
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
  private asked = 0;

  constructor(workspace: string, dir: string, path: string, host: Host) {
    this.workspace = workspace;
    this.dir = dir;
    this.path = path;
    this.host = host;
  }
  get alive() {
    return !!this.kernel;
  }
  get watched() {
    return this.windows.size > 0;
  }
  /** Everything shown here that is in the store. */
  *refs(): Iterable<string> {
    for (const c of [...this.cells, ...this.gone]) {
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
    else if (m.do === "run") this.run(m.cells.map((c) => ({ cell: this.find(w, c.id), source: String(c.source) })));
    else if (m.do === "stop") this.stop();
    else if (m.do === "end") this.end();
    else if (m.do === "clear") this.clear(m.ids.map((id) => this.find(w, id)));
    else if (m.do === "answer") this.answer(String(m.text));
    else if (m.do === "names") {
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
    if (first)
      w.say({
        same,
        ...(this.from ? { from: this.from } : {}),
        all: this.cells.filter((c) => c.facts.phase || c.facts.files || c.outputs.length).map((c) => c.state()),
        session: this.state,
        now: Date.now(),
      });
    else if (fresh.length)
      w.say({ same, cells: this.cells.filter((c) => Object.values(same).includes(c.id)).map(whole) });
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
      c.outputs = opened(outputs, this.host.store, (n) => by.get(n));
      c.named.clear();
      const phase = c.outputs.some((o) => !(o instanceof Paper) && o.t === "error") ? "failed" : "done";
      c.facts = n !== null || outputs.length ? { phase, n, ran: printOf(nb.cells[i].source) } : {};
      c.outputs.forEach((o) => this.touch(c, o));
      this.touch(c);
    });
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
      const r = { outputs: saved(c.outputs, this.host.store, n, number), n };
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
  private stir(c: Cell) {
    this.touched.add(c);
    this.timer ??= setTimeout(() => this.flush(), BEAT);
  }
  private flush() {
    clearTimeout(this.timer);
    this.timer = undefined;
    const cells = [...this.touched].map((c) => changes(c));
    this.touched.clear();
    const text = JSON.stringify({ cells, now: Date.now() } satisfies Said);
    let slow = false;
    for (const w of this.windows) {
      if (w.ws.readyState !== 1) continue;
      // A window at the end of a thin line gets the last of what it missed, not everything on the way there.
      if (w.ws.bufferedAmount > (w.behind.size ? 64 << 10 : 1 << 20)) {
        for (const c of cells) w.behind.add(c.id);
        slow = true;
      } else if (w.behind.size) {
        for (const c of cells) w.behind.add(c.id);
        w.say({ cells: this.cells.filter((c) => w.behind.has(c.id)).map(whole), now: Date.now() });
        w.behind.clear();
      } else if (cells.length) w.ws.send(text);
    }
    // What is much takes longer to draw than to say.
    if (slow || text.length > 64 << 10)
      this.timer = setTimeout(() => this.flush(), slow ? 200 : Math.min(400, BEAT + text.length / 1000));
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
        this.queue.push({ cell, source, before: cell.facts });
        cell.facts = { ...cell.facts, phase: "waiting" };
        this.touch(cell);
      }
    }
    this.next();
  }
  private next() {
    if (this.running || !this.queue.length || this.state.phase === "starting") return;
    if (!this.kernel) return void this.start();
    const { cell, source } = this.queue.shift()!;
    this.running = this.last = cell;
    const n = ++this.n;
    this.runs.set(n, cell);
    cell.facts = { phase: "running", n, began: Date.now(), ran: printOf(source), old: cell.outputs.length > 0 };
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
    this.state = { phase: "starting" };
    this.tell({ session: this.state });
    this.n = 0;
    this.runs.clear();
    const at = dirname(join(this.dir, this.path));
    try {
      const python = await this.host.python(at, this.cells.map((c) => c.key).join("\n"));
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
    if (this.state.phase === "starting") return this.end();
    if (!this.running) return;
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
    clearInterval(this.patience);
    this.patience = undefined;
    for (const f of this.pages.values()) f({ gone: true });
    this.pages.clear();
    for (const c of [...this.cells, ...this.gone])
      for (const o of c.outputs)
        if (!(o instanceof Paper) && o.t === "show" && o.table) {
          delete o.table;
          this.touch(c, o);
        }
    this.names = [];
    for (const w of this.windows) if (w.wants) w.say({ names: [] });
  }
  private ended(r: Report | null, code: number) {
    const cell = this.running;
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
      this.finish(cell, { phase: "failed" });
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
    // It gave nothing: what stood there from before goes now.
    if (cell.wipe) this.empty(cell);
    const { began, ...rest } = cell.facts;
    cell.facts = { ms: Date.now() - (began ?? Date.now()), ...rest, ...facts, old: false, asks: undefined };
    this.touch(cell);
    this.running = null;
    clearInterval(this.patience);
    this.patience = undefined;
    this.host.tidy();
    this.onResults();
  }

  /* ── What Python says ────────────────────────────────────────────────── */

  private said(m: any) {
    const cell = this.running ?? this.last;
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
    } else if (m.t === "ask")
      void this.host.pip(this.kernel!.exe, this.state.python!).then(
        (to) => this.kernel?.send({ do: "answer", ...to }),
        (e) => this.kernel?.send({ do: "answer", why: e.message }),
      );
    else if (m.t === "packages") this.host.packages(m.paths);
    else if (m.t === "path") this.host.path(this.workspace, m.paths);
    else if (!cell) return;
    else if (m.t === "show") this.show(cell, m);
    else if (m.t === "dark") {
      const o = cell.later.get(m.key);
      if (!o) return;
      o.dark = this.host.store.put("image/png", Buffer.from(m.data, "base64"));
      this.touch(cell, o);
      cell.ran = true;
      this.onResults();
    } else if (m.t === "clear") {
      cell.wipe = true;
      if (!m.wait) this.empty(cell);
    } else if (m.t === "input") {
      cell.facts = { ...cell.facts, asks: { prompt: m.prompt, secret: m.secret } };
      this.touch(cell);
    } else if (m.t === "done") {
      if (m.error?.length) this.place(cell, { t: "error", wrong: m.error.map((w: any) => this.wrong(w)) });
      this.finish(cell, { phase: m.ok ? "done" : m.stopped ? "stopped" : "failed", ms: m.ms });
      if (!m.ok) this.drop();
      if (this.queue.length) this.next();
      else this.session({ phase: "idle", stopping: false });
      for (const w of this.windows) if (w.wants) return this.look(w);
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
    const cell = this.running ?? this.last;
    if (!cell) return;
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
      ...(facts.dark ? { dark: store.put("image/png", Buffer.from(facts.dark, "base64")) } : {}),
      ...(facts.script ? { script: store.file("text/javascript", facts.script) } : {}),
    };
    if (m.update) {
      // Wherever it was shown: in this cell, or in one long before.
      for (const c of [...this.cells, ...this.gone]) {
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
    if (facts.later) {
      cell.later.set(facts.later, o);
    }
  }
  private answer(text: string) {
    const cell = this.running;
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
