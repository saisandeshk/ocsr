// The open texts: loading them, saving them, and never losing one. Typing never waits for any of this.
//
// A text is saved a moment after typing stops. While that has not been confirmed a draft of it stays in the browser.
// When the file changed on disk meanwhile the two are merged by lines; where both touched the same lines the owner is asked.
import type * as M from "monaco-editor/editor/editor.api.js";
import { grammarOf, langOf } from "../../../shared/syntax";
import { compare, lines, merge } from "../../../shared/merge";
import { api, ApiError, enc } from "../core/api";
import { emit } from "../core/events.svelte";
import { prefs } from "../core/prefs.svelte";
import { fail, toast } from "../core/toast.svelte";
import { drafts } from "./drafts";

type OnDisk = { text: string; at: number; encoding?: string; broken?: string };
const plain = (s: string) => s.replace(/\r\n?/g, "\n");
const ends = (s: string) => (s.split("\r\n").length * 2 > s.split("\n").length + 1 ? "CRLF" : "LF");
const away = (e: unknown) => e instanceof ApiError && e.status === 0;

export class Doc {
  path: string;
  model: M.editor.ITextModel;
  lang = $state("text");
  dirty = $state(false);
  eol = $state<"LF" | "CRLF">("LF");
  encoding = $state("utf-8");
  /** Why it is shown as it stands in the file, and not as what it should be: a notebook that cannot be read. */
  broken = $state("");
  /** Deleted on disk. Typing in it brings it back. */
  gone = $state(false);
  /** The last save did not get through; the text is kept in this browser and sent when the link returns. */
  late = $state(false);
  /** Why it could not be saved, in the server's words. */
  trouble = $state("");
  /** What is on disk, when it cannot be merged with what is here. Nothing is saved until the owner chooses. */
  clash = $state.raw<OnDisk | null>(null);
  /** Not a file of the workspace. `save` is there when it can be edited all the same. */
  virtual = false;
  write?: (text: string) => Promise<unknown>;
  // What this window knows is on disk, and the version of the model that matches it.
  base = "";
  at = 0;
  saved = 0;
  // Texts sent without an answer. If one of them turns up on disk, it was ours.
  tried: string[] = [];
  busy: Promise<void> | null = null;
  /** Its file is getting another name: nothing is sent to the old one. */
  moving = false;
  timer = 0;
  since = 0;
  keep = 0;
  changed = 0;
  /** What the last saves of this window have left on the disk, by time. A word of them that comes late is no news. */
  mine: number[] = [];
  /** Saves that nobody else here has heard of yet: since when, and the timer that tells of them. */
  quiet = 0;
  telling = 0;
  /** Something was typed while a save was under way. */
  more = false;
  constructor(path: string, model: M.editor.ITextModel) {
    this.path = path;
    this.model = model;
    this.saved = model.getAlternativeVersionId();
  }
  text() {
    return this.model.getValue(1);
  }
}

/** Texts with a line longer than anyone reads: what a bundler or a program wrote. What is drawn into a line costs too much there. */
export const dense = new WeakSet<M.editor.ITextModel>();
/** How long the longest line is. */
const longest = (text: string) => {
  let most = 0;
  for (let i = 0; i < text.length;) {
    const end = (text.indexOf("\n", i) + 1 || text.length + 1) - 1;
    most = Math.max(most, end - i);
    i = end + 1;
  }
  return most;
};
export class Docs {
  ws = "";
  monaco = $state.raw<typeof M | null>(null);
  ensure: (lang: string) => Promise<void> = async () => {};
  all = new Map<string, Doc>();
  private changed = new Set<(path: string) => void>();
  private retry = 0;
  /** Set by the ide: is this text still in a tab? Cursor lines, which tidying leaves alone. */
  shown: (path: string) => boolean = () => true;
  cursors: (doc: Doc) => Set<number> = () => new Set();
  /** And: its file reads as another kind of text now, so it has to be opened anew. */
  anew: (doc: Doc) => void = () => {};
  /** And: it is about to be closed. */
  closing: (doc: Doc) => void = () => {};
  /** True while any text waits for the link to return. */
  late = $state(false);
  uri: (path: string) => M.Uri = (p) => this.monaco!.Uri.file(p);

  url(path: string) {
    return path[0] === "/" ? `/source?path=${encodeURIComponent(path)}` : `/workspaces/${this.ws}/file/${enc(path)}`;
  }
  onChange(f: (path: string) => void) {
    this.changed.add(f);
    return () => void this.changed.delete(f);
  }

