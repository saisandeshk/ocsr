// One open book: how it is laid out, where you are in it, what is selected, marked and found. The components only draw this.
import type { PDFDocumentLoadingTask, PDFDocumentProxy, PDFPageProxy, PageViewport } from "pdfjs-dist";
import {
  destTop,
  headingAt,
  type BookInfo,
  type BookView,
  type Highlight,
  type Hit,
  type Place,
} from "../../../../shared/pdf";
import { api } from "../../core/api";
import { look, prefs } from "../../core/prefs.svelte";
import { sure } from "../../core/sure";
import { fail, toast } from "../../core/toast.svelte";
import { openFile } from "./engine";
import { Pieces } from "./pieces";
import { Pointing } from "./pointing.svelte";
import { textOf, Words, type Part, type Rect, type Spot } from "./text";

/** A page as laid out: its corner and size in the scroller, and how many pixels a point takes. */
export type Box = { n: number; x: number; y: number; w: number; h: number; scale: number };
type Row = { top: number; h: number; pages: Box[] };
/** Where to go: a place, or a stretch of text that lights up on arrival. */
export type Target = Place & { at?: number; end?: number; mark?: boolean };
const POINT = 96 / 72;
const GAP = 12;
const STEPS = [0.25, 0.33, 0.5, 0.67, 0.8, 0.9, 1, 1.1, 1.25, 1.5, 1.75, 2, 2.5, 3, 4, 5];
const between = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
const before = (a: Spot, b: Spot) => a[0] < b[0] || (a[0] === b[0] && a[1] <= b[1]);

export class Reading {
  id: string;
  info = $state.raw<BookInfo | null>(null);
  file = $state.raw<PDFDocumentProxy | null>(null);
  error = $state("");
  locked = $state(false);
  view = $state<BookView>({});
  marks = $state.raw<Highlight[]>([]);
  /** The scroller and what it shows. */
  el: HTMLElement | null = null;
  w = $state(0);
  h = $state(0);
  top = $state(0);
  left = $state(0);
  dpr = $state(devicePixelRatio);
  hurry = false;
  sel = $state.raw<{ a: Spot; b: Spot } | null>(null);
  picked = $state("");
  flash = $state.raw<{ page: number; from: number; to: number; y: number; key: number } | null>(null);
  find = $state({ open: false, q: "", hits: [] as Hit[], i: -1, busy: false, more: false, blank: false });
  private past = $state.raw<{ list: (Place & { on?: number })[]; at: number }>({ list: [], at: 0 });
  /** What stays put when the layout changes: a place, and where in the window it is. */
  private hold: { place: Place; x: number; vx: number; vy: number } = {
    place: { page: 1, y: 0 },
    x: 0.5,
    vx: 0,
    vy: 0,
  };
  private held = false;
  private task: PDFDocumentLoadingTask | null = null;
  private pages = new Map<number, Promise<PDFPageProxy>>();
  private wordsBy = new Map<number, Promise<Words>>();
  ready = new Map<number, Words>();
  private views = new Map<string, PageViewport>();
  private timer = 0;
  private gone = false;
  pointing: Pointing;

  constructor(id: string) {
    this.id = id;
    this.pointing = new Pointing(this);
  }

  /* ── Opening ─────────────────────────────────────────────────────────────── */

