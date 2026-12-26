// What the words of a page point to, and the one card that shows it. The pointer has to rest on such words, a click or a key
// opens it at once. What it shows is fetched while the pointer still rests.
import { sentenceAt, type Cited, type Entry, type Paper, type Point } from "../../../../shared/papers";
import type { Box } from "../../../../shared/cut";
import type { Pin } from "../../../../shared/pdf";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import type { Reading } from "./reading.svelte";

/** `entry`: the words are the beginning of that entry of the bibliography itself, and ask where it is cited. */
export type Spot = Point & { entry?: number };
/** Where an entry is cited. */
export type Place = { page: number; at: number; end: number };
type Open = {
  page: number;
  spot: Spot;
  /** It stays until it is closed, wherever the pointer goes. */ held: boolean;
  /** For a figure: where it lies on its page. Null when that could not be told. */ box: Box | null;
};
export const NOWHERE = "Not found on arXiv, Semantic Scholar or Crossref.";
const REST = 250;
const LEAVE = 320;

export class Pointing {
  paper = $state.raw<Paper | null>(null);
  open = $state.raw<Open | null>(null);
  /** The card, once it stands. */
  card: HTMLElement | null = null;
  /** The words that a key has reached. */
  at = $state("");
  private r: Reading;
  private timer = 0;
  private asked = false;
  /** What the pointer is over, and since it has moved there, where it came to rest. */
  private rest: { x: number; y: number; moved: boolean; go: () => void } | null = null;
  private far = Infinity;
  private cuts = new Map<number, Promise<Box | null>>();

  constructor(r: Reading) {
    this.r = r;
  }
  /** Asked for once, as soon as the book is open. */
  async load() {
    if (this.asked) return;
    this.asked = true;
    this.paper = await api.get<Paper>(`/library/${this.r.id}/paper`).catch(() => ((this.asked = false), null));
    // The answer waits until the words have been read. Whoever opened the book before that has thin contents, and may have
    // missed being told.
    if (this.paper && !this.r.info?.read) void this.r.refresh();
  }

  static key = (page: number, s: Spot) => `${page}:${s.at}`;
  spots(page: number): Spot[] {
    const p = this.paper;
    if (!p) return [];
    // The number of an entry, or its first name.
    const heads = p.entries.flatMap((e, entry): Spot[] =>
      e.page === page && this.places.has(entry)
        ? [{ entry, at: e.at, end: e.at + (e.label ? e.label.length + 2 : Math.max(3, e.text.search(/[,.\s]/))) }]
        : [],
    );
    return heads.length ? [...(p.points[page] ?? []), ...heads] : (p.points[page] ?? []);
  }
  places = $derived.by(() => {
    const out = new Map<number, Place[]>();
    for (const [page, list] of Object.entries(this.paper?.points ?? {}))
      for (const p of list)
        for (const c of p.cites ?? []) {
          if (!out.has(c)) out.set(c, []);
          out.get(c)!.push({ page: +page, at: p.at, end: p.end });
        }
    return out;
  });
  cutOf(i: number): Promise<Box | null> {
    const t = this.paper!.things[i];
    if (!t.room) return Promise.resolve(t.box ?? null);
    let c = this.cuts.get(i);
    if (!c) {
      c = api.get<{ box: Box | null }>(`/library/${this.r.id}/cut/${i}`).then((x) => x.box);
      c.catch(() => this.cuts.delete(i));
      this.cuts.set(i, c);
    }
    return c;
  }
  /** While the reader reads: where the figures lie that the pages in sight speak of. */
  async ahead() {
    await this.load();
    const { page } = this.r.here;
    const p = this.paper;
    if (!p) return;
    const near = [page, page + 1]
      .flatMap((n) => p.points[n] ?? [])
      .flatMap((x) => (x.thing === undefined ? [] : [x.thing]));
    for (const i of new Set(near)) {
      if (this.r.here.page !== page) return;
      await this.cutOf(i).catch(() => {});
    }
  }

  /* ── When it opens, and when it goes ─────────────────────────────────────── */

