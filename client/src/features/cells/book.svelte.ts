// The cells of one open text: where each stands in it, and what the desk knows of what it gave. The desk keeps the
// results (server/modules/cells); this side says which cells there are and draws what it hears.
import type * as M from "monaco-editor/editor/editor.api.js";
import {
  align,
  change,
  cut,
  isNotebook,
  keyOf,
  printOf,
  sourceOf,
  type Asks,
  type Cut,
  type Facts,
  type Named,
  type Output,
  type Said,
  type SessionState,
} from "../../../../shared/cells";
import type { About, Answer, Question } from "../../../../shared/know";
import { socket } from "../../core/line";
import { toast } from "../../core/toast.svelte";
import type { Doc } from "../../ide/docs.svelte";
import { ide } from "../../ide/ide.svelte";
import { dialectOf, type Dialect } from "../lesson/dialects";
import { Controls } from "./widgets/controls.svelte";

export class Cell {
  id = Math.random().toString(36).slice(2, 12);
  at: Cut;
  source = $state.raw("");
  key: string;
  facts = $state.raw<Facts>({});
  outputs = $state.raw<Output[]>([]);
  /** Its code is not the code that gave these results. */ edited = $state(false);
  /** How high its results or its text were when they were last drawn. */ tall = 0;
  constructor(at: Cut, source: string, key: string) {
    this.at = at;
    this.source = source;
    this.key = key;
  }
  get busy() {
    return this.facts.phase === "running" || this.facts.phase === "waiting";
  }
  /** What it made is there: it ran in this session, as it stands here. */
  done(s: SessionState) {
    const { phase, began = 0 } = this.facts;
    return phase === "done" && !this.edited && !!s.since && began >= s.since && s.phase !== "ended";
  }
}

export class Book {
  path: string;
  doc: Doc;
  notebook: boolean;
  cells = $state.raw<Cell[]>([]);
  session = $state.raw<SessionState>({ phase: "none" });
  names = $state.raw<Named[]>([]);
  controls = new Controls((m) => this.say(m));
  /** Something runs or waits. */ busy = $state(false);
  /** How often the session came to rest: what lives in it may be other than before. */ turns = $state(0);
  /** The desk's clock, minus this one. */ ahead = 0;
  /** Where on the web its file was taken from: pictures beside it are still there. */ from = $state("");
  /** How its texts are to be read, when they are not everybody's Markdown. */ words = $state.raw<Dialect>();
  /** The desk has said what it knows of the cells. */ ready = $state(false);
  /** What `name?` asked for last. */ about = $state.raw<About | null>(null);
  private ws?: WebSocket;
  private open = false;
  private told = new Map<string, string>();
  private soon = 0;
  private retry = 0;
  private wants = false;
  private ears = new Set<() => void>();
  private off: M.IDisposable;
  private closed = false;

  constructor(doc: Doc, workspace: string) {
    this.doc = doc;
    this.path = doc.path;
    this.notebook = isNotebook(doc.path);
    this.read();
    this.off = doc.model.onDidChangeContent(() => {
      this.read();
      this.ears.forEach((f) => f());
      clearTimeout(this.soon);
      this.soon = window.setTimeout(() => this.tell(), 300);
    });
    this.connect(workspace);
  }
  /** Calls back when cells came, went or moved, or got something to show. */
  hear(f: () => void) {
    this.ears.add(f);
    return () => void this.ears.delete(f);
  }
  close() {
    this.closed = true;
    this.off.dispose();
    clearTimeout(this.soon);
    clearTimeout(this.retry);
    this.ws?.close();
  }

  /** The text has changed, and this has not heard of it yet. */
  get late() {
    return this.version !== this.doc.model.getVersionId();
  }
  private version = 0;
  /** Cuts the text up again. A cell stays itself when it is edited or moved. */
  private read() {
    this.version = this.doc.model.getVersionId();
    const lines = this.doc.model.getLinesContent();
    const now = cut(lines, this.notebook).map((at) => {
      const source = sourceOf(lines, at, this.notebook);
      return { at, source, key: keyOf({ ...at, source }) };
    });
    const old = this.cells;
    const same = now.length === old.length && now.every((n, i) => n.key === old[i].key);
    const from = same ? null : align(old.map((c) => c.key), now.map((n) => n.key)); // prettier-ignore
    const cells = now.map((n, i) => {
      const c = old[from ? from[i] : i];
      if (!c) return new Cell(n.at, n.source, n.key);
      Object.assign(c, n);
      this.compare(c);
      return c;
    });
    if (cells.length !== old.length || cells.some((c, i) => c !== old[i])) this.cells = cells;
  }
  private compare(c: Cell) {
    const edited = !!c.facts.ran && c.facts.ran !== printOf(c.source);
    if (c.edited !== edited) c.edited = edited;
  }

  /* ── The desk ────────────────────────────────────────────────────────── */