  /** Opens at a place, or where you last were in this book. */
  async open(from?: Place) {
    this.error = "";
    try {
      const i = await api.get<BookInfo>("/library/" + this.id);
      if (this.gone) return;
      const at = from || i.at;
      if (at) this.hold = { place: at, x: 0.5, vx: this.w / 2, vy: 0 };
      this.view = i.view;
      this.info = i;
      // There from the first moment: laid out from the top, the first pages would be asked for in vain.
      const b = at && this.box(at.page);
      if (b) this.top = b.y + (at.y ?? 0) * b.h;
      this.marks = i.marks;
      this.locked = !!i.locked;
      if (i.bad && !i.locked) this.error = i.bad;
      void this.openFile(undefined, at?.page);
    } catch (e: any) {
      this.error = e.message;
    }
  }
  /** What the pages need of the file, fetched for each at once. */
  private pieces?: Pieces;
  private opened = 0;
  private async openFile(password?: string, page = this.here?.page ?? 1) {
    const mine = ++this.opened;
    // One with a password, or from an older desk, is asked for in the usual way.
    const pieces = await Pieces.open(this.id, page).catch(() => undefined);
    if (this.gone || mine !== this.opened) return pieces?.abort();
    this.pieces = pieces;
    const task = openFile(this.id, password, pieces);
    let asked = !!password;
    const old = this.task;
    this.task = task;
    task.onPassword = async (answer: (p: string) => void) => {
      const { password: p } = asked ? {} : await api.get("/library/" + this.id + "/key").catch(() => ({}));
      asked = true;
      if (p) answer(p);
      else {
        this.locked = true;
        void task.destroy();
      }
    };
    try {
      const f = await task.promise;
      if (this.task !== task) return void task.destroy();
      this.pages.clear();
      this.views.clear();
      this.file = f;
      void old?.destroy();
    } catch (e: any) {
      if (this.task === task && !this.gone && !this.locked && !this.info?.bad) this.trouble = true;
    }
  }
  /** Set when a page or the file did not arrive; the next sign of life from the server tries again. */
  trouble = $state(false);
  retry() {
    if (this.info) {
      this.trouble = false;
      void this.openFile();
    } else void this.open();
  }
  async unlock(password: string) {
    await api.post(`/library/${this.id}/key`, { password });
    this.locked = false;
    this.error = "";
    await this.open();
  }
  async refresh() {
    const i = await api.get<BookInfo>("/library/" + this.id).catch(() => null);
    if (i && !this.gone) this.info = i;
  }
  close() {
    this.gone = true;
    this.keep();
    void this.task?.destroy();
  }

  /* ── Layout ──────────────────────────────────────────────────────────────── */

