// The words of a page, and where each letter stands. Selecting, highlighting, find and copying all work on this, not on
// the browser's own selection: that one jumps about on a PDF, and forgets pages that have scrolled away.
import type { PageViewport } from "pdfjs-dist";
import { linesOf, pageText, type Line, type Span, type TextItem } from "../../../../shared/pdf.ts";

/** Part of a page as it is shown, in fractions of its width and height. */
export type Rect = { x: number; y: number; w: number; h: number };
/** A page and an offset into its text. */
export type Spot = [page: number, at: number];
/** A line in its own direction: `from` and `to` along it, `base` across it (its baseline). */
type Row = { line: Line; cos: number; sin: number; from: number; to: number; base: number; size: number; block: Block };
/** `left` and `right`: as far as its column goes. */
type Block = { from: number; to: number; left: number; right: number; rows: Row[] };

const pen = typeof OffscreenCanvas === "undefined" ? null : new OffscreenCanvas(1, 1).getContext("2d")!;
const widths = new Map<string, Map<string, number>>();
function widthOf(font: string, c: string) {
  let m = widths.get(font);
  if (!m) widths.set(font, (m = new Map()));
  let w = m.get(c);
  if (w === undefined) {
    const f = `100px "${font}", serif`;
    if (pen!.font !== f) pen!.font = f;
    m.set(c, (w = pen!.measureText(c).width));
  }
  return w;
}

