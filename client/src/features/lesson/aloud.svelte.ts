// A page read aloud, sentence by sentence, with the voice of the browser. What is being said is marked in the text and stays in view.
// Programs, tables and formulas that stand alone are for the eyes: a voice says that they are there, and goes on.
import { calm } from "../../core/calm";
import { emit, on } from "../../core/events.svelte";
import { prefs } from "../../core/prefs.svelte";

type Piece = { say: string; at: Range | null; el: HTMLElement };
const NAME = "lesson-said";
const speech = "speechSynthesis" in window ? window.speechSynthesis : null;
/** Ends of sentences, and not of "e.g." or "Fig." */
const cutter = new Intl.Segmenter("en", { granularity: "sentence" });
const shortly = /(?:\b(?:e\.g|i\.e|cf|vs|Fig|Eq|Sec|Dr|Prof|No)\.)\s*$/;

function pieces(root: HTMLElement): Piece[] {
  const out: Piece[] = [];
  const blocks = "h1, h2, h3, h4, p, li, summary, .code, .table, .math-block, .diagram, figure";
  for (const el of root.querySelectorAll<HTMLElement>(blocks)) {
    if (el.closest("[data-ours]") || !el.getClientRects().length) continue;
    if (el.parentElement!.closest(".code, .table, .math-block, .diagram, figure")) continue;
    const alone = el.matches(".code")
      ? "A program."
      : el.matches(".table")
        ? "A table."
        : el.matches(".math-block")
          ? "A formula."
          : el.matches(".diagram, figure")
            ? "A picture."
            : "";
    if (alone) {
      out.push({ say: alone, at: null, el });
      continue;
    }
    // The words of this block alone: a list in it speaks for itself.
    const nodes: { n: Text; from: number }[] = [];
    let text = "";
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode() as Text | null; n; n = walk.nextNode() as Text | null) {
      const own = n.parentElement!;
      if (own.closest(blocks) !== el || own.closest("[data-ours], .katex-html, annotation")) continue;
      nodes.push({ n, from: text.length });
      text += n.data;
    }
    if (!/[\p{L}\p{N}]/u.test(text)) continue;
    const place = (i: number) => {
      const x = nodes.findLast((k) => k.from <= i)!;
      return [x.n, Math.min(i - x.from, x.n.length)] as const;
    };
    let from = 0;
    const parts = [...cutter.segment(text)];
    parts.forEach((p, i) => {
      const to = p.index + p.segment.length;
      const said = text.slice(from, to);
      if (i < parts.length - 1 && shortly.test(said)) return;
      if (/[\p{L}\p{N}]/u.test(said)) {
        const at = document.createRange();
        at.setStart(...place(from));
        at.setEnd(...place(to));
        out.push({ say: said.replace(/\s+/g, " ").trim(), at, el });
      }
      from = to;
    });
  }
  return out;
}

class Aloud {
  /** The address of the page that is read, and "" when nothing is. */
  page = $state("");
  paused = $state(false);
  /** Whether this browser has a voice at all. Some give their list a moment later. */
  can = $state(!!speech?.getVoices().length);
  private list: Piece[] = [];
  private i = 0;
  private turn = 0;
  constructor() {
    speech?.addEventListener("voiceschanged", () => (this.can = speech.getVoices().length > 0));
    addEventListener("pagehide", () => speech?.cancel());
  }
  /** From the first sentence that is in sight, or from where something is selected. */
  start(page: string, root: HTMLElement, view: HTMLElement) {
    if (!speech) return;
    this.stop();
    emit("hush"); // a video that plays waits
    this.list = pieces(root);
    const s = getSelection();
    const chosen = s && !s.isCollapsed && root.contains(s.anchorNode) ? s.getRangeAt(0) : null;
    const top = view.getBoundingClientRect().top;
    const first = this.list.findIndex((p) =>
      chosen
        ? p.at && p.at.compareBoundaryPoints(Range.START_TO_END, chosen) > 0
        : (p.at ?? p.el).getBoundingClientRect().bottom > top + 8,
    );
    if (!this.list.length) return;
    this.i = Math.max(0, first);
    this.page = page;
    this.paused = false;
    this.say();
  }
  private say() {
    const turn = ++this.turn;
    speech!.cancel();
    const p = this.list[this.i];
    if (!p) return this.stop();
    const u = new SpeechSynthesisUtterance(p.say);
    u.lang = "en";
    u.rate = prefs.voiceRate ?? 1;
    const voices = speech!.getVoices();
    u.voice =
      voices.find((v) => v.name === prefs.voice) ??
      voices.find((v) => v.default && /^en/i.test(v.lang)) ??
      voices.find((v) => /^en/i.test(v.lang)) ??
      null;
    u.onend = () => turn === this.turn && (this.i++, this.say());
    u.onerror = (e) => turn === this.turn && !/interrupted|canceled/.test(e.error) && this.stop();
    if (p.at) CSS.highlights?.set(NAME, new Highlight(p.at));
    else CSS.highlights?.delete(NAME);
    const r = (p.at ?? p.el).getBoundingClientRect();
    if (r.top < 90 || r.bottom > innerHeight - 90)
      p.el.scrollIntoView({
        block: r.height > innerHeight / 2 ? "start" : "center",
        behavior: calm() ? "instant" : "smooth",
      });
    speech!.speak(u);
  }
  /** Stops where it is, and goes on with the beginning of that sentence. */
  toggle() {
    if (!this.page) return;
    this.paused = !this.paused;
    if (this.paused) {
      this.turn++;
      speech!.cancel();
    } else this.say();
  }
  step(n: number) {
    if (!this.page) return;
    this.i = Math.max(0, Math.min(this.list.length - 1, this.i + n));
    this.paused = false;
    this.say();
  }
  /** Says the present sentence anew, with a voice or a pace that was just chosen. */
  anew() {
    if (this.page && !this.paused) this.say();
  }
  stop() {
    this.turn++;
    speech?.cancel();
    CSS.highlights?.delete(NAME);
    this.page = "";
    this.paused = false;
    this.list = [];
  }
  voices = () => speech?.getVoices().filter((v) => /^en/i.test(v.lang)) ?? [];
}
export const aloud = new Aloud();
on("desk", () => aloud.stop());
