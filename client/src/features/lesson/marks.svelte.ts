// Marks in a lesson: highlights and questions, with a note if you like. They are kept by their words and what stands around them,
// and painted by the browser (CSS highlights) without touching the page.
import { untrack } from "svelte";
import { api, enc } from "../../core/api";
import { sure } from "../../core/sure";
import { fail, toast } from "../../core/toast.svelte";
export type LessonMark = {
  id: string;
  kind: "mark" | "question";
  text: string;
  before: string;
  after: string;
  /** The heading it is under. */ a: string;
  note?: string;
  made: number;
};

/** The text of a document as one string, with the way back from a place in it to the page. */
export class Letters {
  text = "";
  private nodes: { n: Text; at: number }[] = [];
  constructor(root: HTMLElement) {
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: (n) =>
        (n.parentElement as Element).closest(".katex-mathml, .code-bar, .out-bar, [data-ours]")
          ? NodeFilter.FILTER_REJECT
          : NodeFilter.FILTER_ACCEPT,
    });
    const parts: string[] = [];
    let at = 0;
    for (let n = w.nextNode() as Text | null; n; n = w.nextNode() as Text | null) {
      this.nodes.push({ n, at });
      parts.push(n.data);
      at += n.data.length;
    }
    this.text = parts.join("");
  }
  private node(at: number, end = false) {
    let lo = 0;
    let hi = this.nodes.length - 1;
    while (lo < hi) {
      const m = (lo + hi + 1) >> 1;
      if (this.nodes[m].at < at || (!end && this.nodes[m].at === at)) lo = m;
      else hi = m - 1;
    }
    return this.nodes[lo];
  }
  range(from: number, to: number) {
    const r = document.createRange();
    const a = this.node(from);
    const b = this.node(to, true);
    r.setStart(a.n, from - a.at);
    r.setEnd(b.n, Math.min(b.n.data.length, to - b.at));
    return r;
  }
  offset(node: Node, off: number): number {
    if (node.nodeType !== 3) {
      const child = node.childNodes[off] ?? null;
      const w = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
      if (!child) {
        let last: Node | null = null;
        for (let n = w.nextNode(); n; n = w.nextNode()) last = n;
        const x = this.nodes.find((k) => k.n === last);
        return x ? x.at + x.n.data.length : this.text.length;
      }
      const first = child.nodeType === 3 ? child : document.createTreeWalker(child, NodeFilter.SHOW_TEXT).nextNode();
      const x = this.nodes.find((k) => k.n === first);
      return x?.at ?? 0;
    }
    const x = this.nodes.find((k) => k.n === node);
    return x ? x.at + off : -1;
  }
  /** Where a mark is now: its words, where the most of its surroundings still agree. */
  find(m: Pick<LessonMark, "text" | "before" | "after">) {
    let best = -1;
    let score = -1;
    for (let i = this.text.indexOf(m.text); i >= 0; i = this.text.indexOf(m.text, i + 1)) {
      let s = 0;
      for (let k = 1; k <= m.before.length && this.text[i - k] === m.before[m.before.length - k]; k++) s++;
      for (let k = 0; k < m.after.length && this.text[i + m.text.length + k] === m.after[k]; k++) s++;
      if (s > score) {
        score = s;
        best = i;
      }
    }
    return best;
  }
}

export class Marks {
  list = $state.raw<LessonMark[]>([]);
  picked = $state("");
  private ranges = new Map<string, Range>();
  private ref: string;
  letters: Letters | null = null;
  constructor(ref: string) {
    this.ref = ref;
  }
  async load() {
    this.list = (await api.get<{ marks: LessonMark[] }>("/marks/" + enc(this.ref))).marks;
  }
  /** Finds every mark on the page and paints it. */
  paint(root: HTMLElement) {
    this.letters = new Letters(root);
    this.ranges.clear();
    if (!CSS.highlights) return;
    for (const m of this.list) {
      const i = this.letters.find(m);
      if (i >= 0) this.ranges.set(m.id, this.letters.range(i, i + m.text.length));
    }
    for (const k of ["mark", "question"] as const) {
      const r = this.list.filter((m) => m.kind === k && this.ranges.has(m.id)).map((m) => this.ranges.get(m.id)!);
      share("lesson-" + k, this, r);
    }
    this.point();
  }
  point() {
    const r = this.ranges.get(this.picked);
    share("lesson-picked", this, r ? [r] : []);
  }
  clear() {
    for (const k of ["lesson-mark", "lesson-question", "lesson-picked"]) share(k, this, []);
  }
  range(id: string) {
    return this.ranges.get(id);
  }
  /** In the order of the page. */
  sorted() {
    const l = this.letters;
    return l
      ? [...this.list]
          .map((m) => ({ m, i: l.find(m) }))
          .filter((x) => x.i >= 0)
          .sort((a, b) => a.i - b.i)
          .map((x) => x.m)
      : this.list;
  }
  at(x: number, y: number) {
    for (const [id, r] of this.ranges)
      for (const b of r.getClientRects()) if (x >= b.left && x <= b.right && y >= b.top && y <= b.bottom) return id;
    return "";
  }
  async add(r: Range, kind: LessonMark["kind"], a: string) {
    const l = this.letters!;
    let from = l.offset(r.startContainer, r.startOffset);
    let to = l.offset(r.endContainer, r.endOffset);
    while (from < to && /\s/.test(l.text[from])) from++;
    while (to > from && /\s/.test(l.text[to - 1])) to--;
    if (from < 0 || to <= from) return;
    const m: LessonMark = {
      id: crypto.randomUUID().slice(0, 8),
      kind,
      text: l.text.slice(from, to),
      before: l.text.slice(Math.max(0, from - 40), from),
      after: l.text.slice(to, to + 40),
      a,
      made: Date.now(),
    };
    await this.save(m);
    return m;
  }
  async save(m: LessonMark) {
    const old = this.list;
    this.list = [...old.filter((x) => x.id !== m.id), m];
    sure("put", `/marks/${enc(this.ref)}`, m).catch((e) => {
      this.list = old;
      fail(e);
    });
  }
  async remove(m: LessonMark) {
    const old = this.list;
    this.list = old.filter((x) => x.id !== m.id);
    if (this.picked === m.id) this.picked = "";
    toast("Removed the mark", { action: { label: "Undo", run: () => void this.save(m) } });
    sure("del", `/marks/${enc(this.ref)}?id=${m.id}`).catch((e) => {
      this.list = old;
      fail(e);
    });
  }
}
// Several documents are open at once and share the names of the highlights, so each keeps its own ranges.
const owners = new Map<string, Map<object, Range[]>>();
export function share(name: string, owner: object, ranges: Range[]) {
  if (!CSS.highlights) return;
  const all = owners.get(name) ?? new Map<object, Range[]>();
  owners.set(name, all);
  if (ranges.length) all.set(owner, ranges);
  else all.delete(owner);
  const flat = [...all.values()].flat();
  if (flat.length) CSS.highlights.set(name, new Highlight(...flat));
  else CSS.highlights.delete(name);
}
export const quiet = <T>(f: () => T) => untrack(f);
