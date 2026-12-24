// The words a lesson introduces, wherever they come up again in it: their meaning is one hover away.
import { Letters, share } from "./marks.svelte";
export type Word = { term: string; html: string; say: string; id: string };
export class Words {
  list: Word[] = [];
  private at: { from: number; to: number; w: Word }[] = [];
  private letters!: Letters;
  read(body: HTMLElement, letters: Letters) {
    this.letters = letters;
    this.at = [];
    const names = new Map<string, Word>();
    const code = new Set<string>();
    this.list = [...body.querySelectorAll<HTMLTableRowElement>("table.words tbody tr")].map((r) => {
      const [t, m, s] = r.cells;
      return {
        term: (t.textContent ?? "").trim(),
        html: m?.innerHTML ?? "",
        say: (s?.textContent ?? "").trim(),
        id: t.id,
      };
    });
    // "Link (next)": the name in brackets is code, and an ordinary word anywhere else.
    for (const w of this.list) {
      const [, main, more] = /^(.*?)(?:\s*\((.*)\))?\s*$/.exec(w.term)!;
      for (const n of [main, ...(more?.split(/,\s*/) ?? [])])
        if (/[a-z]{3}/i.test(n) && n.length < 60 && !/[∂∇∑√≤≥]/.test(n)) {
          if (names.has(n.toLowerCase())) continue;
          names.set(n.toLowerCase(), w);
          if (n !== main) code.add(n.toLowerCase());
        }
    }
    if (!names.size) return;
    const escaped = [...names.keys()]
      .sort((a, b) => b.length - a.length)
      .map((n) => n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    const re = new RegExp(`(?<![\\w-])(${escaped.join("|")})(?:es|s)?(?![\\w-])`, "gi");
    const table = body.querySelector("table.words")!;
    const first: Range[] = [];
    let section: Element | null = null;
    let seen = new Set<Word>();
    for (const m of letters.text.matchAll(re)) {
      const r = letters.range(m.index, m.index + m[0].length);
      const p = r.startContainer.parentElement!;
      if (table.contains(p) || p.closest("pre, h2, h3, h4, a, .box-word, .box-name, summary")) continue;
      const w = names.get(m[1].toLowerCase());
      if (
        !w ||
        (code.has(m[1].toLowerCase()) && !p.closest("code")) ||
        !(table.compareDocumentPosition(p) & Node.DOCUMENT_POSITION_FOLLOWING)
      )
        continue;
      this.at.push({ from: m.index, to: m.index + m[0].length, w });
      const s = p.closest(".sec");
      if (s !== section) {
        section = s;
        seen = new Set();
      }
      if (!seen.has(w)) {
        seen.add(w);
        if (!p.closest("code")) first.push(r);
      }
    }
    share("lesson-word", this, first);
  }
  clear() {
    share("lesson-word", this, []);
  }
  /** The word under the pointer, and where it stands. */
  under(x: number, y: number): { w: Word; box: DOMRect } | null {
    if (!this.at.length) return null;
    const c = document.caretPositionFromPoint?.(x, y);
    if (!c || c.offsetNode.nodeType !== 3) return null;
    const i = this.letters.offset(c.offsetNode, c.offset);
    if (i < 0) return null;
    const hit = this.at.find((a) => i >= a.from && i <= a.to);
    if (!hit) return null;
    const box = this.letters.range(hit.from, hit.to).getClientRects();
    const b = [...box].find((r) => x >= r.left - 1 && x <= r.right + 1 && y >= r.top - 2 && y <= r.bottom + 2);
    return b ? { w: hit.w, box: b } : null;
  }
}