  /** Pages lie on paper in dark colors only when the rest of the desk is dark too. */
  dark = $derived(look.dark && (this.view.dark ?? prefs.darkPages));
  turn = $derived(this.view.turn || 0);
  zoom = $derived(this.view.zoom ?? "width");
  sizes = $derived.by(() => {
    const out: [number, number][] = [];
    const side = this.turn % 180 !== 0;
    for (const [n, w, h] of this.info?.sizes || []) for (let k = 0; k < n; k++) out.push(side ? [h, w] : [w, h]);
    return out;
  });
  roomForTwo = $derived(this.w >= 760);
  two = $derived(!!this.view.two && this.roomForTwo && this.sizes.length > 2);
  layout = $derived.by(() => {
    const { sizes, w, h, two, zoom, dpr, info } = this;
    if (!sizes.length || !w || !h) return { rows: [] as Row[], w: 0, h: 0 };
    const snap = (v: number) => Math.round(v * dpr) / dpr;
    const side = w < 560 ? 0 : GAP;
    const rows: Row[] = [];
    const cols = zoom === "text" && !this.turn && !two ? info!.column : undefined;
    let top = side ? GAP : 0;
    let width = w;
    for (let i = 0; i < sizes.length;) {
      const col = cols?.[i % 2];
      const pair = two && i > 0 && i + 1 < sizes.length ? [i, i + 1] : [i];
      const wide = pair.reduce((s, k) => s + sizes[k][0], 0);
      const tall = Math.max(...pair.map((k) => sizes[k][1]));
      const room = w - side * 2 - (pair.length - 1) * GAP;
      const fit = room / wide;
      // Fitted to the text, the white margins hang over the edges. A single page never grows past what is comfortable to read.
      const scale =
        typeof zoom === "number"
          ? zoom * POINT
          : zoom === "page"
            ? Math.min(fit, (h - GAP * 2) / tall)
            : cols
              ? Math.min((w - Math.max(24, side * 3)) / (Math.max(...cols.map(([a, b]) => b - a)) * wide), POINT * 2)
              : Math.min(fit, POINT * 1.75);
      const full = wide * scale + (pair.length - 1) * GAP;
      const line = Math.max(w, full + side * 2);
      const row: Row = { top: snap(top), h: snap(tall * scale), pages: [] };
      let x = col ? w / 2 - ((col[0] + col[1]) / 2) * wide * scale : (line - full) / 2;
      if (!col) width = Math.max(width, line);
      for (const k of pair) {
        const pw = snap(sizes[k][0] * scale);
        const ph = snap(sizes[k][1] * scale);
        row.pages.push({ n: k + 1, x: snap(x), y: row.top + snap((row.h - ph) / 2), w: pw, h: ph, scale });
        x += pw + GAP;
      }
      rows.push(row);
      top += row.h + GAP;
      i += pair.length;
    }
    return { rows, w: Math.round(width), h: Math.round(top - GAP + (side ? GAP : 0)) };
  });
  private rowOf = (n: number) => this.layout.rows[this.two ? n >> 1 : n - 1];
  box(n: number) {
    return this.rowOf(n)?.pages.find((b) => b.n === n);
  }
  private rowAt(y: number) {
    const r = this.layout.rows;
    let a = 0;
    let b = r.length - 1;
    while (a < b) {
      const m = (a + b + 1) >> 1;
      if (r[m].top <= y) a = m;
      else b = m - 1;
    }
    return a;
  }
  /** The pages worth drawing: those in sight and one row either side. */
  near = $derived.by(() => {
    const { rows } = this.layout;
    return rows.length
      ? rows.slice(Math.max(0, this.rowAt(this.top) - 1), this.rowAt(this.top + this.h) + 2).flatMap((r) => r.pages)
      : [];
  });
  inSight(n: number) {
    const b = this.box(n);
    return !!b && b.y < this.top + this.h && b.y + b.h > this.top;
  }
  /** How far a page is from the middle of the window. */
  away(n: number) {
    const b = this.box(n);
    return b
      ? Math.max(0, Math.abs(b.y + b.h / 2 - this.top - this.h / 2) - (b.h + this.h) / 2) +
          Math.abs(b.y + b.h / 2 - this.top - this.h / 2) * 0.01
      : 1e9;
  }
  placeAt(vy: number, vx = 0): Place & { x: number } {
    const y = this.top + vy;
    const r = this.layout.rows[this.rowAt(y)];
    if (!r) return { page: 1, y: 0, x: 0.5 };
    const b = r.pages.find((b) => this.left + vx <= b.x + b.w) || r.pages.at(-1)!;
    return { page: b.n, y: between((y - b.y) / b.h, 0, 1), x: (this.left + vx - b.x) / b.w };
  }
  here = $derived.by(() =>
    this.top + this.h >= this.layout.h - 2 && this.layout.rows.length
      ? { page: this.layout.rows.at(-1)!.pages.at(-1)!.n, y: this.h > this.layout.h ? 0 : 0.5 }
      : this.placeAt(this.h * 0.3),
  );
  heading = $derived(
    this.info
      ? headingAt(
          this.info.outline,
          this.top <= 2 ? this.placeAt(this.h * 0.3) : this.placeAt(Math.min(130, this.h * 0.25)),
        )
      : -1,
  );
  /** The number printed on a page, or its number in the file. */
  label(n: number) {
    return this.info?.labels?.[n - 1] || String(n);
  }
  percent = $derived.by(() => {
    const b = this.box(this.here.page);
    return b ? Math.round((b.scale / POINT) * 100) : 100;
  });

