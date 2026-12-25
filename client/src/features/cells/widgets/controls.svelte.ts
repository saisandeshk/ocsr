// The controls of one file as a window has them: what the desk says of each (server/modules/cells/controls.ts), and what the
// hand does to them. A hand is ahead of the desk: what it moved shows at once, and nothing older takes it back.
import { SvelteMap } from "svelte/reactivity";
import {
  change,
  DEAD,
  partsOf,
  tied,
  type Asks,
  type Control,
  type Output,
  type Said,
} from "../../../../../shared/cells";
import type { Doc } from "../../../../../shared/types";
import { look } from "../../../core/prefs.svelte";

const NONE: Output[] = [];
/** A control and all it is made of. */
export function* inside(all: Controls, id: string, seen = new Set<string>()): Iterable<string> {
  if (seen.has(id)) return;
  seen.add(id);
  yield id;
  for (const x of partsOf(all.get(id)?.children)) yield* inside(all, x, seen);
}

export class Controls {
  private all = new SvelteMap<string, Control>();
  private sheets = new SvelteMap<string, Output[]>();
  /** Moved while a cell runs: their turn comes after it. */ waits = $state.raw<string[]>([]);
  /** The desk hears what is done here. */ live = $state(false);
  private say?: (m: Asks) => void;
  /** Moved here and not yet sent. */
  private news = new Map<string, Control>();
  private frame = 0;
  private n = 0;
  /** Which move of this window a value comes from, until the desk has heard of that. */
  private mine = new Map<string, Map<string, number>>();
  private heard = 0;

  /** Without `say` they are only shown. */
  constructor(say?: (m: Asks) => void) {
    this.say = say;
  }
  get(id: string): Control | undefined {
    return this.all.get(id);
  }
  /** What an Output holds. */
  sheet(id: string): Output[] {
    return this.sheets.get(id) ?? NONE;
  }
  /** Nobody listens to it any more. */
  dead(id: string) {
    return !!this.all.get(id)?.[DEAD];
  }

  /* ── From the desk ───────────────────────────────────────────────────── */

  /** `cells`: the names of the cells of the text. All others are Outputs. */
  hear(m: Said, cells: { has(id: string): boolean }) {
    if (m.all) {
      this.all.clear();
      this.sheets.clear();
      this.mine.clear();
      this.news.clear();
      this.n = this.heard = 0;
      this.live = !!this.say;
      for (const s of m.all) if (!cells.has(s.id)) this.sheets.set(s.id, s.outputs);
    }
    if (m.heard) this.heard = m.heard;
    for (const [id, c] of Object.entries(m.controls ?? {})) {
      if (!c) {
        this.all.delete(id);
        this.sheets.delete(id);
        this.mine.delete(id);
        continue;
      }
      const own = this.mine.get(id);
      const news = { ...c };
      for (const k of Object.keys(c)) {
        const n = own?.get(k);
        if (n === undefined) continue;
        if (n > this.heard) delete news[k];
        else own!.delete(k);
      }
      this.put(id, news);
    }
    for (const x of m.cells ?? []) {
      // One that is no control either was a cell, and was taken out of the text while it ran.
      if (cells.has(x.id) || !this.all.has(x.id)) continue;
      const s = { id: x.id, facts: {}, outputs: [...this.sheet(x.id)] };
      change(s, x);
      this.sheets.set(x.id, s.outputs);
    }
    if (m.waits) this.waits = m.waits;
  }
  /** Those that a page keeps. */
  fill(all: Record<string, Control>, sheets: Record<string, Output[]>) {
    for (const [id, c] of Object.entries(all)) this.all.set(id, c);
    for (const [id, s] of Object.entries(sheets)) this.sheets.set(id, s);
  }
  /** The line is down: what is moved now would be lost. */
  lost() {
    this.live = false;
    this.waits = [];
  }
  private put(id: string, state: Control) {
    const old = this.all.get(id);
    if (old && Object.entries(state).every(([k, v]) => old[k] === v)) return;
    this.all.set(id, { ...old, ...state });
  }

  /* ── To the desk ─────────────────────────────────────────────────────── */

  /** It has these values now, and what is tied to it as well. The desk hears the newest, once for every picture on the screen. */
  move(id: string, state: Control) {
    if (!this.live || this.dead(id)) return;
    this.put(id, state);
    this.news.set(id, { ...this.news.get(id), ...state });
    this.own(id, state);
    for (const [other, its] of tied(this.all.values(), id, state)) {
      if (!this.all.has(other)) continue;
      this.put(other, its);
      this.own(other, its);
    }
    if (!this.frame) this.send();
  }
  private own(id: string, state: Control) {
    let own = this.mine.get(id);
    if (!own) this.mine.set(id, (own = new Map()));
    // The one that is sent next, or right now.
    for (const k of Object.keys(state)) own.set(k, this.n + 1);
  }
  private send = () => {
    this.frame = 0;
    if (!this.news.size || !this.live) return;
    const night = look.dark;
    const n = ++this.n;
    for (const [id, state] of this.news) this.say!({ do: "move", id, state, n, night });
    this.news.clear();
    this.frame = requestAnimationFrame(this.send);
  };
  /** It was pressed. What was moved before goes first. */
  press(id: string, content: object = { event: "click" }) {
    if (!this.live || this.dead(id)) return;
    cancelAnimationFrame(this.frame);
    this.send();
    this.say!({ do: "move", id, content, n: ++this.n, night: look.dark });
  }
}

const read = new WeakMap<object, Controls>();
/** Those that a notebook on a page has kept. */
export function savedIn(book: NonNullable<Doc["notebook"]>): Controls {
  let all = read.get(book);
  if (!all) {
    read.set(book, (all = new Controls()));
    all.fill(book.controls ?? {}, book.sheets ?? {});
  }
  return all;
}