  private connect(workspace: string) {
    const ws = (this.ws = socket(`/ws/cells/${workspace}?path=${encodeURIComponent(this.path)}`));
    ws.onopen = () => {
      this.open = true;
      this.told.clear();
      this.tell(true);
      if (this.wants) this.say({ do: "names", on: true });
    };
    ws.onmessage = (e) => this.said(JSON.parse(e.data));
    ws.onclose = (e) => {
      this.open = false;
      this.controls.lost();
      for (const f of this.asks.values()) f(null);
      if (!this.closed && e.code !== 4004) this.retry = window.setTimeout(() => this.connect(workspace), 1000);
    };
  }
  private say(m: Asks) {
    if (this.open) this.ws!.send(JSON.stringify(m));
  }
  /** Which cells there are now. Of one that is as it was, only the name goes. */
  private tell(first = false) {
    clearTimeout(this.soon);
    const cells = this.cells.map((c) => {
      const known = this.told.get(c.id) === c.key;
      this.told.set(c.id, c.key);
      return known ? { id: c.id } : { id: c.id, key: c.key };
    });
    if (
      first ||
      cells.some((c) => c.key !== undefined) ||
      cells.length !== this.told.size ||
      this.order !== cells.map((c) => c.id).join()
    )
      this.say({ do: "cells", cells, ...(first ? { first } : {}) });
    this.order = cells.map((c) => c.id).join();
    if (this.told.size > cells.length) {
      const here = new Set(cells.map((c) => c.id));
      for (const id of this.told.keys()) if (!here.has(id)) this.told.delete(id);
    }
  }
  private order = "";
  private said(m: Said) {
    if (m.now) this.ahead = m.now - Date.now();
    if (m.from && !this.from) {
      this.from = m.from;
      void dialectOf(m.from).then((d) => (this.words = d));
    }
    if (m.same) {
      for (const c of this.cells) {
        const id = m.same[c.id];
        if (!id) continue;
        this.told.set(id, this.told.get(c.id)!);
        this.told.delete(c.id);
        c.id = id;
      }
      this.order = this.cells.map((c) => c.id).join();
    }
    const by = new Map(this.cells.map((c) => [c.id, c]));
    this.controls.hear(m, by);
    if (m.all) {
      const here = new Map(m.all.map((s) => [s.id, s]));
      for (const c of this.cells) {
        const s = here.get(c.id);
        c.facts = s?.facts ?? {};
        c.outputs = s?.outputs ?? [];
        this.compare(c);
      }
    }
    for (const x of m.cells ?? []) {
      const c = by.get(x.id);
      if (!c) continue;
      const s = { id: c.id, facts: c.facts, outputs: [...c.outputs] };
      change(s, x);
      c.facts = s.facts;
      if (x.at || x.text || x.count !== c.outputs.length) c.outputs = s.outputs;
      this.compare(c);
    }
    if (m.session) {
      if (this.session.phase === "busy" && m.session.phase !== "busy") this.turns++;
      this.session = m.session;
    }
    if (m.names) this.names = m.names;
    if (m.knows) this.asks.get(m.knows.n)?.(m.knows.a);
    if (m.about) this.tellAbout(m.about);
    if (m.at && this.doc.at === m.at[0]) this.doc.at = m.at[1];
    if (m.fail) toast(m.fail, { kind: "bad" });
    if (m.all) {
      this.ready = true;
      const early = this.early.filter((c) => this.cells.includes(c));
      this.early = [];
      if (early.length) this.run(early);
    }
    if (m.all || m.cells) {
      this.busy = this.cells.some((c) => c.busy);
      this.ears.forEach((f) => f());
    }
  }

  /* ── What the owner does ─────────────────────────────────────────────── */

  /** Cells that were run before the desk had answered for the first time. */
  private early: Cell[] = [];
  run(list: Cell[]) {
    const cells = list.filter((c) => c.at.kind === "code" && c.source.trim() && !c.busy);
    if (!cells.length) return;
    if (!this.ready) {
      this.early.push(...cells);
      for (const c of cells) c.facts = { ...c.facts, phase: "waiting" };
      this.busy = true;
      return;
    }
    if (!this.open)
      return void toast("The desk is not answering. The cell runs when the line is back up: press again.", {
        kind: "bad",
      });
    this.tell();
    this.say({ do: "run", cells: cells.map((c) => ({ id: c.id, source: c.source })) });
    for (const c of cells) c.facts = { ...c.facts, phase: "waiting" };
    this.busy = true;
  }
  stop() {
    this.say({ do: "stop" });
  }
  end() {
    this.say({ do: "end" });
  }
  clear(cells: Cell[]) {
    this.tell();
    this.say({ do: "clear", ids: cells.map((c) => c.id) });
  }
  answer(text: string) {
    this.say({ do: "answer", text });
  }
  /** What the session knows of what is being written, or null: there is none, it is at work, or the answer would take long. */
  ask(ask: Question): Promise<Answer | null> {
    const file = ask.want === "files" || (ask.want === "list" && ask.file);
    if (!this.open || (this.session.phase !== "idle" && !file)) return Promise.resolve(null);
    const n = ++this.asked;
    return new Promise((done) => {
      const answer = (a: Answer | null) => {
        clearTimeout(late);
        this.asks.delete(n);
        done(a);
      };
      // The desk answers in time, but the line to it may be slow. Names have others who know them, and are not waited for as long.
      const names = ask.want === "list" && (ask.at === "name" || ask.at === "attr");
      const late = setTimeout(answer, ask.want === "about" ? 3000 : names ? 500 : 1500, null);
      this.asks.set(n, answer);
      this.say({ do: "know", n, ask });
    });
  }
  private asked = 0;
  private asks = new Map<number, (a: Answer | null) => void>();
  tellAbout(about: About) {
    this.about = about;
    ide.show("about");
  }
  watchNames(on: boolean) {
    this.wants = on;
    this.say({ do: "names", on });
  }
}