  /** Called after every change of layout: puts back what was under the eye, or under the pointer that zooms. */
  settle() {
    const { place, x, vx, vy } = this.hold;
    const b = this.box(place.page);
    if (!this.el || !b) return;
    const { scrollTop, scrollLeft } = this.el;
    this.el.scrollTo({ top: b.y + (place.y ?? 0) * b.h - vy, left: b.x + x * b.w - vx, behavior: "instant" });
    this.top = this.el.scrollTop;
    this.left = this.el.scrollLeft;
    if (this.top !== scrollTop || this.left !== scrollLeft) this.held = true; /* its own event is on the way */
  }
  /** Moves the window over the pages a little, and holds on to what it shows then. */
  nudge(by: number) {
    if (!this.el || !by) return;
    this.el.scrollTop += by;
    this.top = this.el.scrollTop;
    this.grip(0, 0);
  }
  private grip(vx: number, vy: number) {
    const p = this.placeAt(vy, vx);
    this.hold = { place: p, x: p.x, vx, vy };
  }
  scrolled() {
    const el = this.el!;
    const far = Math.abs(el.scrollTop - this.top);
    this.hurry = far > this.h * 0.6;
    this.top = el.scrollTop;
    this.left = el.scrollLeft;
    if (this.held) this.held = false;
    else this.grip(0, 0);
    this.pointing.passed();
    // Who reads on where they went does not want to go back any more.
    if (this.leapt !== null && Math.abs(this.top - this.leapt) > this.h * 2.5) this.leapt = null;
  }
  resize(w: number, h: number) {
    this.dpr = devicePixelRatio;
    if (w && h) {
      this.w = w;
      this.h = h;
    }
  }

  set(change: Partial<BookView>, at?: { x: number; y: number }) {
    if (at) this.grip(at.x, at.y);
    else this.grip(this.w / 2, change.zoom === undefined || change.zoom === "page" ? 0 : this.h * 0.3);
    if (change.zoom === "width" || change.zoom === "page" || change.zoom === "text" || change.turn !== undefined)
      this.hold = { ...this.hold, x: 0.5, vx: this.w / 2 };
    this.look(change);
  }
  /** Changes what does not move the pages. */
  look(change: Partial<BookView>) {
    this.view = { ...this.view, ...change };
    clearTimeout(this.timer);
    this.timer = window.setTimeout(() => this.keep(), 500);
  }
  /** Writes down how the book is looked at, if that has changed. */
  keep() {
    if (!this.timer) return;
    clearTimeout(this.timer);
    this.timer = 0;
    void api.patch("/library/" + this.id, { view: $state.snapshot(this.view) }, { keepalive: true }).catch(() => {});
  }
  zoomBy(by: number, at?: { x: number; y: number }) {
    this.set({ zoom: between((this.percent / 100) * by, 0.2, 5) }, at);
  }
  zoomStep(d: 1 | -1) {
    const z = this.percent / 100;
    const next = d > 0 ? STEPS.find((s) => s > z + 0.015) : STEPS.findLast((s) => s < z - 0.015);
    if (next) this.set({ zoom: next });
  }

  /* ── Going places ────────────────────────────────────────────────────────── */