  /** Makes a text. Colors come when their grammar has loaded; the text does not wait for them, and is in its language from the start. */
  make(path: string, text: string, o: { lang?: string; uri?: M.Uri; virtual?: boolean } = {}) {
    const m = this.monaco!;
    const lang = o.lang || langOf(path);
    void this.ensure(grammarOf(lang)).catch(() => {}); // `color` says so when it fails
    const model = m.editor.createModel(text, grammarOf(lang), o.uri ?? this.uri(path));
    const d = new Doc(path, model);
    d.lang = lang;
    d.virtual = !!o.virtual;
    d.eol = model.getEOL() === "\n" ? "LF" : "CRLF";
    d.base = d.text();
    this.all.set(path, d);
    model.updateOptions({ tabSize: prefs.tabSize, insertSpaces: lang !== "make" && lang !== "go" });
    // Its brackets alone are more than can be colored in a second.
    if (longest(text) > 50_000) {
      dense.add(model);
      model.updateOptions({
        bracketColorizationOptions: { enabled: false, independentColorPoolPerBracketType: false },
      });
    }
    if (text) {
      model.detectIndentation(lang !== "make" && lang !== "go", prefs.tabSize);
      // Lines moved under a bracket are taken for steps of 5 or 7, which nobody uses. In Python only what stands below a colon tells.
      const guess = model.getOptions().tabSize;
      const below = /:[ \t]*(?:#.*)?\r?\n( +|\t)\S/.exec(text)?.[1];
      const step =
        grammarOf(lang) === "python"
          ? below !== "\t" && (below?.length ?? prefs.tabSize)
          : (guess === 5 || guess === 7) && prefs.tabSize;
      if (step) model.updateOptions({ tabSize: step, indentSize: step, insertSpaces: true });
    }
    void this.color(d, lang);
    model.onDidChangeContent(() => {
      // A text that was sent and never answered may be on the disk: then the old one has to be sent again.
      const dirty = model.getAlternativeVersionId() !== d.saved || d.tried.length > 0;
      if (d.dirty !== dirty) d.dirty = dirty;
      if (dirty) this.soon(d);
      this.changed.forEach((f) => f(path));
    });
    return d;
  }
  async color(d: Doc, lang: string) {
    d.lang = lang;
    const id = grammarOf(lang);
    await this.ensure(id);
    if (!d.model.isDisposed() && d.lang === lang && this.monaco!.languages.getLanguages().some((l) => l.id === id))
      this.monaco!.editor.setModelLanguage(d.model, id);
  }
  // Saved with every key; what is typed while a save is under way goes in the next one. Long texts wait for a pause.
  soon(d: Doc) {
    if (d.virtual && !d.write) return;
    const size = d.model.getValueLength();
    const heavy = size > 1e6;
    const now = Date.now();
    d.changed = now;
    d.since ||= now;
    clearTimeout(d.timer);
    d.timer = window.setTimeout(
      () => void this.push(d, false, true).catch(fail),
      // Where no answer comes, not every letter has to knock.
      heavy ? 3000 : d.late || d.trouble ? 700 : size > 1e5 ? Math.max(1, Math.min(300, d.since + 1500 - now)) : 1,
    );
    if (!d.virtual)
      d.keep ||= window.setTimeout(
        () => {
          d.keep = 0;
          if (d.dirty) void drafts.put(this.draft(d));
        },
        heavy ? 4000 : 350,
      );
  }
  /** Keeps a text in this browser now. */
  hold(d: Doc) {
    return drafts.put(this.draft(d));
  }
  private draft(d: Doc) {
    const text = d.text();
    // What was sent without an answer may be on the disk. It is worth its room, but not that of a huge file.
    const tried = text.length < 100_000 ? d.tried : d.tried.slice(-1);
    return { ws: this.ws, path: d.path, text, base: d.base, tried, at: d.at };
  }
  /** What our text and the one on the disk both come from: the last of ours that arrived there, even when the answer to its save
   *  was lost and somebody has changed the file since. */
  private common(d: Doc, theirs: string) {
    if (d.tried.includes(theirs)) return theirs;
    // One that goes back to where it began would fit into anything.
    return d.tried.findLast((t) => t !== d.base && merge(d.base, t, theirs) === theirs) ?? d.base;
  }
  /** The file has another name now. Its text goes with it, saved or not. */
  rename(d: Doc, path: string, lang?: string) {
    const n = this.make(path, d.eol === "CRLF" ? d.text().replaceAll("\n", "\r\n") : d.text(), { lang });
    const { base, at, encoding, clash, tried, changed } = d;
    Object.assign(n, { base, at, encoding, clash, tried, changed });
    if (d.dirty) {
      n.saved = -1;
      n.dirty = true;
      this.soon(n);
      void drafts.drop(this.ws, d.path);
    }
    return n;
  }
  drop(d: Doc) {
    clearTimeout(d.timer);
    clearTimeout(d.keep);
    this.tell(d);
    this.closing(d);
    this.all.delete(d.path);
    d.model.dispose();
  }

  /** Says that a file was saved, to what builds or checks then: 0.7s after the last key, every 3s of typing without a pause, and at
   *  once when somebody saves. */
  private tell(d: Doc, typing = false) {
    clearTimeout(d.telling);
    if (!typing) {
      if (d.quiet) emit("saved", { path: d.path });
      d.quiet = 0;
      return;
    }
    d.quiet ||= Date.now();
    d.telling = window.setTimeout(() => this.tell(d), Math.max(0, Math.min(700, d.quiet + 3000 - Date.now())));
  }
  /** Sends what changed. One request at a time per file; what was typed meanwhile goes in the next. `typing`: nobody asked for it. */
  async push(d: Doc, force = false, typing = false): Promise<void> {
    if (typing && d.busy) return void (d.more = true);
    while (d.busy) await d.busy;
    if (d.model.isDisposed() || d.moving) return;
    if (!d.dirty && !force) return typing ? undefined : this.tell(d);
    const job = this.send(d, force, typing);
    d.busy = job
      .catch(() => {})
      .then(() => {
        d.busy = null;
        if (d.more && d.dirty && !d.clash && !d.late && !d.trouble && !d.model.isDisposed()) this.soon(d);
        d.more = false;
        this.late = [...this.all.values()].some((x) => x.late);
      });
    await d.busy;
    await job;
    if (!d.dirty && !d.virtual && !this.shown(d.path) && this.all.get(d.path) === d) this.drop(d);
  }
  private async send(d: Doc, force: boolean, typing: boolean) {
    clearTimeout(d.timer);
    d.since = 0;
    const ws = this.ws;
    const v = d.model.getAlternativeVersionId();
    const text = d.text();
    const sent = d.eol === "CRLF" ? text.replaceAll("\n", "\r\n") : text;
    if (d.write) {
      await d.write(sent);
      d.saved = v;
      d.dirty = d.model.getAlternativeVersionId() !== v;
      return;
    }
    // An edit may have settled a clash by itself.
    if (d.clash && !force) {
      if (merge(d.base, text, plain(d.clash.text)) !== null) {
        this.meet(d, d.clash);
        if (d.dirty) this.soon(d);
      }
      return;
    }
    try {
      // After a save without an answer: first whether anybody is there. A text that is sent may arrive, and has to be remembered
      // until it is known; of those that never could, a long wait would bring more than can be kept.
      if (d.late && !force)
        await fetch("/health", { cache: "no-store", signal: AbortSignal.timeout(6000) }).catch(() => {
          throw new ApiError(0, "The desk does not answer.");
        });
      if (ws !== this.ws || d.model.isDisposed()) return;
      if (d.tried.at(-1) !== text) d.tried = [...d.tried.slice(-4), text];
      const r = await api.put<{ at: number }>(
        this.url(d.path),
        { text: sent, at: d.at, force, encoding: d.encoding, typing },
        { signal: AbortSignal.timeout(12_000 + sent.length / 50) },
      );
      if (ws !== this.ws || d.model.isDisposed()) return;
      d.at = r.at;
      d.mine = [...d.mine.slice(-99), r.at];
      d.base = text;
      d.saved = v;
      d.tried = [];
      d.late = d.gone = false;
      d.trouble = "";
      d.clash = null;
      d.dirty = d.model.getAlternativeVersionId() !== v;
      if (d.encoding === "latin1" && /[^\0-\xff]/.test(text)) {
        d.encoding = "utf-8";
        toast(`${d.path} is saved as UTF-8 from now on: it has letters its old encoding lacks.`);
      }
      if (!d.dirty) await drafts.drop(ws, d.path);
      else this.soon(d);
      d.quiet ||= Date.now();
      this.tell(d, typing);
      if (d.broken) void this.look(d.path);
    } catch (e: any) {
      if (e.status === 409) {
        const now = await api.get(this.url(d.path)).catch(() => null);
        if (now && typeof now.text === "string") {
          this.meet(d, now);
          if (d.dirty && !d.clash) this.soon(d);
        }
        return;
      }
      if (away(e)) d.late = true;
      if (ws === this.ws) await drafts.put(this.draft(d));
      if (away(e)) return this.again();
      // Said once, not after every key, and where the text is on the screen it stands above it. If another workspace is open by
      // now, the draft is all there is to do.
      const known = d.trouble === e.message || this.monaco!.editor.getEditors().some((x) => x.getModel() === d.model);
      d.trouble = e.message;
      this.again();
      if (!known && ws === this.ws) throw e;
    }
  }
  // While something waits, try every few seconds. A tunnel that hangs does not say when it is back, nor does a full disk say
  // when there is room.
  again(ms?: number) {
    clearTimeout(this.retry);
    const waiting = () => [...this.all.values()].filter((d) => d.dirty && !d.clash && (d.late || d.trouble));
    const all = waiting();
    if (!all.length) return;
    this.retry = window.setTimeout(
      async () => {
        await Promise.all(waiting().map((d) => this.push(d).catch(fail)));
        this.again();
      },
      ms ?? (all.some((d) => d.late) ? 2500 : 10_000),
    );
  }

  /** What is on disk meets what is here. */
  meet(d: Doc, disk: OnDisk) {
    if (d.model.isDisposed()) return;
    if (!disk.broken !== !d.broken) {
      if (!d.dirty) return this.anew(d);
      d.clash = disk;
      return void drafts.put(this.draft(d));
    }
    d.broken = disk.broken ?? "";
    const theirs = plain(disk.text);
    const mine = d.text();
    const base = this.common(d, theirs);
    const whole = d.dirty ? merge(base, mine, theirs) : theirs;
    d.gone = false;
    if (whole === null) {
      d.clash = disk;
      d.late = false; // somebody answered
      void drafts.put(this.draft(d));
      return;
    }
    if (whole !== mine) this.turn(d, whole);
    d.at = disk.at;
    d.base = theirs;
    d.tried = [];
    d.clash = null;
    d.late = false;
    if (disk.encoding) d.encoding = disk.encoding;
    if (whole === theirs) {
      this.lineEnds(d, ends(disk.text));
      d.saved = d.model.getAlternativeVersionId();
      d.dirty = false;
      clearTimeout(d.timer);
      d.since = 0;
      void drafts.drop(this.ws, d.path);
    } else {
      d.saved = -1;
      d.dirty = true;
      if (whole !== mine) toast(`Merged ${d.path.split("/").pop()} with the changes made on disk`);
    }
  }
  lineEnds(d: Doc, eol: "LF" | "CRLF") {
    if (d.eol !== eol) {
      d.model.pushEOL(eol === "LF" ? 0 : 1);
      d.eol = eol;
    }
  }
  /** Changes a text by its differing lines only, so the cursor, the marks and undo keep their place. */
  turn(d: Doc, text: string) {
    const m = d.model;
    const from = lines(d.text());
    const to = lines(text);
    const at = (offset: number) => {
      const p = m.getPositionAt(offset);
      return [p.lineNumber, p.column] as const;
    };
    const eol = m.getEOL();
    // Who stands at the end of a text that a program goes on writing stays there, as with `tail -f`.
    const last = m.getPositionAt(m.getValueLength());
    const there = this.monaco!.editor.getEditors().filter(
      (e) =>
        e.getModel() === m &&
        last.equals(e.getPosition()!) &&
        m.getValueLength() &&
        e.getVisibleRanges().some((r) => r.endLineNumber === last.lineNumber),
    );
    m.pushStackElement();
    m.pushEditOperations(
      [],
      compare(from, to).map((h) => {
        const end = h.a1 === from.length;
        const first = h.a0 === 0;
        const r =
          end && !first
            ? [h.a0, m.getLineMaxColumn(h.a0), h.a1, m.getLineMaxColumn(h.a1)]
            : [h.a0 + 1, 1, end ? h.a1 : h.a1 + 1, end ? m.getLineMaxColumn(h.a1) : 1];
        const body = to.slice(h.b0, h.b1);
        const full = (
          end && !first ? body.map((l) => eol + l) : end ? [body.join(eol)] : body.map((l) => l + eol)
        ).join("");
        const range = { startLineNumber: r[0], startColumn: r[1], endLineNumber: r[2], endColumn: r[3] };
        const old = m.getValueInRange(range);
        let a = 0;
        let z = 0;
        while (a < old.length && a < full.length && old[a] === full[a]) a++;
        while (z < old.length - a && z < full.length - a && old[old.length - 1 - z] === full[full.length - 1 - z]) z++;
        const o = m.getOffsetAt({ lineNumber: r[0], column: r[1] });
        const [l0, c0] = at(o + a);
        const [l1, c1] = at(o + old.length - z);
        return {
          range: { startLineNumber: l0, startColumn: c0, endLineNumber: l1, endColumn: c1 },
          text: full.slice(a, full.length - z),
        };
      }),
      () => null,
    );
    m.pushStackElement();
    for (const e of there) e.revealLine(m.getLineCount(), 1); // at once: a glide would end at the height the text had before
  }
  /** Looks at the disk again, unless `at` says there is nothing new. */
  async look(path: string, at?: number) {
    const { ws } = this;
    const d = this.all.get(path);
    if (!d || d.virtual) return;
    while (d.busy) await d.busy;
    if (at === d.at || d.mine.includes(at!) || d.model.isDisposed() || ws !== this.ws) return;
    if (at === 0) {
      d.gone = true;
      return;
    }
    const f = await api.get(this.url(path)).catch((e) => (e.status === 404 ? null : undefined));
    while (d.busy) await d.busy;
    if (f === undefined || this.all.get(path) !== d) return;
    if (f && f.at !== d.at && d.mine.includes(f.at)) return; // read before our last save, and answered after it
    if (!f) {
      d.gone = true;
      return;
    }
    if (typeof f.text === "string" && !f.shown) {
      this.meet(d, f);
      if (d.dirty && !d.clash) this.soon(d);
    }
  }
  /** The owner's answer to a clash. What loses is kept in the history. */
  async settle(d: Doc, use: "mine" | "theirs") {
    const c = d.clash;
    if (!c) return;
    if (use === "mine") return this.push(d, true);
    await api.post("/history/" + this.ws, {
      path: d.path,
      text: d.text(),
      why: "Yours, before taking the one on disk",
    });
    d.clash = null;
    d.dirty = false;
    this.meet(d, c);
  }

  /** Removes spaces at line ends and ends the text with a line break. Never on a line where a cursor is. */
  tidy(d: Doc) {
    // Spaces in a notebook may be somebody else's.
    const own = d.encoding !== "notebook" && !["markdown", "diff"].includes(d.lang);
    if (!prefs.tidy || d.virtual || d.clash || !own || d.model.getValueLength() > 2e6) return;
    const m = d.model;
    const busy = this.cursors(d);
    const edits: M.editor.IIdentifiedSingleEditOperation[] = [];
    const n = m.getLineCount();
    for (let i = 1; i <= n; i++) {
      if (busy.has(i)) continue;
      const l = m.getLineContent(i);
      const end = l.trimEnd().length;
      if (end < l.length)
        edits.push({
          range: { startLineNumber: i, startColumn: end + 1, endLineNumber: i, endColumn: l.length + 1 },
          text: "",
        });
    }
    if (m.getLineLength(n)) {
      const c = m.getLineMaxColumn(n);
      edits.push({ range: { startLineNumber: n, startColumn: c, endLineNumber: n, endColumn: c }, text: m.getEOL() });
    }
    if (edits.length) {
      m.pushStackElement();
      m.pushEditOperations([], edits, () => null);
      m.pushStackElement();
    }
  }
  /** The window is going away. */
  leave() {
    for (const d of this.all.values())
      if (d.dirty && !d.virtual) {
        drafts.now(this.draft(d));
        if (!d.clash)
          void fetch("/api" + this.url(d.path), {
            method: "PUT",
            keepalive: d.model.getValueLength() < 50_000,
            body: JSON.stringify({
              text: d.eol === "CRLF" ? d.text().replaceAll("\n", "\r\n") : d.text(),
              at: d.at,
              encoding: d.encoding,
            }),
          }).catch(() => {});
      }
  }
}