const isWord = (c: string | undefined) => !!c && /[\p{L}\p{N}\p{M}_'’]/u.test(c);
const along = (r: { cos: number; sin: number }, x: number, y: number) => x * r.cos + y * r.sin;
const across = (r: { cos: number; sin: number }, x: number, y: number) => y * r.cos - x * r.sin;

export class Words {
  text: string;
  rows: Row[] = [];
  blocks: Block[] = [];
  mono = new Set<string>();
  private edges = new Map<Span, number[]>();
  constructor(items: Partial<TextItem>[], styles: Record<string, { fontFamily: string }> = {}) {
    const said = pageText(items);
    this.text = said.text;
    for (const line of linesOf(said)) {
      const main = line.spans.find((s) => s.y === line.y && s.size === line.size) || line.spans[0];
      const turn = { cos: Math.cos(main.turn), sin: Math.sin(main.turn) };
      const ink = line.spans.filter((s) => this.text.slice(s.at, s.end).trim());
      const from = Math.min(...ink.map((s) => along(turn, s.x, s.y)));
      const to = Math.max(...ink.map((s) => along(turn, s.x, s.y) + s.w));
      const base = across(turn, main.x, main.y);
      const last = this.rows.at(-1);
      const b = last?.block;
      // Lines close under each other in one column make a block. Beside a short line there is still its block, not the next column.
      const joined =
        b &&
        Math.abs(last.cos - turn.cos) + Math.abs(last.sin - turn.sin) < 0.02 &&
        last.base - base > 0 &&
        last.base - base < Math.max(last.size, line.size) * 2.1 &&
        Math.max(last.size, line.size) < Math.min(last.size, line.size) * 1.15 &&
        Math.min(b.to, to) - Math.max(b.from, from) > Math.min(b.to - b.from, to - from) * 0.3;
      const block = joined ? b : { from, to, left: from, right: to, rows: [] };
      if (!joined) this.blocks.push(block);
      block.from = Math.min(block.from, from);
      block.to = Math.max(block.to, to);
      const row: Row = { line, ...turn, from, to, base, size: line.size, block };
      block.rows.push(row);
      this.rows.push(row);
    }
    columnsOf(this.blocks);
    // Code is set in a font whose letters are all equally wide, whether or not the file says so.
    const seen = new Map<string, number[]>();
    for (const s of said.spans) {
      const t = this.text.slice(s.at, s.end);
      if (t.length > 3 && /[a-z]/i.test(t)) seen.set(s.font, [...(seen.get(s.font) || []), s.w / t.length / s.size]);
    }
    for (const [font, w] of seen)
      if (w.length > 2 ? Math.max(...w) - Math.min(...w) < 0.02 : styles[font]?.fontFamily === "monospace")
        this.mono.add(font);
    for (const s of said.spans)
      if (!seen.has(s.font) && styles[s.font]?.fontFamily === "monospace") this.mono.add(s.font);
  }
  /** The page's own fonts have arrived: measure again. */
  measure() {
    for (const r of this.rows) for (const s of r.line.spans) widths.delete(s.font);
    this.edges.clear();
  }

  /** Where each letter of a run begins, from its start. The file gives the run's whole width; justified lines keep the rest in their spaces. */
  private marks(s: Span): number[] {
    const have = this.edges.get(s);
    if (have) return have;
    const t = this.text.slice(s.at, s.end);
    const w = Array.from({ length: t.length }, (_, i) => (pen ? (widthOf(s.font, t[i]) * s.size) / 100 : 1));
    const sum = w.reduce((a, b) => a + b, 0);
    const gaps = pen ? t.split(" ").length - 1 : 0;
    const rest = s.w - sum;
    const each = gaps && rest > -sum * 0.15 && rest < sum * 0.6 ? rest / gaps : 0;
    const scale = each || !sum ? 1 : s.w / sum;
    const out = [0];
    for (let i = 0; i < t.length; i++) out.push(out[i] + w[i] * scale + (t[i] === " " ? each : 0));
    this.edges.set(s, out);
    return out;
  }
  private x(r: Row, at: number) {
    for (const s of r.line.spans) {
      if (at < s.at) return along(r, s.x, s.y);
      if (at <= s.end && (at < s.end || s === r.line.spans.at(-1) || r.line.spans.every((o) => o.at !== at)))
        return along(r, s.x, s.y) + this.marks(s)[at - s.at];
    }
    return r.to;
  }
  /** The stretches of the page that hold this text, one for each line. */
  rects(from: number, to: number, v: PageViewport): Rect[] {
    const out: Rect[] = [];
    for (const r of this.rows) {
      if (r.line.end <= from || r.line.at >= to) continue;
      const a = Math.max(r.from, this.x(r, Math.max(from, r.line.at)));
      const b = Math.min(r.to, this.x(r, Math.min(to, r.line.end)));
      if (b - a < 0.5) continue;
      const lo = r.base - r.size * 0.27;
      const hi = r.base + r.size * 0.88;
      const p = [
        [a, lo],
        [b, hi],
      ].map(([l, c]) => v.convertToViewportPoint(l * r.cos - c * r.sin, l * r.sin + c * r.cos));
      const x = Math.min(p[0][0], p[1][0]);
      const y = Math.min(p[0][1], p[1][1]);
      out.push({
        x: x / v.width,
        y: y / v.height,
        w: Math.abs(p[0][0] - p[1][0]) / v.width,
        h: Math.abs(p[0][1] - p[1][1]) / v.height,
      });
    }
    return out;
  }
  /** The place in the text nearest to a point of the page (in fractions), and whether the point is on the text itself. */
  at(x: number, y: number, v: PageViewport): { at: number; on: boolean } {
    const [px, py] = v.convertToPdfPoint(x * v.width, y * v.height);
    let best: Row | null = null;
    let least = Infinity;
    let dy = 0;
    for (const r of this.rows) {
      const l = along(r, px, py);
      const c = across(r, px, py);
      const up = Math.max(0, c - r.base - r.size * 0.95);
      const low = Math.max(0, r.base - r.size * 0.3 - c);
      const out = (a: number, b: number) => Math.max(0, a - l, l - b);
      const d = Math.hypot(out(r.block.left, r.block.right), up + low) + out(r.from, r.to) * 0.001;
      if (d < least) {
        least = d;
        best = r;
        dy = up - low;
      }
    }
    if (!best) return { at: 0, on: false };
    const r = best;
    const l = along(r, px, py);
    if (dy < -r.size * 0.8 && r === r.block.rows.at(-1)) return { at: r.line.end, on: false };
    if (dy > r.size * 0.8 && r === r.block.rows[0]) return { at: r.line.at, on: false };
    let at = r.line.at;
    let near = Infinity;
    for (const s of r.line.spans) {
      const start = along(r, s.x, s.y);
      const m = this.marks(s);
      for (let i = 0; i < m.length; i++) {
        const d = Math.abs(start + m[i] - l);
        if (d < near - 1e-6) {
          near = d;
          at = s.at + i;
        }
      }
    }
    return { at, on: !dy && l > r.from - 2 && l < r.to + 2 };
  }
  /** The word at a place, even when a line end splits it. */
  word(at: number): [number, number] {
    const t = this.text;
    let a = at;
    let b = at;
    if (!isWord(t[a]) && isWord(t[a - 1])) a = b = at - 1;
    if (!isWord(t[a])) return [a, Math.min(t.length, a + 1)];
    for (;;) {
      while (isWord(t[a - 1])) a--;
      if (/[\p{L}][-‐]\n$/u.test(t.slice(Math.max(0, a - 3), a)) && /\p{Ll}/u.test(t[a])) a -= 2;
      else break;
    }
    for (;;) {
      while (isWord(t[b])) b++;
      if (/^[-‐]\n\p{Ll}/u.test(t.slice(b, b + 3))) b += 2;
      else break;
    }
    return [a, b];
  }
  /** The paragraph at a place. */
  paragraph(at: number): [number, number] {
    const r = this.rows.find((r) => at <= r.line.end) || this.rows.at(-1);
    if (!r) return [0, 0];
    const l = r.block.rows;
    let i = l.indexOf(r);
    let j = i;
    while (i > 0 && !starts(l[i], l[i - 1])) i--;
    while (j + 1 < l.length && !starts(l[j + 1], l[j])) j++;
    return [l[i].line.at, l[j].line.end];
  }
  private code: Set<Row> | null = null;
  /** Whether a line is code. One without a letter ("}", or the number of an empty line) is what the lines beside it are. */
  isCode(r: Row): boolean {
    if (!this.code) {
      const kind = this.rows.map((r) => {
        let n = 0;
        let all = 0;
        if (!/\p{L}/u.test(r.line.text)) return 0;
        r.line.spans.forEach((s, i) => {
          const t = this.text.slice(s.at, s.end).replace(/\s/g, "");
          if (!i && /^\d+$/.test(t)) return;
          all += t.length;
          if (this.mono.has(s.font)) n += t.length;
        });
        return n > all * 0.6 ? 1 : -1;
      });
      const beside = (i: number, d: 1 | -1) => {
        for (let k = i + d; kind[k] !== undefined; k += d) {
          if (Math.abs(this.rows[k].base - this.rows[k - d].base) > this.rows[i].size * 2.6) return false;
          if (kind[k]) return kind[k] > 0;
        }
        return false;
      };
      this.code = new Set(this.rows.filter((_, i) => kind[i] > 0 || (!kind[i] && (beside(i, -1) || beside(i, 1)))));
    }
    return this.code.has(r);
  }
}

/** The empty end of a short line still belongs to it, up to where the lines above and below it end. The empty place under a
 *  short column does not belong to the column beside it, so what stands over two columns, like a title, widens neither. */
function columnsOf(blocks: Block[]) {
  if (blocks.length > 120) return; // a table or an index: every block is a column
  const turned = (a: Block, b: Block) =>
    Math.abs(a.rows[0].cos - b.rows[0].cos) + Math.abs(a.rows[0].sin - b.rows[0].sin) > 0.02;
  const shared = (a: Block, b: Block) => Math.min(a.to, b.to) - Math.max(a.from, b.from);
  const beside = (a: Block, b: Block) =>
    shared(a, b) < 0 && a.rows[0].base >= b.rows.at(-1)!.base && b.rows[0].base >= a.rows.at(-1)!.base;
  const near = blocks.map((o) =>
    blocks.filter((b) => b !== o && !turned(o, b) && shared(o, b) > (b.to - b.from) * 0.5),
  ); // what each block stands over or under
  blocks.forEach((o, i) => {
    if (near[i].some((a, k) => near[i].slice(k + 1).some((b) => beside(a, b)))) return;
    for (const b of near[i]) {
      b.left = Math.min(b.left, o.from);
      b.right = Math.max(b.right, o.to);
    }
  });
}

const bullet = /^\s*([•●▪◦■‣∙·]|[–—*.]\s|\(?\d{1,2}[.)]\s|\(?[a-z][.)]\s)/;
/** Whether a line opens a paragraph: it is indented, stands further off, or carries a bullet. */
function starts(r: Row, before: Row) {
  const l = r.block.rows;
  const gap =
    l.length > 2
      ? l
          .slice(1)
          .map((x, i) => l[i].base - x.base)
          .sort((a, b) => a - b)[(l.length - 1) >> 1]
      : r.size * 1.25;
  return (
    bullet.test(r.line.text) ||
    (r.from > r.block.from + r.size * 0.8 &&
      before.from < r.block.from + r.size * 0.4 &&
      r.from < r.block.from + r.size * 4 &&
      !bullet.test(before.line.text)) ||
    before.base - r.base > gap * 1.3
  );
}

/** Where a heading stands in the text of its page, or -1. Its words often stand there before it, in a sentence or under a figure: the
 *  heading is a line of its own, behind its number if it has one. A long one goes on in the next line. */
export function headingAt(w: Words, h: { no?: string; title: string }): number {
  const plain = (s: string) =>
    s
      .toLowerCase()
      .replace(/[^\p{L}\p{N}]+/gu, " ")
      .trim();
  const title = plain(h.title);
  const named = plain(`${h.no ?? ""} ${h.title}`);
  let found = { at: -1, sure: 0 };
  w.rows.forEach((r, i) => {
    const line = plain(r.line.text);
    if (!line) return;
    const both = plain(`${line} ${w.rows[i + 1]?.line.text ?? ""}`);
    const over = (t: string) => t.startsWith(line + " ") && both.startsWith(t);
    const sure = h.no && line.startsWith(named) ? 4 : line === title ? 3 : over(named) ? 2 : over(title) ? 1 : 0;
    if (sure > found.sure) found = { at: r.line.at, sure };
  });
  return found.at;
}

export type Part = { page: number; words: Words; from: number; to: number };
type Piece = Part & { row: Row; text: string; a: number; code: boolean };

/** What to put on the clipboard: paragraphs without the page's line ends, code with its columns. */
export function textOf(parts: Part[]): { text: string; code: boolean } {
  const all: Piece[] = [];
  for (const [i, p] of parts.entries())
    for (const row of p.words.rows) {
      const a = Math.max(p.from, row.line.at);
      const b = Math.min(p.to, row.line.end);
      const text = p.words.text.slice(a, b);
      if (b <= a || !text.trim()) continue;
      // Between two pages stand a page number and a running head that belong to neither.
      if (parts.length > 1 && row.block.rows.length === 1 && text.length < 90) {
        const bases = p.words.rows.map((r) => r.base);
        const high = Math.max(...bases);
        const low = Math.min(...bases);
        if ((i > 0 && row.base > high - row.size * 1.2) || (i < parts.length - 1 && row.base < low + row.size * 1.2))
          continue;
      }
      all.push({ ...p, row, text, a, code: p.words.isCode(row) });
    }
  const said = parts
    .map((p) => p.words.text)
    .join("\n")
    .toLowerCase();
  const mono = all.reduce((n, p) => n + (p.code ? p.text.length : 0), 0);
  const size = all.reduce((n, p) => n + p.text.length, 0);
  let out = "";
  for (let i = 0; i < all.length;) {
    let j = i;
    while (j < all.length && all[j].code === all[i].code) j++;
    const run = all.slice(i, j);
    const short = all[i].code && run.length === 1 && i > 0 && j < all.length; // one line of code within a sentence is only a word
    out += (out ? (short ? " " : "\n\n") : "") + (all[i].code && !short ? columns(run) : flow(run, said));
    i = j;
  }
  return { text: out, code: mono > size * 0.6 };
}
function flow(list: Piece[], said: string): string {
  let out = "";
  list.forEach((p, i) => {
    const t = p.text.replace(/\s+/g, " ").trim();
    const before = list[i - 1];
    if (!before) return void (out = t);
    const same = before.row.block === p.row.block;
    const broken = /\p{L}[-‐]$/u.test(out) && /^\p{Ll}/u.test(t);
    if (broken) {
      const a = out.match(/[\p{L}\p{M}]+(?=[-‐]$)/u)![0].toLowerCase();
      const b = t.match(/^[\p{L}\p{M}]+/u)![0].toLowerCase();
      out = said.includes(`${a}-${b}`) && !said.includes(a + b) ? out + t : out.slice(0, -1) + t;
    } else if (bullet.test(t)) out += "\n" + t.replace(/^[.●▪◦■‣∙·] /, "• ");
    else if (same && before.row.to - p.row.block.from < (p.row.block.to - p.row.block.from) * 0.6) out += "\n" + t;
    else if (same ? starts(p.row, before.row) : !(/[\p{Ll},]$/u.test(out) && /^[\p{Ll}(]/u.test(t))) out += "\n\n" + t;
    else out += (/[—/]$/.test(out) ? "" : " ") + t;
  });
  return out;
}
const straight = (s: string) =>
  s
    .replace(/[‘’‛′]/g, "'")
    .replace(/[“”‟]/g, '"')
    .replace(/[−–‐‑]/g, "-")
    .replace(/[\u00a0\u2002-\u200a]/g, " ")
    .replace(/˜/g, "~")
    .replace(/ˆ/g, "^")
    .replace(/\u00ad|\u200b/g, "");
/** Code again as it was typed: every run goes to the column it is printed at, and numbers beside the lines go away. */
function columns(list: Piece[]): string {
  type Bit = { x: number; w: number; t: string; mono: boolean };
  const lines: {
    page: number;
    base: number;
    bits: Bit[];
    /** How the printed line begins, selected or not. */ first: Span;
    words: Words;
  }[] = [];
  for (const p of list) {
    let l = lines.find((l) => l.page === p.page && Math.abs(l.base - p.row.base) < p.row.size * 0.35);
    const first = p.row.line.spans.reduce((a, b) => (b.x < a.x ? b : a));
    if (!l) lines.push((l = { page: p.page, base: p.row.base, bits: [], first, words: p.words }));
    else if (first.x < l.first.x) l.first = first;
    for (const s of p.row.line.spans) {
      const a = Math.max(s.at, p.a);
      const b = Math.min(s.end, p.a + p.text.length);
      const t = p.words.text.slice(a, b);
      if (b > a && t.trim())
        l.bits.push({
          x: along(p.row, s.x, s.y) + (s.w * (a - s.at)) / (s.end - s.at),
          w: (s.w * (b - a)) / (s.end - s.at),
          t,
          mono: p.words.mono.has(s.font),
        });
    }
  }
  lines.sort((a, b) => a.page - b.page || b.base - a.base);
  for (const l of lines) l.bits.sort((a, b) => a.x - b.x);
  const number = /^\s*(\d{1,4})(?=\s{2}|\s*$)/;
  const numbers = lines.map((l) => number.exec(l.words.text.slice(l.first.at, l.first.end))?.[1]);
  const steps = numbers.filter((n, i) => n && numbers[i - 1] && +n === +numbers[i - 1]! + 1).length;
  if (lines.length > 1 && steps >= (lines.length - 1) * 0.7)
    lines.forEach((l, i) => {
      if (!numbers[i] || !number.test(l.bits[0].t)) return;
      const b = l.bits[0];
      const cut = b.t.indexOf(numbers[i]!) + numbers[i]!.length;
      const rest = b.t.slice(cut);
      if (!rest.trim()) l.bits.shift();
      else {
        const lead = cut + rest.length - rest.trimStart().length;
        l.bits[0] = { ...b, x: b.x + (b.w * lead) / b.t.length, w: b.w * (1 - lead / b.t.length), t: rest.trimStart() };
      }
    });
  const all = lines.flatMap((l) => l.bits);
  const each = all
    .filter((b) => b.mono && b.t.length > 1)
    .map((b) => b.w / b.t.length)
    .sort((a, b) => a - b);
  const wide = each[each.length >> 1] || 5;
  const left = Math.min(...all.map((b) => b.x));
  const gaps = lines
    .slice(1)
    .map((l, i) => lines[i].base - l.base)
    .filter((g) => g > 0)
    .sort((a, b) => a - b);
  const step = gaps[Math.floor(gaps.length * 0.3)] || 0;
  return lines
    .map((l, i) => {
      let s = "";
      for (const b of l.bits) {
        const lead = b.t.length - b.t.trimStart().length;
        const col = Math.round((b.x - left) / wide) + lead;
        s = s.length < col ? s.padEnd(col) + b.t.trimStart() : s + b.t;
      }
      const gap = i && step && lines[i - 1].page === l.page ? Math.round((lines[i - 1].base - l.base) / step) - 1 : 0;
      return "\n".repeat(Math.max(0, Math.min(2, gap))) + straight(s).trimEnd();
    })
    .join("\n")
    .replace(/[␣ ]*\n\s*↩→/g, (a) => (a.includes("␣") ? " " : "")); // a long line that was broken for print
}

/** What a piece of code is written in, as the ending of a file name. */
export function endingOf(code: string, usual = "txt"): string {
  const has = (r: RegExp) => r.test(code);
  if (has(/^\s*(linux>|unix>|\$ |% |prompt> )/m) || has(/^#!.*\b(ba)?sh/)) return "sh";
  if (has(/%[re]?[a-ds][xpi]l?\b|^\s*(mov|push|pop|lea|call|ret|jmp|cmp)[bwlq]?\s/m)) return "s";
  if (
    has(
      /^\s*(def |class )[^{]*:\s*(#.*)?$|^\s*(import|from) [\w.]+|\bself\.|\bprint\(|^\s*(for|if|while|with) .*:\s*$/m,
    ) &&
    !has(/;\s*$/m)
  )
    return "py";
  if (has(/\bfn \w+|\blet mut\b|\bimpl\b|println!/)) return "rs";
  if (has(/^package \w+|\bfunc (\(|\w+\()|:=/m)) return "go";
  if (has(/\bpub fn\b|@import\(/)) return "zig";
  if (has(/^\s*(select|insert into|create table)\b/im)) return "sql";
  if (has(/std::|\btemplate\s*<|\bnullptr\b|\bcout\b|__global__|__device__|\bclass \w+/)) return "cpp";
  if (has(/#include|\b(int|void|char|unsigned|size_t|struct|typedef|double|float|long)\b[^=]*[({;*]|->|printf\(/))
    return "c";
  if (has(/\b(const|let|var|function)\b|=>/)) return "js";
  return usual;
}
