// The numbers beside the code: a narrow column at the right edge of an editor, one row for each line that cost something, with a
// bar that shows how much of the whole that is. The lines that cost most are tinted. When a line is changed, its number goes gray.
import type * as M from "monaco-editor";
import "./cost.css";
import { parts } from "./say";

export type Row = {
  line: number;
  text: string;
  /** Its part of all that was spent, and of the most expensive line. */ share: number;
  length: number;
  change?: { text: string; better: boolean } | null;
};
type Ed = M.editor.IStandaloneCodeEditor;
type Placed = Row & { el: HTMLElement; was: string; stale: boolean };
const heat = (share: number) => (share > 0.25 ? 4 : share > 0.1 ? 3 : share > 0.03 ? 2 : share > 0.01 ? 1 : 0);

export class Gutter {
  private e: Ed;
  /** What there is to say about a line, for the pointer that rests on its number. */
  private about: (line: number) => string[];
  private pick: (line: number) => void;
  private box = document.createElement("div");
  private sheet = document.createElement("div");
  private card: HTMLElement | null = null;
  private rows: Placed[] = [];
  private marks: M.editor.IEditorDecorationsCollection;
  private off: { dispose(): void }[] = [];
  private timer = 0;
  private high: () => number;
  constructor(e: Ed, o: { about: (line: number) => string[]; pick: (line: number) => void; high: () => number }) {
    this.e = e;
    this.high = o.high;
    this.about = o.about;
    this.pick = o.pick;
    this.box.className = "cost-gutter";
    this.box.append(this.sheet);
    this.marks = e.createDecorationsCollection();
    e.addOverlayWidget({ getId: () => "ocsr.cost", getDomNode: () => this.box, getPosition: () => null });
    this.off = [
      e.onDidScrollChange((s) => s.scrollTopChanged && this.scroll()),
      e.onDidLayoutChange(() => this.place()),
      e.onDidChangeHiddenAreas(() => this.place()),
      e.onDidChangeModelContent(() => this.moved()),
    ];
  }
  dispose() {
    this.hide();
    this.marks.clear();
    this.off.forEach((d) => d.dispose());
    this.e.removeOverlayWidget({ getId: () => "ocsr.cost", getDomNode: () => this.box, getPosition: () => null });
  }
  /** `was`: the text that was counted. A line that reads otherwise by now is out of date from the start. */
  show(rows: Row[], was: string[]) {
    const model = this.e.getModel();
    this.hide();
    if (!model || !rows.length) {
      this.rows = [];
      this.marks.clear();
      this.sheet.replaceChildren();
      this.box.hidden = true;
      return;
    }
    this.box.hidden = false;
    this.rows = rows
      .filter((r) => r.line <= model.getLineCount())
      .map((r) => {
        const el = document.createElement("div");
        el.className = "cost-row";
        el.dataset.heat = String(heat(r.share));
        if (r.change) {
          const c = el.appendChild(document.createElement("i"));
          c.textContent = r.change.text;
          c.dataset.better = String(r.change.better);
        }
        el.appendChild(document.createElement("b")).textContent = r.text;
        el.appendChild(document.createElement("span")).style.width = `${Math.max(1, Math.round(r.length * 34))}px`;
        const p: Placed = { ...r, el, was: was[r.line - 1] ?? "", stale: false };
        el.onpointerenter = () => {
          clearTimeout(this.timer);
          this.timer = window.setTimeout(() => this.tell(p), this.card ? 60 : 300);
        };
        el.onpointerleave = () => this.hide();
        el.onclick = () => this.pick(p.line);
        return p;
      });
    this.sheet.replaceChildren(...this.rows.map((r) => r.el));
    this.moved();
  }
  private lines() {
    this.marks.set(
      this.rows.map((r) => ({
        range: { startLineNumber: r.line, startColumn: 1, endLineNumber: r.line, endColumn: 1 },
        options: { isWholeLine: true, className: r.stale ? undefined : `cost-heat-${heat(r.share)}`, stickiness: 1 },
      })),
    );
  }
  /** Lines have come, gone or changed. The numbers stay with theirs. */
  private moved() {
    const model = this.e.getModel();
    if (!model || !this.rows.length) return;
    const at = this.marks.length === this.rows.length ? this.marks.getRanges() : [];
    let turned = !at.length;
    this.rows.forEach((r, i) => {
      if (at[i]) r.line = at[i].startLineNumber;
      const stale = r.line > model.getLineCount() || model.getLineContent(r.line).trim() !== r.was.trim();
      if (stale !== r.stale) {
        r.stale = stale;
        r.el.classList.toggle("stale", stale);
        turned = true;
      }
    });
    if (turned) this.lines();
    this.place();
  }
  private place() {
    if (!this.rows.length) return;
    const l = this.e.getLayoutInfo();
    const high = this.high();
    Object.assign(this.box.style, { right: `${l.verticalScrollbarWidth + 2}px`, height: `${l.height}px` });
    this.box.classList.toggle("narrow", l.width < 560);
    let last = -1;
    for (const r of this.rows) {
      r.el.dataset.line = String(r.line);
      const top = this.e.getTopForLineNumber(r.line);
      // Two lines at one height: this one is folded away.
      const folded = top === last || this.e.getTopForLineNumber(r.line + 1) === top;
      r.el.hidden = folded;
      r.el.style.top = `${top}px`;
      r.el.style.height = r.el.style.lineHeight = `${high}px`;
      last = top;
    }
    this.scroll();
  }
  private scroll() {
    this.sheet.style.transform = `translateY(${-this.e.getScrollTop()}px)`;
    this.hide();
  }
  private tell(r: Placed) {
    const all = r.stale ? ["This line has changed since it was counted."] : this.about(r.line);
    if (!all.length || !r.el.isConnected) return;
    this.hide();
    const card = (this.card = document.createElement("div"));
    card.className = "cost-card";
    card.popover = "manual";
    for (const s of all) {
      const p = card.appendChild(document.createElement("p"));
      for (const x of parts(s)) p.appendChild(document.createElement(x.code ? "code" : "span")).textContent = x.text;
    }
    document.body.append(card);
    card.showPopover();
    const [a, b] = [r.el.getBoundingClientRect(), card.getBoundingClientRect()];
    card.style.left = `${Math.max(8, Math.min(innerWidth - b.width - 8, a.right - b.width))}px`;
    card.style.top = `${a.bottom + 6 + b.height < innerHeight ? a.bottom + 6 : a.top - b.height - 6}px`;
  }
  private hide() {
    clearTimeout(this.timer);
    this.card?.remove();
    this.card = null;
  }
}