  go(t: Target) {
    const page = between(Math.round(t.page), 1, this.sizes.length || 1);
    const b = this.box(page);
    const text = t.at !== undefined;
    if (!b || !this.el) {
      this.hold = { place: { page, y: t.y ?? 0 }, x: 0.5, vx: this.w / 2, vy: 0 };
      if (text || t.mark) this.later = t;
      return;
    }
    const y = text ? this.ready.get(page)?.rects(t.at!, t.end!, this.shape(page)!)[0]?.y : t.y;
    this.hold = {
      place: { page, y: y ?? 0 },
      x: 0.5,
      vx: this.w / 2,
      vy: text ? this.h * 0.28 : y ? Math.min(28, this.h * 0.08) : GAP * +(this.w >= 560),
    };
    this.settle();
    if (text && y === undefined)
      void this.words(page).then(
        () => !this.gone && this.go(t),
        () => {},
      );
    else if (text || t.mark)
      this.flash = { page, from: t.at ?? 0, to: t.end ?? 0, y: t.y ?? 0, key: performance.now() };
  }
  private later: Target | null = null;
  arrived() {
    const t = this.later;
    this.later = null;
    if (t) this.go(t);
  }
  /** What is at the top edge, which may be the end of the page before the one that is read. */
  private now = () => ({ ...this.placeAt(0), on: this.here.page });
  /** Goes there and remembers where you were, for Back. */
  jump(t: Target) {
    this.leapt = null;
    const now = this.now();
    const { list, at } = this.past;
    if (Math.abs(now.page - t.page) + Math.abs((now.y ?? 0) - (t.y ?? 0)) > 0.05 || t.at !== undefined)
      this.past = { list: [...list.slice(0, at), now, { page: t.page, y: t.y }].slice(-100), at: Math.min(99, at + 1) };
    this.go(t);
  }
  /** Where a jump from the middle of a sentence has led. The way back is offered for as long as they stay there. */
  leapt = $state<number | null>(null);
  leap(t: Target) {
    this.jump(t);
    this.leapt = this.top;
  }
  back = $derived(this.past.at > 0 ? this.past.list[this.past.at - 1] : null);
  forth = $derived(this.past.at < this.past.list.length - 1 ? this.past.list[this.past.at + 1] : null);
  travel(d: 1 | -1) {
    const { list, at } = this.past;
    const to = list[at + d];
    if (!to) return;
    this.leapt = null;
    const next = [...list];
    next[at] = this.now();
    this.past = { list: next, at: at + d };
    const b = this.box(to.page);
    if (b) {
      this.hold = { place: to, x: 0.5, vx: this.w / 2, vy: 0 };
      this.settle();
    }
  }
  turnPage(d: 1 | -1) {
    const i = this.rowAt(this.top + this.h * 0.4);
    const r = this.layout.rows[between(i + d, 0, this.layout.rows.length - 1)];
    if (r) this.go({ page: r.pages[0].n });
  }
  /** Where a link inside the file leads. */
  async resolve(dest: any): Promise<Place | null> {
    const f = this.file;
    const d = typeof dest === "string" ? await f?.getDestination(dest) : dest;
    if (!f || !Array.isArray(d)) return null;
    const page = (typeof d[0] === "object" ? await f.getPageIndex(d[0]) : d[0]) + 1;
    const top = destTop(d);
    if (top === null) return { page };
    const v = this.shape(page) || (await this.page(page), this.shape(page)!);
    return { page, y: between(v.convertToViewportPoint(typeof d[2] === "number" ? d[2] : 0, top)[1] / v.height, 0, 1) };
  }

  /* ── Pages and their words ───────────────────────────────────────────────── */

  private loaded = new Map<number, PDFPageProxy>();
  page(n: number): Promise<PDFPageProxy> {
    let p = this.pages.get(n);
    if (!p) {
      const f = this.file;
      if (!f) return Promise.reject(new Error("Not open yet."));
      p = Promise.resolve(this.pieces?.want(n))
        .then(() => f.getPage(n))
        .then((x) => {
          this.loaded.set(n, x);
          return x;
        });
      p.catch(() => this.pages.delete(n));
      this.pages.set(n, p);
    }
    return p;
  }
  /** The page's own geometry, turned the way you turned it. */
  shape(n: number): PageViewport | undefined {
    const key = n + ":" + this.turn;
    const have = this.views.get(key);
    const p = this.loaded.get(n);
    if (have || !p) return have;
    const v = p.getViewport({ scale: 1, rotation: (p.rotate + this.turn) % 360 });
    this.views.set(key, v);
    return v;
  }
  words(n: number): Promise<Words> {
    let w = this.wordsBy.get(n);
    if (!w) {
      w = this.page(n).then(async (p) => {
        const c = await p.getTextContent();
        const x = new Words(c.items as any, c.styles);
        this.ready.set(n, x);
        return x;
      });
      w.catch(() => this.wordsBy.delete(n));
      this.wordsBy.set(n, w);
    }
    return w;
  }
  /** Fetches what the next pages need, so that they are here before you are. */
  async ahead() {
    const n = this.here.page;
    for (let k = 1; k < 5 && !this.gone && this.here.page === n; k++)
      if (n + k <= this.sizes.length) await this.words(n + k).catch(() => {});
  }
  /** Lets go of what pages far away have parsed. */
  leave(n: number) {
    if (this.loaded.size > 30)
      for (const [k, p] of this.loaded)
        if (Math.abs(k - n) > 12)
          try {
            p.cleanup();
            this.loaded.delete(k);
            this.pages.delete(k);
          } catch {}
  }

