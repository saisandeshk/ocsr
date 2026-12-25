// What a cell printed, as it stands on the paper in the end: a carriage return writes over its line, colors stay, and of
// something endless the beginning and the end are kept.
import type { Text } from "../../../shared/cells.ts";

/** A stretch of letters in one style; the style as the numbers of its color code. */
type Piece = { text: string; style: string };
const HEAD = 400;
const TAIL = 1600;
const WIDE = 20_000;
// CSI sequences, titles and the like, single escapes, and control letters. An unfinished one at the end waits.
// eslint-disable-next-line no-control-regex
const CODE =
  /\x1b\[([\d;:?]*)([@-~])|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[()][A-Z0-9]|\x1b[=>78DEHMc]|[\0-\x1a\x7f]/g;
const PART = /\x1b(?:\[[\d;:?]*|\][^\x07\x1b]{0,2000}\x1b?|[()]?)?$/;

const length = (l: Piece[]) => l.reduce((n, p) => n + p.text.length, 0);
/** A line as text again. */
const said = (l: Piece[]) => l.map((p) => (p.style ? `\x1b[${p.style}m${p.text}\x1b[0m` : p.text)).join("");
/** Letters [a, b) of a line. */
function slice(l: Piece[], a: number, b = Infinity): Piece[] {
  const out: Piece[] = [];
  let at = 0;
  for (const p of l) {
    const text = p.text.slice(Math.max(0, a - at), Math.max(0, b - at));
    if (text) out.push({ text, style: p.style });
    at += p.text.length;
  }
  return out;
}

/** The style after a color code. What was set stays set until it is taken back. */
export function styled(style: string, codes: string): string {
  const has = new Map<string, string>(style ? parts(style).map((c) => [slot(c), c]) : []);
  for (const c of parts(codes || "0")) {
    const n = parseInt(c);
    if (!n) has.clear();
    else if (n === 22) (has.delete("bold"), has.delete("dim"));
    else if (n === 39) has.delete("fg");
    else if (n === 49) has.delete("bg");
    else if (n >= 23 && n <= 29) has.delete(String(n - 20));
    else has.set(slot(c), c);
  }
  return [...has.values()].join(";");
}
/** "1;38;5;200" is two: bold, and a color of the 256. */
function parts(codes: string): string[] {
  const n = codes.replaceAll(":", ";").split(";");
  const out: string[] = [];
  for (let i = 0; i < n.length; i++) {
    const more = (n[i] === "38" || n[i] === "48") && (n[i + 1] === "5" ? 2 : n[i + 1] === "2" ? 4 : 0);
    out.push(more ? n.slice(i, (i += more) + 1).join(";") : n[i]);
  }
  return out;
}
const slot = (c: string) => {
  const n = parseInt(c);
  if (n === 1) return "bold";
  if (n === 2) return "dim";
  if ((n >= 30 && n <= 38) || (n >= 90 && n <= 97)) return "fg";
  if ((n >= 40 && n <= 48) || (n >= 100 && n <= 107)) return "bg";
  return String(n);
};

export class Paper {
  err: boolean;
  /** Lines of the beginning, then those of the end. */
  private head: Piece[][] = [];
  private tail: Piece[][] = [[]];
  private missing = 0;
  private row = 0; // in the tail
  private col = 0;
  private style = "";
  private rest = "";
  /** The first line that is other than it was when someone last looked. */
  private changed = 0;
  constructor(err = false) {
    this.err = err;
  }
  /** Whether the last line has no end yet. */
  get open() {
    return length(this.tail.at(-1)!) > 0;
  }
  write(text: string) {
    text = this.rest + text;
    const part = PART.exec(text);
    this.rest = part?.[0] ?? "";
    if (part) text = text.slice(0, part.index);
    let at = 0;
    for (const m of text.matchAll(CODE)) {
      this.put(text.slice(at, m.index));
      at = m.index + m[0].length;
      this.code(m[0], m[1], m[2]);
    }
    this.put(text.slice(at));
  }
  private touch(row = this.row) {
    this.changed = Math.min(this.changed, this.head.length + row);
  }
  private put(text: string) {
    if (!text) return;
    this.touch();
    const l = this.tail[this.row];
    const n = length(l);
    const last = l.at(-1);
    if (this.col >= WIDE) return;
    if (this.col + text.length > WIDE) text = text.slice(0, WIDE - this.col - 1) + "…";
    if (this.col === n) {
      if (last?.style === this.style) last.text += text;
      else l.push({ text, style: this.style });
    } else {
      const gap = this.col > n ? [{ text: " ".repeat(this.col - n), style: "" }] : [];
      this.tail[this.row] = [
        ...slice(l, 0, this.col),
        ...gap,
        { text, style: this.style },
        ...slice(l, this.col + text.length),
      ];
    }
    this.col += text.length;
  }
  private code(all: string, args = "", kind?: string) {
    const n = Math.min(10_000, parseInt(args) || 1);
    if (all === "\n") this.down();
    else if (all === "\r") this.col = 0;
    else if (all === "\b") this.col = Math.max(0, this.col - 1);
    else if (all === "\t") this.put(" ".repeat(8 - (this.col % 8)));
    else if (kind === "m") this.style = styled(this.style, args);
    else if (kind === "K" || kind === "J") {
      this.touch();
      const l = this.tail[this.row];
      const how = parseInt(args) || 0;
      this.tail[this.row] =
        how === 0
          ? slice(l, 0, this.col)
          : how === 1
            ? [{ text: " ".repeat(this.col), style: "" }, ...slice(l, this.col)]
            : [];
      if (kind === "J" && how === 0) this.tail.length = this.row + 1;
      if (kind === "J" && how > 1) {
        // The whole screen: everything that was printed so far.
        this.head = [];
        this.tail = [[]];
        this.missing = this.row = this.col = this.changed = 0;
      }
    } else if (kind === "A" || kind === "F") {
      this.row = Math.max(0, this.row - n);
      if (kind === "F") this.col = 0;
    } else if (kind === "B" || kind === "E") {
      this.row = Math.min(this.tail.length - 1, this.row + n);
      if (kind === "E") this.col = 0;
    } else if (kind === "C") this.col = Math.min(WIDE, this.col + n);
    else if (kind === "D") this.col = Math.max(0, this.col - n);
    else if (kind === "G") this.col = n - 1;
  }
  private down() {
    this.col = 0;
    if (++this.row < this.tail.length) return;
    this.tail.push([]);
    this.touch();
    if (this.head.length < HEAD) {
      // A program that moves up again finds the last lines still loose.
      if (this.tail.length > 100) {
        this.head.push(this.tail.shift()!);
        this.row--;
      }
    } else if (this.tail.length > TAIL) {
      this.tail.shift();
      this.row--;
      this.missing++;
      this.changed = Math.min(this.changed, HEAD);
    }
  }
  get lines(): Piece[][] {
    // An end of line at the very end begins no new one.
    const all = [...this.head, ...this.tail];
    return all.at(-1)!.length ? all : all.slice(0, -1);
  }
  private get gap() {
    return this.missing ? { at: this.head.length, lines: this.missing } : undefined;
  }
  all(): Text {
    const gap = this.gap;
    return { t: "text", lines: this.lines.map(said), ...(this.err ? { err: true } : {}), ...(gap ? { gap } : {}) };
  }
  /** What is other than when it was last asked, or null. */
  news(): { from: number; lines: string[]; gap?: Text["gap"] } | null {
    const lines = this.lines;
    if (this.changed > lines.length) return null;
    const from = this.changed;
    this.changed = Infinity;
    const gap = this.gap;
    return { from, lines: lines.slice(from).map(said), ...(gap ? { gap } : {}) };
  }
  /** Takes away everything from the last line on that `test` knows, and returns it without colors. */
  cut(test: RegExp): string {
    const plain = this.lines.map((l) => l.map((p) => p.text).join(""));
    const from = plain.findLastIndex((l) => test.test(l));
    if (from < 0) return "";
    const loose = Math.min(from, this.head.length);
    this.tail = [...this.lines.slice(loose, from), []];
    this.head = this.head.slice(0, loose);
    this.row = this.tail.length - 1;
    this.col = 0;
    this.changed = 0;
    return plain.slice(from).join("\n");
  }
  get empty() {
    return !this.head.length && this.tail.length === 1 && !this.tail[0].length;
  }
}