  is = (page: number, s: Spot) => this.open?.page === page && this.open.spot.at === s.at;
  enter(page: number, s: Spot, e: PointerEvent) {
    if (e.buttons || e.pointerType === "touch") return;
    clearTimeout(this.timer);
    if (this.is(page, s)) return;
    const go = () => void this.show(page, s).catch(() => {});
    this.rest = { x: e.clientX, y: e.clientY, moved: false, go };
    if (s.thing !== undefined) void this.cutOf(s.thing).catch(() => {});
  }
  /** A hand that still moves has not come to rest. And one that has not moved at all asks nothing: the words came to it, on a
   *  page that was scrolled or has just been opened. */
  move(e: PointerEvent) {
    const w = this.rest;
    if (!w || (w.moved && Math.hypot(e.clientX - w.x, e.clientY - w.y) < 7)) return;
    Object.assign(w, { x: e.clientX, y: e.clientY, moved: true });
    clearTimeout(this.timer);
    this.timer = window.setTimeout(w.go, REST);
  }
  leave() {
    this.rest = null;
    clearTimeout(this.timer);
    this.far = Infinity;
    if (this.open && !this.open.held) this.timer = window.setTimeout(() => this.shut(), LEAVE);
  }
  /** The pointer is somewhere else on the pages. On its way to the card it has all the time it needs. */
  pass(x: number, y: number) {
    if (!this.card || !this.open || this.open.held || this.rest) return;
    const b = this.card.getBoundingClientRect();
    const far = Math.hypot(Math.max(b.left - x, 0, x - b.right), Math.max(b.top - y, 0, y - b.bottom));
    if (far < this.far - 1) this.leave();
    this.far = far;
  }
  /** It is in the card. */
  stay = () => clearTimeout(this.timer);
  async show(page: number, spot: Spot, held = false) {
    clearTimeout(this.timer);
    const { rest } = this;
    const box = spot.thing === undefined ? null : await this.cutOf(spot.thing).catch(() => null);
    if (held || this.rest === rest) this.open = { page, spot, held, box };
  }
  /** The words that it belongs to have left the window, and it goes with them. */
  passed() {
    const o = this.open;
    if (!o) return;
    const b = this.r.box(o.page);
    const [q] = this.r.rects(o.page, [o.page, o.spot.at], [o.page, o.spot.end]);
    const y = b && q ? b.y + (q.y + q.h / 2) * b.h - this.r.top : -1;
    if (y < 0 || y > this.r.h) this.shut();
  }
  shut() {
    clearTimeout(this.timer);
    // The keys do not go with the card.
    if (this.card?.contains(document.activeElement)) this.r.el?.focus({ preventScroll: true });
    this.rest = null;
    this.open = null;
    this.at = "";
  }
  hold() {
    if (this.open && !this.open.held) this.open = { ...this.open, held: true };
  }

  /* ── What it holds ───────────────────────────────────────────────────────── */

  /** The sentence that the words stand in. A heading over it has no full stop, and is still none of it. */
  sentence(page: number, s: Point): [number, number] {
    const w = this.r.ready.get(page);
    if (!w) return [s.at, s.end];
    const [a, b] = sentenceAt(w.text, s.at, s.end);
    const [from, to] = w.paragraph(s.at);
    const opens = from > a && !/^\p{Ll}/u.test(w.text.slice(from));
    const ends = to < b && to >= s.end && !/^\s*\p{Ll}/u.test(w.text.slice(to));
    return [opens ? from : a, ends ? to : b];
  }
  said(page: number, s: Point) {
    const w = this.r.ready.get(page);
    return w
      ? w.text
          .slice(...this.sentence(page, s))
          .replace(/-\n(?=\p{Ll})/gu, "")
          .replace(/\s+/g, " ")
          .trim()
      : "";
  }
  /** Goes to some words, or to a piece of a page, and offers the way back. */
  async goTo(t: Place | { page: number; box: Box }) {
    this.shut();
    if ("at" in t) return this.r.leap({ page: t.page, at: t.at, end: t.end });
    await this.r.page(t.page);
    const v = this.r.shape(t.page)!;
    const [x0, y0, x1, y1] = t.box;
    const top = Math.min(v.convertToViewportPoint(x0, y1)[1], v.convertToViewportPoint(x1, y0)[1]);
    this.r.leap({ page: t.page, y: Math.max(0, top / v.height) });
  }

  /** The paper that an entry means is asked for on the web, and remembered with this one. */
  async find(entry: number): Promise<Cited | null> {
    const c = await api.post<Cited | null>(`/library/${this.r.id}/cited/${entry}`);
    if (c && this.r.info)
      this.r.info = { ...this.r.info, cited: [c, ...(this.r.info.cited ?? []).filter((x) => x.entry !== entry)] };
    return c;
  }

  /** Opens it as a tab beside this one, or brings that tab forward. */
  bring(c: Cited) {
    const { title, by, id, url } = c;
    if (id || c.paper) desk.add({ kind: "pdf", ref: id, url: id ? undefined : url, title, by });
    else desk.add({ kind: "site", url, title });
  }
  search(e: Entry) {
    const q = e.title ? `"${e.title}" ${e.authors?.split(/,| and /)[0] ?? ""}`.trim() : e.text.slice(0, 200);
    const title = (e.title ?? e.text).slice(0, 80);
    desk.add({ kind: "site", title, url: "https://duckduckgo.com/?q=" + encodeURIComponent(q) });
  }

  /* ── Kept in view ────────────────────────────────────────────────────────── */

  get pins(): Pin[] {
    return this.r.view.pins ?? [];
  }
  /** In the corner first, and each further one a little lower. */
  pin(name: string, page: number, box: Box) {
    const id = `${page}:${box.map(Math.round).join()}`;
    if (this.pins.some((p) => p.id === id)) return;
    const wide = box[2] - box[0];
    const w = Math.round(
      Math.max(150, Math.min(this.r.w * 0.46, wide * 1.2, (this.r.h * 0.5 * wide) / (box[3] - box[1]))),
    );
    const y = Math.min(0.8, 0.02 + this.pins.length * 0.12);
    this.r.look({ pins: [...this.pins, { id, name, page, box, x: 0.98, y, w }] });
  }
  change(id: string, change: Partial<Pin>) {
    this.r.look({ pins: this.pins.map((p) => (p.id === id ? { ...p, ...change } : p)) });
  }
  unpin(id: string) {
    this.r.el?.focus({ preventScroll: true });
    this.r.look({ pins: this.pins.filter((p) => p.id !== id) });
  }
}