  /* ── Selecting and marking ───────────────────────────────────────────────── */

  range = $derived.by((): [Spot, Spot] | null => {
    const s = this.sel;
    return !s || (s.a[0] === s.b[0] && s.a[1] === s.b[1]) ? null : before(s.a, s.b) ? [s.a, s.b] : [s.b, s.a];
  });
  /** The point of the text under the pointer. */
  spot(x: number, y: number): { page: number; at: number; on: boolean } | null {
    const r = this.el!.getBoundingClientRect();
    const px = x - r.left + this.left;
    const py = y - r.top + this.top;
    const row = this.layout.rows[this.rowAt(py)];
    if (!row) return null;
    const b = row.pages.find((b) => px <= b.x + b.w + GAP / 2) || row.pages.at(-1)!;
    const w = this.ready.get(b.n);
    const v = this.shape(b.n);
    return w && v ? { page: b.n, ...w.at((px - b.x) / b.w, (py - b.y) / b.h, v) } : null;
  }
  private async parts([a, b]: [Spot, Spot]): Promise<Part[]> {
    const out: Part[] = [];
    for (let n = a[0]; n <= b[0]; n++) {
      const words = await this.words(n);
      out.push({ page: n, words, from: n === a[0] ? a[1] : 0, to: n === b[0] ? b[1] : words.text.length });
    }
    return out;
  }
  /** What is selected, cleaned up; at once when its pages are in memory, as they are after dragging over them. */
  async text(range = this.range) {
    return range ? textOf(await this.parts(range)) : { text: "", code: false };
  }
  textNow(range = this.range) {
    if (!range) return null;
    const out: Part[] = [];
    for (let n = range[0][0]; n <= range[1][0]; n++) {
      const words = this.ready.get(n);
      if (!words) return null;
      out.push({
        page: n,
        words,
        from: n === range[0][0] ? range[0][1] : 0,
        to: n === range[1][0] ? range[1][1] : words.text.length,
      });
    }
    return textOf(out);
  }
  /** Where a stretch of text lies on one page. */
  rects(n: number, a: Spot, b: Spot): Rect[] {
    const w = this.ready.get(n);
    const v = this.shape(n);
    return !w || !v || n < a[0] || n > b[0] ? [] : w.rects(n === a[0] ? a[1] : 0, n === b[0] ? b[1] : w.text.length, v);
  }
  /** Marks what is selected. With `open` the mark is picked in the same step, so that what floats beside it stays. */
  async mark(kind: Highlight["kind"], open = false) {
    const r = this.range;
    if (!r) return;
    const { text } = await this.text(r);
    const m: Highlight = {
      id: crypto.randomUUID().slice(0, 8),
      kind,
      from: r[0],
      to: r[1],
      text: text.slice(0, 8000),
      made: Date.now(),
    };
    this.sel = null;
    if (open) this.picked = m.id;
    this.save(m);
  }
  save(m: Highlight) {
    const was = this.marks;
    this.marks = [...was.filter((x) => x.id !== m.id), m].sort(
      (a, b) => a.from[0] - b.from[0] || a.from[1] - b.from[1],
    );
    sure("put", `/library/${this.id}/marks/${m.id}`, m).catch((e) => {
      this.marks = was;
      fail(e);
    });
  }
  unmark(m: Highlight) {
    this.marks = this.marks.filter((x) => x.id !== m.id);
    if (this.picked === m.id) this.picked = "";
    toast(m.note ? "Removed the highlight and its note" : "Removed the highlight", {
      action: { label: "Undo", run: () => this.save(m) },
    });
    sure("del", `/library/${this.id}/marks/${m.id}`).catch((e) => {
      this.marks = [...this.marks, m];
      fail(e);
    });
  }
  /** The mark under a point, the smallest when they overlap. */
  markAt(s: { page: number; at: number; on: boolean } | null) {
    return s?.on
      ? this.marks
          .filter((m) => before(m.from, [s.page, s.at]) && before([s.page, s.at], m.to))
          .sort((a, b) => a.text.length - b.text.length)[0]
      : undefined;
  }

