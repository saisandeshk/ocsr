// The notes of one workspace, and keeping what is written the same as the file. The file can change under us at any
// moment: another window, the editor on the right, git. Nothing is ever chosen over something else: both changes are
// put together, and what could not be saved yet waits in this browser.
import { ChangeSet, type EditorState, type TransactionSpec } from "@codemirror/state";
import { diffLines, diffWordsWithSpace } from "diff";
import { api } from "../../core/api";

type Hunk = { from: number; to: number; insert: string };
/** What turns one text into the other, as small changes. */
export function changes(a: string, b: string): Hunk[] {
  let from = 0, end = 0; while (from < a.length && from < b.length && a[from] === b[from]) from++; while (end < a.length - from && end < b.length - from && a[a.length - 1 - end] === b[b.length - 1 - end]) end++;
  const x = a.slice(from, a.length - end), y = b.slice(from, b.length - end), out: Hunk[] = []; if (!x && !y) return out; if (!x || !y) return [{ from, to: from + x.length, insert: y }];
  let at = from, open: Hunk | null = null; for (const p of x.length + y.length < 30_000 ? diffWordsWithSpace(x, y) : diffLines(x, y)) { if (!p.added && !p.removed) { at += p.value.length; open = null; continue; } if (!open) out.push((open = { from: at, to: at, insert: "" })); if (p.added) open.insert += p.value; else { at += p.value.length; open.to = at; } } return out;
}
/** The changes that bring `theirs` into `mine`, both made from `base`. Where both changed the same words, both stay. */
export function merge(base: string, mine: string, theirs: string): ChangeSet {
  const ours = changes(base, mine), rest = changes(base, theirs).flatMap((h): Hunk[] => {
    const o = ours.find((o) => o.from === h.from && o.to === h.to); if (!o) return [h];
    // One of them is where the other was a moment ago: a save that did arrive, then more of the same.
    if (o.insert.startsWith(h.insert)) return []; if (h.insert.startsWith(o.insert)) return [{ from: h.to, to: h.to, insert: h.insert.slice(o.insert.length) }];
    // Both wrote on in the same place: two paragraphs, not one word. What was there before the first reading stays first.
    if (!base) return [{ ...h, insert: h.insert.trimEnd() + "\n\n" }]; return [h.from === h.to && /^(\n|$)/.test(base.slice(h.to)) && !/\n$/.test(o.insert) && !h.insert.startsWith("\n") ? { ...h, insert: "\n\n" + h.insert } : h];
  });
  return ChangeSet.of(rest, base.length).map(ChangeSet.of(ours, base.length), !base);
}

export type Trouble = "" | "unread" | "unsaved" | "gone";
const FILE = "notes.md", even = (s: string) => s.replace(/\r\n?/g, "\n");
export class Pad {
  ws: string; state: EditorState; ready = false;
  /** Sends a change to the text on the screen, when this is what is on the screen. */
  screen: ((t: TransactionSpec) => void) | null = null;
  private base = ""; private at = 0; private crlf = false; private timer = 0; private since = 0; private turn: Promise<unknown> = Promise.resolve(); private tell: (t: Trouble) => void; private trouble: Trouble = "";
  constructor(ws: string, state: EditorState, tell: (t: Trouble) => void) {
    this.ws = ws; this.state = state; this.tell = tell;
    // Words this browser could not deliver last time come first; the file is folded into them.
    try { const kept = JSON.parse(localStorage.getItem(this.key) || "null"); if (kept) { this.base = kept.base; this.state = state.update({ changes: { from: 0, insert: kept.text } }).state; } } catch {}
  }
  private get key() { return "ocsr:notes:" + this.ws; }
  get text() { return this.state.doc.toString(); }
  get dirty() { return this.text !== this.base; }
  private say(t: Trouble) { if (t !== this.trouble) this.tell((this.trouble = t)); }
  private queue<T>(f: () => Promise<T>) { const next = this.turn.then(f, f); this.turn = next.catch(() => {}); return next; }
  apply(t: TransactionSpec) { if (this.screen) this.screen(t); else { this.state = this.state.update(t).state; this.changed(); } }

  /** Something was written: save it in a moment, and at the latest every few seconds while writing goes on. */
  changed() { if (!this.dirty) return; this.since ||= Date.now(); clearTimeout(this.timer); this.timer = window.setTimeout(() => void this.save(), Math.min(500, Math.max(0, this.since + 3000 - Date.now()))); }
  private async read() {
    const f = await api.get<{ text?: string; binary?: boolean; at: number }>(`/workspaces/${this.ws}/file/${FILE}?new=1`); if (f.binary) throw new Error("notes.md is not a text file.");
    const text = even(f.text || ""); this.crlf = /\r\n/.test(f.text || ""); this.at = f.at; if (text !== this.base) { const into = merge(this.base, this.text, text); this.base = text; if (!into.empty) this.apply({ changes: into, userEvent: "outside" }); }
    this.ready = true;
  }
  /** Brings in what changed outside. */
  sync() { return this.queue(async () => { try { await this.read(); this.say(""); this.settled(); } catch (e: any) { this.failed(e); } if (this.dirty) this.changed(); }); }
  save(): Promise<void> {
    clearTimeout(this.timer); this.since = 0;
    return this.queue(async () => {
      for (let tries = 0; this.dirty || !this.ready; tries++) try {
        if (!this.ready) { await this.read(); continue; } const text = this.text, r = await api.put(`/workspaces/${this.ws}/file/${FILE}`, { text: this.crlf ? text.replace(/\n/g, "\r\n") : text, at: this.at }); this.at = r.at; this.base = text; this.say(""); if (this.dirty) { this.changed(); break; }
      } catch (e: any) { if (e.status === 409 && tries < 5) { try { await this.read(); continue; } catch (x) { e = x; } } this.failed(e); return; }
      this.settled();
    });
  }
  private failed(e: any) { this.keep(); this.say(e.status === 404 ? "gone" : this.ready ? "unsaved" : "unread"); clearTimeout(this.timer); if (e.status !== 404) this.timer = window.setTimeout(() => void this.save(), 4000); }
  private settled() { if (!this.dirty) try { localStorage.removeItem(this.key); } catch {} }
  /** Leaves what is not saved in this browser, and tries to send it even though the window is closing. */
  keep(closing = false) {
    if (!this.dirty) return; const text = this.text; try { localStorage.setItem(this.key, JSON.stringify({ base: this.base, text })); } catch {}
    if (closing && this.ready && text.length < 50_000) void fetch(`/api/workspaces/${this.ws}/file/${FILE}`, { method: "PUT", keepalive: true, body: JSON.stringify({ text: this.crlf ? text.replace(/\n/g, "\r\n") : text, at: this.at }) }).catch(() => {});
  }
}
