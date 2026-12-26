// Draws the cells of a text in one editor. It stays an ordinary editor: above each cell there is room for its line, below
// it for its results, and a text cell that nobody writes in has its source folded away under what it reads like.
import { mount, unmount, type Component } from "svelte";
import type * as M from "monaco-editor/editor/editor.api.js";
import type { Call, Output } from "../../../../shared/cells";
import { api, enc } from "../../core/api";
import { chord, press } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { emit } from "../../core/events.svelte";
import { prefs } from "../../core/prefs.svelte";
import { toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import Menu from "../../ui/Menu.svelte";
import { drawn } from "../shapes/shapes.svelte";
import type { Book, Cell } from "./book.svelte";
import * as edit from "./edit";
import Head from "./Head.svelte";
import { itemsFor } from "./items";
import Play from "./Play.svelte";
import { slug } from "./prose";
import Rest from "./Rest.svelte";
import type { Host } from "./results";
import Results from "./Results.svelte";
import { openTable } from "./table";
import "./cells.css";

export type Ed = M.editor.IStandaloneCodeEditor & {
  setHiddenAreas(ranges: M.IRange[], source: unknown): void;
  getBottomForLineNumber(line: number, zones?: boolean): number;
};
/** Runs and stays, goes to the next cell, or makes a new one. */
export type After = "stay" | "next" | "new";
type What = "head" | "prose" | "out";
const GAP = 14; // above a cell, for the line between it and the one before
const NEAR = 900; // drawn this far outside the view, so that scrolling finds it there
const parts: Record<What, Component<any>> = { head: Head, prose: Rest, out: Results };

class Zone implements M.editor.IViewZone {
  id = "";
  what: What;
  cell: Cell;
  afterLineNumber = 0;
  heightInPx = 0;
  ordinal: number;
  showInHiddenAreas = true;
  suppressMouseDown = true;
  domNode = document.createElement("div");
  marginDomNode = document.createElement("div");
  drop: (() => void) | null = null;
  constructor(what: What, cell: Cell, ordinal: number) {
    this.what = what;
    this.cell = cell;
    this.ordinal = ordinal;
    this.domNode.className = "cell-zone " + what;
    this.marginDomNode.className = "cell-margin " + what;
    // What is done in it is not done to the text: marking words, the browser's own menu for a picture.
    if (what !== "head") for (const e of ["mousedown", "contextmenu"]) this.domNode.addEventListener(e, stop);
    this.marginDomNode.addEventListener("mousedown", stop);
  }
}

const stop = (e: Event) => e.stopPropagation();

export class Stage {
  ed: Ed;
  book: Book;
  private root: HTMLElement;
  private menu: any;
  private chosen: Cell | null = null;
  /** Text cells that show their source. */
  private open = new Set<Cell>();
  /** Where the cursor is. */ here = $state.raw<Cell | null>(null);
  private zones: Zone[] = [];
  private order = new Map<Cell, number>();
  private marks: M.editor.IEditorDecorationsCollection;
  private off: (() => void)[] = [];
  private sizes: ResizeObserver;
  private frame = 0;
  private line = 0; // the one the cursor was on
  private quiet = false; // the cursor is moved by us
  private pending: M.editor.ICursorPositionChangedEvent | null = null;
  private typed = 0;
  /** The cell that was run last by hand: what it gives should be seen. */
  private watched: {
    cell: Cell;
    top: number;
    /** It was asked for from elsewhere: it stays at the top until the reader does something, whatever comes above it. */
    pinned?: boolean;
  } | null = null;
  /** Cells that run one after another: where they stop, the reader should be. */
  private batch: { cells: Cell[]; top: number } | null = null;

  constructor(ed: Ed, book: Book) {
    this.ed = ed;
    this.book = book;
    this.marks = ed.createDecorationsCollection();
    this.sizes = new ResizeObserver((all) => this.measured(all));
    const on = (d: M.IDisposable) => this.off.push(() => d.dispose());
    this.off.push(
      book.hear(() => {
        this.update();
        this.chase();
        const e = this.pending;
        this.pending = null;
        if (e) this.moved(e);
      }),
    );
    on(ed.onDidScrollChange((e) => {
      if (e.scrollLeftChanged) this.place();
      if (e.scrollTopChanged) this.later();
      if (this.watched?.pinned) this.watch();
    })); // prettier-ignore
    on(ed.onDidLayoutChange(() => {
      this.place();
      this.later();
      if (this.watched?.pinned) this.watch();
    })); // prettier-ignore
    on(ed.onDidChangeConfiguration(() => this.update()));
    on(ed.onDidChangeCursorPosition((e) => this.moved(e)));
    on(ed.onKeyDown((e) => this.key(e)));
    on(ed.onDidChangeModelContent((e) => {
      if (!e.isFlush && ed.hasTextFocus()) this.typed = Date.now();
    })); // prettier-ignore
    // Not a class: Monaco writes those of its node anew with every change of focus, the pane those around it.
    const root = (this.root = ed.getContainerDomNode());
    root.dataset.cells = "";
    this.off.push(() => delete root.dataset.cells);
    // Monaco takes what lies between lines for decoration and hides it from screen readers.
    const between = root.querySelector(".view-zones")!;
    between.removeAttribute("aria-hidden");
    this.off.push(() => between.setAttribute("aria-hidden", "true"));
    // The reader takes over.
    for (const e of ["wheel", "pointerdown", "keydown"] as const) {
      root.addEventListener(e, this.free, { capture: true, passive: true });
      this.off.push(() => root.removeEventListener(e, this.free, { capture: true }));
    }
    this.menu = mount(Menu, {
      target: document.body,
      props: { items: () => (this.chosen ? itemsFor(this, this.chosen) : []), width: 262 },
    });
    this.off.push(() => void unmount(this.menu));
    this.line = ed.getPosition()?.lineNumber ?? 1;
    this.place();
    this.update();
  }
  close() {
    cancelAnimationFrame(this.frame);
    this.off.forEach((f) => f());
    this.sizes.disconnect();
    if (this.ed.getModel()) {
      this.ed.changeViewZones((a) => this.zones.forEach((z) => a.removeZone(z.id)));
      this.ed.setHiddenAreas([], this);
      this.marks.clear();
    }
    this.zones.forEach((z) => z.drop?.());
  }

  private get row() {
    return this.ed.getOption(ide.monaco!.editor.EditorOption.lineHeight);
  }

  /* ── Where everything stands ─────────────────────────────────────────── */

  /** Results come under the last line of a cell, but above one empty line before the next: there one goes on writing. */
  private under(c: Cell) {
    const { to, end, mark } = c.at;
    return Math.max(mark, to < end && !this.ed.getModel()!.getLineContent(end).trim() ? end - 1 : end);
  }
  rests(c: Cell) {
    return c.at.kind === "text" && !this.open.has(c) && !!c.at.mark;
  }
  update() {
    const { ed, book } = this;
    const model = ed.getModel();
    if (!model || model !== book.doc.model) return;
    const { row } = this;
    for (const c of this.open) if (!book.cells.includes(c)) this.open.delete(c);
    // Zones after one line stand by their ordinal, which cannot be changed: a cell that moved gets new ones.
    const order = new Map<Cell, number>();
    let last = 0;
    book.cells.forEach((c, i) => {
      let n = this.order.get(c) ?? -1;
      if (n <= last) {
        const next = book.cells.slice(i + 1).map((x) => this.order.get(x) ?? -1).find((x) => x > last); // prettier-ignore
        n = next === undefined ? last + 4 : (last + next) / 2;
      }
      order.set(c, (last = n));
    });
    const had = new Map(this.zones.map((z) => [z.what + z.ordinal, z]));
    const now: Zone[] = [];
    const want = (what: What, cell: Cell, after: number, height: number) => {
      const ordinal = order.get(cell)! + (what === "out" ? 1e-6 : 0);
      let z = had.get(what + ordinal);
      if (z?.cell !== cell) z = undefined;
      if (z) had.delete(what + ordinal);
      else z = new Zone(what, cell, ordinal);
      now.push(z);
      if (z.id && z.afterLineNumber === after && (z.drop || z.heightInPx === height)) return;
      z.afterLineNumber = after;
      if (!z.drop || what === "head") z.heightInPx = height;
      changed.push(z);
    };
    const changed: Zone[] = [];
    const hidden: M.IRange[] = [];
    for (const c of book.cells) {
      const { mark, from, end, kind } = c.at;
      if (this.rests(c)) {
        hidden.push({ startLineNumber: mark, startColumn: 1, endLineNumber: end, endColumn: 1 });
        want("prose", c, mark - 1, c.tall || guess(c, row));
        continue;
      }
      want("head", c, (mark || from) - 1, mark ? GAP : GAP + row);
      if (kind === "code" && (c.outputs.length || c.facts.asks)) want("out", c, this.under(c), c.tall || guess(c, row));
    }
    // A text needs one line to stand on.
    if (
      hidden.length &&
      hidden.reduce((n, r) => n + r.endLineNumber - r.startLineNumber + 1, 0) >= model.getLineCount()
    )
      hidden.pop();
    this.order = order;
    const gone = [...had.values()];
    const draw = () => {
      this.folded = hidden.map((r) => [r.startLineNumber, r.endLineNumber]);
      ed.setHiddenAreas(hidden, this);
      if (!changed.length && !gone.length) return;
      ed.changeViewZones((a) => {
        for (const z of gone) {
          a.removeZone(z.id);
          z.drop?.();
        }
        for (const z of changed) z.id ? a.layoutZone(z.id) : (z.id = a.addZone(z));
      });
    };
    if (changed.length || gone.length || hidden.length) {
      this.still(() => {
        draw();
        this.zones = now;
      });
      this.near();
    }
    this.paint();
  }
  /** Bars and colors: the cell where one is, those that run, the lines that begin a cell. */
  private paint() {
    const { ed, book } = this;
    const line = ed.getPosition()?.lineNumber ?? 1;
    this.here = book.cells.findLast((c) => line >= (c.at.mark || c.at.from)) ?? null;
    this.root.dataset.cells = this.here && this.rests(this.here) ? "resting" : "";
    const list: M.editor.IModelDeltaDecoration[] = [];
    const model = ed.getModel()!;
    for (const c of book.cells) {
      const { mark, from, end, kind } = c.at;
      const bar = c.facts.phase === "running" ? "cell-runs" : c === this.here ? "cell-here" : "";
      if (bar)
        list.push({
          range: {
            startLineNumber: mark || from,
            startColumn: 1,
            endLineNumber: Math.max(mark || from, this.under(c)),
            endColumn: 1,
          },
          options: { marginClassName: bar, isWholeLine: true },
        });
      if (mark && !this.rests(c)) {
        const text = model.getLineContent(mark);
        const at = /^#+ ?%%+[ \t]*|^# In.*/.exec(text)?.[0].length ?? 0;
        list.push({
          range: { startLineNumber: mark, startColumn: 1, endLineNumber: mark, endColumn: at + 1 },
          options: { inlineClassName: "cell-mark" },
        });
        if (text.length > at)
          list.push({
            range: { startLineNumber: mark, startColumn: at + 1, endLineNumber: mark, endColumn: text.length + 1 },
            options: { inlineClassName: c.at.title ? "cell-title" : "cell-mark" },
          });
      }
      if (kind !== "code" && !this.rests(c) && from <= end)
        list.push({
          range: { startLineNumber: from, startColumn: 1, endLineNumber: end, endColumn: model.getLineMaxColumn(end) },
          options: { inlineClassName: "cell-text" },
        });
      if (c.facts.phase === "failed") list.push(...this.wrong(c));
      if (prefs.shapes) list.push(...this.made(c));
    }
    this.marks.set(list);
    for (const z of this.zones) {
      const runs = z.cell.facts.phase === "running";
      z.marginDomNode.classList.toggle("cell-runs", runs);
      z.marginDomNode.classList.toggle("cell-here", !runs && z.cell === this.here);
    }
  }
  /** What its lines made, at the end of each that still reads as it did. */
  private made(c: Cell): M.editor.IModelDeltaDecoration[] {
    const model = this.ed.getModel()!;
    return (c.facts.made ?? []).flatMap((s) => {
      const line = c.at.from + s.line - 1;
      if (line > c.at.to || model.getLineContent(line).trim() !== s.text) return [];
      const column = model.getLineMaxColumn(line);
      const range = { startLineNumber: line, startColumn: column, endLineNumber: line, endColumn: column };
      return [{ range, options: drawn(s) }];
    });
  }
  /** The owner's line where it went wrong, in this cell or in one before, as long as it still is that line. */
  private wrong(c: Cell): M.editor.IModelDeltaDecoration[] {
    const e = c.outputs.findLast((o) => o.t === "error");
    const call = e?.wrong[0]?.calls.findLast((x) => x.own && x.cell !== undefined);
    const at = call && this.book.cells.find((x) => x.id === call.cell);
    if (!at || at.edited || !call.line) return [];
    const n = at.at.from + call.line - 1;
    if (n > at.at.to) return [];
    const line = { startLineNumber: n, startColumn: 1, endLineNumber: n, endColumn: 1 };
    const part = { ...line, startColumn: (call.from ?? 0) + 1, endColumn: (call.to ?? 0) + 1 };
    return [
      { range: line, options: { isWholeLine: true, className: "cell-wrong", marginClassName: "cell-wrong" } },
      ...(call.to ? [{ range: part, options: { inlineClassName: "cell-wrong-part" } }] : []),
    ];
  }
  /** Zones reach as far as the text is wide and stay when it is scrolled sideways. */
  private place() {
    const l = this.ed.getLayoutInfo();
    const s = this.root.style;
    const wide = l.contentWidth - l.verticalScrollbarWidth;
    s.setProperty("--cells-w", wide + "px");
    s.setProperty("--cells-x", this.ed.getScrollLeft() + "px");
    s.setProperty("--cells-gap", GAP + "px");
    s.setProperty("--cells-row", this.row + "px");
    s.setProperty(
      "--cells-font",
      `400 ${this.ed.getOption(ide.monaco!.editor.EditorOption.fontSize)}px/${this.row}px var(--mono)`,
    );
  }

  /* ── Drawing only what is near ───────────────────────────────────────── */

  private later() {
    this.frame ||= requestAnimationFrame(() => {
      this.frame = 0;
      if (this.ed.getModel() === this.book.doc.model) this.near();
    });
  }
  /** The top of each zone, in order. */
  private *tops(): Iterable<[Zone, number]> {
    // All that stand between two lines one sees, one upon the other. A line that is folded away has no place to count from.
    const last = this.ed.getModel()!.getLineCount();
    for (let i = 0; i < this.zones.length;) {
      const next = this.shown(this.zones[i].afterLineNumber + 1);
      let to = i;
      let sum = 0;
      while (to < this.zones.length && this.shown(this.zones[to].afterLineNumber + 1) === next)
        sum += this.zones[to++].heightInPx;
      let y =
        next <= last
          ? this.ed.getTopForLineNumber(next) - sum
          : this.ed.getBottomForLineNumber(this.folded.at(-1)?.[1] === last ? this.folded.at(-1)![0] - 1 : last, false);
      for (; i < to; i++) {
        yield [this.zones[i], y];
        y += this.zones[i].heightInPx;
      }
    }
  }
  /** Lines of texts that show what they read like, not what they are written in. */
  private folded: [from: number, to: number][] = [];
  /** This line, or the next one that can be seen. */
  private shown(line: number) {
    for (const [from, to] of this.folded) if (line >= from && line <= to) line = to + 1;
    return line;
  }
  private near() {
    const top = this.ed.getScrollTop();
    const high = this.ed.getLayoutInfo().height;
    for (const [z, at] of this.tops()) {
      const near = at < top + high + NEAR && at + z.heightInPx > top - NEAR;
      if (near && !z.drop) this.draw(z);
      else if (!near && z.drop && !z.domNode.contains(document.activeElement)) {
        z.drop();
        z.drop = null;
      }
    }
  }
  private draw(z: Zone) {
    const props = { book: this.book, cell: z.cell, stage: this as Stage };
    const room = z.domNode.appendChild(document.createElement("div"));
    room.className = "cell-room";
    const all = [mount(parts[z.what], { target: room, props })];
    if (z.what === "head") all.push(mount(Play, { target: z.marginDomNode, props }));
    else this.sizes.observe(room);
    z.drop = () => {
      this.sizes.unobserve(room);
      all.forEach((x) => void unmount(x));
      z.domNode.replaceChildren();
      z.marginDomNode.replaceChildren();
    };
  }
  /** What was drawn has another height than its room. */
  private measured(all: ResizeObserverEntry[]) {
    const changed: Zone[] = [];
    for (const e of all) {
      const z = this.zones.find((z) => z.domNode === e.target.parentElement);
      const high = Math.ceil(e.borderBoxSize[0].blockSize);
      if (!z || !high || z.heightInPx === high) continue;
      changed.push(z);
      z.heightInPx = z.cell.tall = high;
    }
    if (!changed.length) return;
    this.still(() => this.ed.changeViewZones((a) => changed.forEach((z) => a.layoutZone(z.id))));
    this.watch();
    this.ed.render();
    this.later();
  }
  /** Changes what stands where, and keeps in place what is being read: the line one writes in, else what is at the top. */
  still(f: () => void, on?: Cell) {
    const { ed } = this;
    const top = ed.getScrollTop();
    const line = ed.getPosition()?.lineNumber ?? 1;
    const seen = ed.getVisibleRanges();
    const writes =
      Date.now() - this.typed < 4000 && seen.some((r) => line >= r.startLineNumber && line <= r.endLineNumber);
    if (!top && !on && !writes) return f();
    let at: () => number;
    const first = seen[0]?.startLineNumber ?? 1;
    const over = [...this.tops()].find(([z, y]) => y <= top && y + z.heightInPx > top && z.id);
    if (on) at = () => this.topOf(on);
    else if (writes) at = () => ed.getTopForLineNumber(line);
    else if (over) at = () => [...this.tops()].find(([z]) => z === over[0])?.[1] ?? ed.getTopForLineNumber(first);
    else at = () => ed.getTopForLineNumber(first);
    const was = at();
    f();
    const by = at() - was;
    if (Math.abs(by) <= 0.5) return;
    ed.setScrollTop(top + by, 1);
    // That was us, not the reader going somewhere else.
    for (const x of [this.watched, this.batch]) if (x) x.top += by;
  }
  private topOf(c: Cell) {
    for (const [z, y] of this.tops()) if (z.cell === c) return y;
    return this.ed.getTopForLineNumber(c.at.mark || c.at.from);
  }
  /** Brings what a cell gives into view, as long as nobody scrolls elsewhere: never so far that its own beginning leaves. */
  private watch() {
    const f = this.watched;
    const { ed } = this;
    if (!f) return;
    if (f.pinned) {
      if (!this.book.cells.includes(f.cell)) return void (this.watched = null);
      ed.setScrollTop(Math.max(0, this.topOf(f.cell) - 12), 1);
      return;
    }
    if (Math.abs(ed.getScrollTop() - f.top) > 2) return void (this.watched = null);
    const high = ed.getLayoutInfo().height;
    const out = [...this.tops()].find(([z]) => z.cell === f.cell && z.what === "out");
    if (!out) return;
    const bottom = out[1] + out[0].heightInPx + 60;
    const most = this.topOf(f.cell);
    const to = Math.min(most, bottom - high);
    if (to > ed.getScrollTop()) ed.setScrollTop(to, 1);
    f.top = ed.getScrollTop();
    if (!f.cell.busy) this.watched = null;
  }

  /* ── The cursor ──────────────────────────────────────────────────────── */

  private moved(e: M.editor.ICursorPositionChangedEvent) {
    // An edit moves the cursor first and says what it did afterwards: only then it is known which cell that is.
    if (this.book.late) return void (this.pending = e);
    const line = e.position.lineNumber;
    const from = this.line;
    this.line = line;
    if (this.quiet || e.source === "restoreState" || e.reason === 1) return this.paint();
    this.free();
    const cells = this.book.cells;
    const i = this.index(from);
    const j = this.index(line);
    // One step up or down goes to the next cell, also when that is text whose lines are folded away.
    const way = Math.sign(j - i);
    if (e.source === "keyboard" && Math.abs(j - i) > 1 && this.ed.getSelection()!.isEmpty()) {
      const between = cells.slice(Math.min(i, j) + 1, Math.max(i, j));
      const edge = way > 0 ? cells[j].at.mark || cells[j].at.from : cells[j].at.end;
      if (between.every((c) => this.rests(c)) && line === edge) return this.go(cells[i + way]);
    }
    const c = cells[j];
    const keep = e.source === "keyboard" && i === j;
    if (c && this.rests(c) && !keep) this.show(c);
    // Whoever leaves a text sees it as it reads.
    for (const o of this.open) if (o !== c && o.at.kind === "text") (this.open.delete(o), this.update());
    this.paint();
  }
  private index(line: number) {
    return this.book.cells.findLastIndex((c) => line >= (c.at.mark || c.at.from));
  }
  /** Shows the source of a text cell. */
  show(c: Cell, line?: number) {
    this.open.add(c);
    this.still(() => this.update(), c);
    if (line === undefined) return;
    this.quiet = true;
    this.ed.setPosition({
      lineNumber: Math.min(line, c.at.end),
      column: this.ed.getModel()!.getLineMaxColumn(Math.min(line, c.at.end)),
    });
    this.quiet = false;
    this.line = line;
    this.ed.focus();
    this.paint();
  }
  /** Puts the cursor in a cell, without showing the source of a text. */
  /** Nothing is held in its place any more. */
  private free = () => {
    if (this.watched?.pinned) this.watched = null;
  };
  go(c: Cell, focus = true) {
    this.free();
    const line = c.at.from <= c.at.to ? c.at.from : Math.max(c.at.mark, 1);
    this.quiet = true;
    this.ed.setPosition({ lineNumber: line, column: 1 });
    this.quiet = false;
    this.line = line;
    for (const o of this.open) if (o !== c) this.open.delete(o);
    this.update();
    const top = this.topOf(c);
    const high = this.ed.getLayoutInfo().height;
    const now = this.ed.getScrollTop();
    if (top < now) this.ed.setScrollTop(Math.max(0, top - 20), 0);
    else if (top + 90 > now + high) this.ed.setScrollTop(top - high + 160, 0);
    if (focus) this.ed.focus();
  }
  /** A click on what a cell gave means the cell, and the keys go on working. */
  choose(c: Cell) {
    const top = this.ed.getScrollTop();
    if (this.here !== c) {
      this.quiet = true;
      this.ed.setPosition({ lineNumber: Math.max(c.at.mark, c.at.to), column: 1 });
      this.quiet = false;
      this.line = this.ed.getPosition()!.lineNumber;
      this.paint();
    }
    this.ed.focus();
    this.ed.setScrollTop(top, 1);
  }
  /** A text shown as it reads is chosen, not written in: whoever begins to write opens it. */
  private key(e: M.IKeyboardEvent) {
    const c = this.here;
    if (!c || !this.rests(c) || e.altKey) return;
    const k = e.browserEvent.key;
    const more = e.ctrlKey || e.metaKey;
    // Vim's keys that only move are Vim's.
    const moves = prefs.vim && /^[hjklgGwbeWBE{}HMLnN:/?*#0$^zZ]$/.test(k);
    if (
      more ? !/^[vx/\[\]]$/i.test(k) : (k.length > 1 && !["Enter", "Backspace", "Delete", "Tab"].includes(k)) || moves
    )
      return;
    const writes = !more && k.length === 1 && !prefs.vim;
    this.show(c, writes || k === "Backspace" || k.toLowerCase() === "v" ? c.at.end : c.at.from);
    if (writes || (more && k.toLowerCase() === "v")) return;
    e.preventDefault();
    e.stopPropagation();
  }
  /** A text cell reads as text again. */
  rest(c: Cell) {
    this.open.delete(c);
    this.go(c);
  }

  /* ── What the owner does ─────────────────────────────────────────────── */

  /** The cells the selection touches, or the one with the cursor. */
  picked(): Cell[] {
    const s = this.ed.getSelection();
    if (!s) return [];
    const i = Math.max(0, this.index(s.startLineNumber));
    const j = this.index(s.endLineNumber);
    return this.book.cells.slice(i, Math.max(i, j) + 1);
  }
  start(list: Cell[]) {
    this.book.run(list);
    const c = list.findLast((c) => c.busy);
    if (c && list.length === 1) this.watched = { cell: c, top: this.ed.getScrollTop() };
    if (c) this.batch = list.length > 1 ? { cells: list.filter((x) => x.busy), top: this.ed.getScrollTop() } : null;
  }
  /** One of many has failed: it comes into view, unless the reader has gone somewhere else meanwhile. */
  private chase() {
    const b = this.batch;
    if (!b || b.cells.some((c) => c.facts.phase === "running")) return;
    const bad = b.cells.find((c) => c.facts.phase === "failed");
    if (!bad && b.cells.some((c) => c.busy)) return;
    this.batch = null;
    if (!bad || Math.abs(this.ed.getScrollTop() - b.top) > 40 || this.ed.hasTextFocus()) return;
    this.bring(bad, false);
  }
  /** Goes to a cell from elsewhere: it stands at the top of the view, and stays there while what is above it gets its height. */
  bring(c: Cell, focus = true) {
    this.go(c, focus);
    this.watched = { cell: c, top: this.ed.getScrollTop(), pinned: true };
    this.watch();
  }
  run(after: After) {
    const list = this.picked();
    const c = list.at(-1);
    if (!c) return;
    this.book.run(list);
    const next = this.book.cells[this.book.cells.indexOf(c) + 1];
    if (after === "stay") for (const x of list) this.open.delete(x);
    if (after === "stay") this.update();
    else if (after === "new" || !next) this.insert(c, "after");
    else this.go(next);
    if (c.busy) this.watched = { cell: c, top: this.ed.getScrollTop() };
  }
  more(c: Cell, at: HTMLElement) {
    this.chosen = c;
    const r = at.getBoundingClientRect();
    this.menu.openAt(r.right - 262, r.bottom + 4);
  }
  /** Puts the cursor where something was just written. */
  private write(line: number) {
    const c = this.book.cells[this.index(line)];
    if (!c) return;
    if (c.at.kind === "text") return this.show(c, line);
    this.go(c);
    this.quiet = true;
    this.ed.setPosition({ lineNumber: line, column: this.ed.getModel()!.getLineMaxColumn(line) });
    this.quiet = false;
    this.line = line;
  }
  insert(c: Cell, where: "after" | "before", text = false) {
    this.write(edit.insert(this.ed, c.at, where, { text, more: c !== this.book.cells.at(-1) }));
  }
  split(c: Cell) {
    if (this.rests(c)) return;
    const line = edit.split(this.ed, c.at);
    this.write(line);
    this.ed.setPosition({ lineNumber: line, column: 1 });
  }
  turn(c: Cell) {
    const line = c.at.mark || c.at.from;
    edit.turn(this.ed, c.at, c.source);
    this.write(line + 1);
  }
  remove(list: Cell[]) {
    const i = this.book.cells.indexOf(list[0]);
    edit.remove(this.ed, list[0].at, list.at(-1)!.at);
    const next = this.book.cells[Math.min(i, this.book.cells.length - 1)];
    if (next) this.go(next);
  }
  /** One place up or down. */
  move(c: Cell, by: -1 | 1) {
    const { cells } = this.book;
    const i = cells.indexOf(c);
    const o = cells[i + by];
    if (!o || !o.at.mark || !c.at.mark) return;
    const to = by > 0 ? edit.swap(this.ed, c.at, o.at).a : edit.swap(this.ed, o.at, c.at).b;
    const moved = this.book.cells[this.index(to)];
    if (moved) this.go(moved);
  }

  /* ── Out of a result ─────────────────────────────────────────────────── */

  host(cell: Cell): Host {
    const { book } = this;
    const name = book.path.split("/").pop()!;
    return {
      from: { title: name, ref: book.path },
      program: () => cell.source,
      controls: book.controls,
      place: (call) => {
        const c = call.cell === undefined ? undefined : book.cells.find((c) => c.id === call.cell);
        if (!c) return null;
        const line = c.at.from + (call.line ?? 1) - 1;
        return { name: c === cell ? "line" : `${this.nameOf(c.id)}, line`, line };
      },
      open: (call) => this.visit(call),
      table: (id, about) => openTable(book.path, id, about),
      add: async (module) => {
        await api.post("/python/add", { modules: [module], workspace: desk.ws!.id, path: book.path });
        this.start([cell]);
      },
      write: (line) => {
        edit.lead(this.ed, cell.at, line);
        this.ed.setPosition({ lineNumber: cell.at.from, column: line.length + 1 });
        this.ed.focus();
      },
      ask: () => emit("ask", { question: "What went wrong?" }),
      scroll: (dx, dy) => {
        this.ed.setScrollTop(this.ed.getScrollTop() + dy, 1);
        if (dx) this.ed.setScrollLeft(this.ed.getScrollLeft() + dx, 1);
      },
    };
  }
  /** How a cell is called. */
  nameOf(id?: string) {
    const i = this.book.cells.findIndex((c) => c.id === id);
    const c = this.book.cells[i];
    return c && (c.at.title || (c.facts.n ? `cell [${c.facts.n}]` : `cell ${i + 1}`));
  }
  visit(call: Call) {
    const line = call.line ?? 1;
    if (call.cell === undefined) return void ide.open(call.path!, { line, column: (call.from ?? 0) + 1 });
    const c = this.book.cells.find((c) => c.id === call.cell);
    if (!c) return;
    const at = Math.min(c.at.from + line - 1, c.at.end);
    this.ed.setPosition({ lineNumber: at, column: (call.from ?? 0) + 1 });
    this.ed.revealLineInCenterIfOutsideViewport(at, 0);
    this.ed.focus();
  }
  /** Beside the file, as in every notebook. */
  private beside(href: string) {
    const out = this.book.path.split("/").slice(0, -1);
    for (const p of decodeURI(href.split(/[?#]/)[0]).split("/")) p === ".." ? out.pop() : p !== "." && p && out.push(p);
    return out.join("/");
  }
  picture(href: string, cell?: Cell) {
    if (/^attachment:/i.test(href)) {
      const ref = cell?.facts.files?.[decodeURI(href.slice(11))];
      return ref ? "/api/cells/data/" + ref : "";
    }
    if (/^(https?|data|blob):/i.test(href)) return href;
    const here = this.beside(href);
    if (!ide.known.has(here)) {
      // Not beside it. Perhaps where the notebook was taken from: the desk is about to say.
      if (!this.book.ready) return "";
      if (this.book.from) return new URL(href, this.book.from).href;
    }
    return `/api/workspaces/${desk.ws!.id}/file/${enc(here)}?raw=1`;
  }
  follow(href: string) {
    if (href[0] !== "#") return void ide.open(this.beside(href));
    const want = slug(decodeURIComponent(href.slice(1)).replace(/-/g, " "));
    const c = this.book.cells.find(
      (c) =>
        c.at.kind === "text" &&
        c.source.split("\n").some((l) => /^#{1,6} /.test(l) && slug(l.replace(/^#+ /, "")) === want),
    );
    if (c) this.go(c);
    else toast("There is no such heading here.");
  }
}

/** How high something will be, before it was ever drawn. */
function guess(c: Cell, row: number) {
  if (c.at.kind === "text") return 24 + c.source.split("\n").length * 26;
  const one = (o: Output) =>
    o.t === "text"
      ? Math.min(24, o.lines.length) * row
      : o.t === "error"
        ? 90
        : o.control
          ? 40
          : o.size
            ? Math.min(600, o.size[1])
            : "text/html" in o.data
              ? 200
              : row;
  return Math.max(20, 16 + c.outputs.reduce((n, o) => n + one(o) + 8, 0));
}