  /* ── Find ────────────────────────────────────────────────────────────────── */

  private asked: AbortController | null = null;
  async search(q: string) {
    this.find.q = q;
    this.asked?.abort();
    if (!q.trim()) {
      Object.assign(this.find, { hits: [], i: -1, busy: false, more: false });
      return;
    }
    const stop = (this.asked = new AbortController());
    this.find.busy = true;
    try {
      await new Promise((r) => setTimeout(r, 90));
      if (stop.signal.aborted) return;
      const { hits, more, blank } = await api.get<{ hits: Hit[]; more: boolean; blank?: boolean }>(
        `/library/${this.id}/find?q=${encodeURIComponent(q)}`,
        { signal: stop.signal },
      );
      const from = this.placeAt(0);
      const i = hits.findIndex((h) => h.page > from.page || (h.page === from.page && this.isBelow(h, from.y ?? 0)));
      Object.assign(this.find, { hits, more, blank: !!blank, busy: false, i: hits.length ? Math.max(0, i) : -1 });
      if (hits.length) this.toHit(false);
    } catch (e: any) {
      if (e.name !== "AbortError") {
        this.find.busy = false;
        fail(e);
      }
    }
  }
  private isBelow(h: Hit, y: number) {
    const w = this.ready.get(h.page);
    const v = this.shape(h.page);
    return !w || !v || (w.rects(h.at, h.end, v)[0]?.y ?? 1) >= y;
  }
  hit = $derived(this.find.open ? this.find.hits[this.find.i] : undefined);
  next(d: 1 | -1) {
    const n = this.find.hits.length;
    if (n) {
      this.find.i = (this.find.i + d + n) % n;
      this.toHit();
    }
  }
  pickHit(i: number) {
    this.find.i = i;
    this.toHit();
  }
  /** Shows the current hit. Nothing moves when it is in sight already. */
  private toHit(sure = true) {
    const h = this.hit;
    if (!h) return;
    const b = this.box(h.page);
    const w = this.ready.get(h.page);
    const v = this.shape(h.page);
    const r = b && w && v ? w.rects(h.at, h.end, v)[0] : undefined;
    if (r && b) {
      const y = b.y + r.y * b.h - this.top;
      if (y > 40 && y < this.h - 60) return;
    }
    if (this.past.list.at(-1)?.page !== h.page || sure) {
      if (!this.searching) {
        this.jump({ page: h.page, at: h.at, end: h.end });
        this.searching = true;
      } else this.go({ page: h.page, at: h.at, end: h.end });
      this.flash = null;
    }
  }
  /** Leafing through the hits counts as one step for Back. */
  searching = false;
  shut() {
    this.find.open = false;
    this.searching = false;
    this.asked?.abort();
  }
}
