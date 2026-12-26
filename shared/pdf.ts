// What a PDF says, as text. The server (find, outlines, page numbers) and the reader (selection, highlights, copying)
// use these same rules, so a position in a page means the same thing on both sides.

import type { Box } from "./cut.ts";
import type { Cited } from "./papers.ts";

/** A book as the library lists it. `id` is a hash of the file's content. */
export type Book = {
  id: string;
  title: string;
  by?: string;
  pages: number;
  added: number;
  size: number;
  /** The shelf it stands on: a folder of yours, or nothing for what you added yourself. */
  shelf?: string;
  url?: string;
  opened?: number;
  /** What is at the top edge, and the page being read. */ at?: Place & { on?: number };
  /** Why it cannot be read. "locked" asks for a password. */
  bad?: string;
  locked?: boolean;
};
/** A place: a page (from 1) and how far down it, from 0 to 1. */
export type Place = { page: number; y?: number };
export type Heading = { no?: string; title: string; page: number; y: number; depth: number };
/** Everything the reader needs to lay a book out before it has read a byte of the file. */
export type BookInfo = Book & {
  /** Runs of pages of one size, in points: [how many, width, height]. */
  sizes: [number, number, number][];
  /** The numbers printed on the pages, where they differ from 1, 2, 3. */
  labels?: string[];
  outline: Heading[];
  /** Left and right edge of the text as fractions of the page's width: on odd pages, then on even ones, whose margins often differ. */
  column?: [[number, number], [number, number]];
  /** Whether the text has been read yet. Until then the outline may be thinner and find has nothing. */
  read: boolean;
  view: BookView;
  marks: Highlight[];
  /** What was opened from its bibliography, the latest first. */ cited?: Cited[];
};
/** How you like this document shown. */
export type BookView = {
  zoom?: number | "width" | "page" | "text";
  two?: boolean;
  turn?: number;
  dark?: boolean;
  /** Figures that are kept in view. */ pins?: Pin[];
};
/** A piece of a page in a small window of its own: where in the room around it, from 0 to 1, and how wide in pixels. */
export type Pin = { id: string; name: string; page: number; box: Box; x: number; y: number; w: number };
export type Highlight = {
  id: string;
  kind: "mark" | "question";
  /** First page and offset, last page and offset. */ from: [number, number];
  to: [number, number];
  text: string;
  note?: string;
  made: number;
};
export type Hit = {
  page: number;
  at: number;
  end: number;
  line: string;
  /** Where the hit starts and ends in `line`. */ in: [number, number];
};

export type TextItem = {
  str: string;
  transform: number[];
  width: number;
  height: number;
  fontName: string;
  hasEOL: boolean;
};
/** A run of text in one font. `at` and `end` are offsets into the page's text; x, y (the baseline), w and size are in points, y going up. */
export type Span = {
  at: number;
  end: number;
  x: number;
  y: number;
  w: number;
  size: number;
  font: string;
  turn: number;
};
export type Line = {
  at: number;
  end: number;
  text: string;
  x: number;
  x2: number;
  y: number;
  size: number;
  font: string;
  spans: Span[];
};

export function pageText(items: Partial<TextItem>[]): { text: string; spans: Span[] } {
  let text = "";
  const spans: Span[] = [];
  for (const i of items) {
    if (i.str === undefined) continue;
    const t = i.transform!;
    const size = Math.hypot(t[2], t[3]) || Math.hypot(t[0], t[1]);
    if (i.str) {
      spans.push({
        at: text.length,
        end: text.length + i.str.length,
        x: t[4],
        y: t[5],
        w: i.width!,
        size,
        font: i.fontName!,
        turn: Math.atan2(t[1], t[0]),
      });
      text += i.str;
    }
    if (i.hasEOL) text += "\n";
  }
  return { text, spans };
}

/** The height a link or an outline entry points at, in points, or null for the top of its page. */
export const destTop = (dest: any[]): number | null => {
  const kind = dest[1]?.name;
  const v = kind === "XYZ" ? dest[3] : kind === "FitH" || kind === "FitBH" ? dest[2] : kind === "FitR" ? dest[5] : null;
  return typeof v === "number" ? v : null;
};

export function linesOf({ text, spans }: { text: string; spans: Span[] }): Line[] {
  const out: Line[] = [];
  let k = 0;
  for (let at = 0; at < text.length;) {
    let end = text.indexOf("\n", at);
    if (end < 0) end = text.length;
    const own: Span[] = [];
    while (k < spans.length && spans[k].at < end) own.push(spans[k++]);
    const ink = own.filter((s) => text.slice(s.at, s.end).trim());
    const main = ink.reduce<Span | null>((a, s) => (!a || s.end - s.at > a.end - a.at ? s : a), null);
    if (main)
      out.push({
        at,
        end,
        text: text.slice(at, end),
        x: Math.min(...ink.map((s) => s.x)),
        x2: Math.max(...ink.map((s) => s.x + s.w)),
        y: main.y,
        size: main.size,
        font: main.font,
        spans: own,
      });
    at = end + 1;
  }
  return out;
}

/** Finds words the way a reader means them: across line ends and hyphens, whatever the quotes, accents and case. */
export function finder(query: string): RegExp | null {
  const q = query.normalize("NFKD").replace(/\p{M}/gu, "").trim();
  if (!q) return null;
  const esc = (c: string) => c.replace(/[\\^$.*+?()[\]{}|/-]/g, "\\$&");
  const marks = "\\p{M}*";
  const parts = [...q.matchAll(/\s+|./gsu)].map(([c]) =>
    /^\s/.test(c)
      ? "\\s+"
      : /[-‐‑–—−]/.test(c)
        ? "[-‐‑–—−]?\\s*"
        : /['’‘`]/.test(c)
          ? "['’‘`]"
          : /["“”]/.test(c)
            ? '["“”]'
            : esc(c) + (/\p{L}/u.test(c) ? marks + "(?:[-‐]\\n)?" : ""),
  );
  return new RegExp(parts.join(""), "giu");
}
/** The page's text with accents set apart from their letters would move every offset, so accented letters are swapped for plain ones of the same length. */
export const plain = (text: string) =>
  /[\u00c0-\u024f]/.test(text)
    ? text.replace(/[\u00c0-\u024f]/g, (c) => {
        const d = c.normalize("NFKD").replace(/\p{M}/gu, "");
        return d.length === 1 ? d : c;
      })
    : text;

/* ── Page numbers and outlines, for files that do not carry them ─────────────────────────────── */

const roman = (n: number) => {
  let s = "";
  for (const [v, r] of [
    [100, "c"],
    [90, "xc"],
    [50, "l"],
    [40, "xl"],
    [10, "x"],
    [9, "ix"],
    [5, "v"],
    [4, "iv"],
    [1, "i"],
  ] as const)
    while (n >= v) {
      s += r;
      n -= v;
    }
  return s;
};
const number = (s: string) => {
  for (let n = 1; n < 100; n++) if (roman(n) === s.toLowerCase()) return n;
  return 0;
};

/** Reads the printed page numbers from the tops and bottoms of the pages. Only believed when most pages agree on one offset. */
export function printedNumbers(pages: Line[][]): string[] | undefined {
  const arabic = new Map<number, number>();
  const latin = new Map<number, number>();
  pages.forEach((lines, i) => {
    const edge = [...lines].sort((a, b) => b.y - a.y);
    const near = [...new Set([...edge.slice(0, 2), ...edge.slice(-3)])];
    const seen = new Set<string>();
    for (const l of near)
      for (const w of [l.text.trim().split(/\s+/)[0], l.text.trim().split(/\s+/).pop()!]) {
        if (seen.has(w)) continue;
        seen.add(w);
        const n = /^\d{1,4}$/.test(w) ? +w : 0;
        const r = !n && /^[ivxlc]{1,7}$/i.test(w) ? number(w) : 0;
        if (n) arabic.set(i + 1 - n, (arabic.get(i + 1 - n) || 0) + 1);
        if (r) latin.set(i + 1 - r, (latin.get(i + 1 - r) || 0) + 1);
      }
  });
  const best = (m: Map<number, number>) => [...m].sort((a, b) => b[1] - a[1])[0] || [0, 0];
  const [shift, votes] = best(arabic);
  const [front, some] = best(latin);
  if (shift <= 0 || votes < pages.length * 0.4) return;
  return pages.map((_, i) => {
    const n = i + 1 - shift;
    return n > 0 ? String(n) : some >= 2 && i + 1 - front > 0 ? roman(i + 1 - front) : "";
  });
}

const words = (s: string) =>
  s
    .normalize("NFKD")
    .toLowerCase()
    .replace(/['’]/g, "")
    .replace(/&/g, " and ")
    .replace(/[^\p{L}\p{N}+#]+/gu, " ")
    .trim();
/** "6.4  Cache Memories" → its number and its title. "Chapter 6: Memory" and "Appendix B" count too. */
export function splitHeading(s: string): { no?: string; title: string } {
  const t = s.replace(/\s+/g, " ").trim();
  const m =
    /^(?:(?:chapter|section|part|appendix|lecture)\s+)?((?:\d{1,3}|[A-Z](?=[.\d]))(?:\.\d{1,3}){0,4})(?:[.:)]|\s*[-–—|])?\s+(?=\S)(.+)$/i.exec(
      t,
    );
  return m && /\p{L}/u.test(m[2]) ? { no: m[1], title: m[2] } : { title: t };
}
const parts = (no: string) => no.split(".").map((x) => (/\d/.test(x) ? +x : x.toUpperCase().charCodeAt(0) + 900));
const order = (a: string, b: string) => {
  const x = parts(a);
  const y = parts(b);
  for (let i = 0; i < Math.max(x.length, y.length); i++) if (x[i] !== y[i]) return (x[i] ?? -1) - (y[i] ?? -1);
  return 0;
};
/** The longest run of headings whose numbers only grow. Stray numbers (a list, an exercise, a table) fall outside it. */
function counting(list: Heading[]): Heading[] {
  const ends: number[] = [];
  const back = new Array<number>(list.length);
  list.forEach((h, i) => {
    let lo = 0;
    let hi = ends.length;
    while (lo < hi) {
      const m = (lo + hi) >> 1;
      if (order(list[ends[m]].no!, h.no!) < 0) lo = m + 1;
      else hi = m;
    }
    back[i] = lo ? ends[lo - 1] : -1;
    ends[lo] = i;
  });
  const out: Heading[] = [];
  for (let i = ends.at(-1) ?? -1; i >= 0; i = back[i]) out.unshift(list[i]);
  return out;
}

/** Turns a height in points into how far down its page that is, from 0 to 1. */
type Down = (page: number, y: number) => number;
/** Numbered headings found in the text itself: set larger than the body, or in another font, and in counting order. */
export function headingsIn(pages: Line[][], down: Down): Heading[] {
  const found: Heading[] = [];
  const body = bodySize(pages);
  /** The top line of a page that names a section already begun is a running head. */
  const begun = (no: string) => found.some((h) => h.no === no);
  pages.forEach((lines, i) => {
    const main = new Map<string, number>();
    for (const l of lines) main.set(l.font, (main.get(l.font) || 0) + l.text.length);
    const usual = [...main].sort((a, b) => b[1] - a[1])[0]?.[0];
    const here: Heading[] = [];
    const top = Math.max(...lines.map((l) => l.y));
    lines.forEach((l, k) => {
      const t = l.text.trim();
      if (t.length > 110 || l.size < body * 0.98) return;
      const add = (no: string, title: string) =>
        here.push({
          no,
          title: title.replace(/\s+/g, " ").trim(),
          page: i + 1,
          y: down(i + 1, l.y + l.size),
          depth: no.split(".").length - 1,
        });
      const next = lines[k + 1];
      // A chapter's number alone in large type, its title in the line below.
      if (
        /^(chapter\s+)?(\d{1,2}|[A-Z])$/i.test(t) &&
        l.size > body * 1.4 &&
        next &&
        next.size > body * 1.25 &&
        /^\p{Lu}/u.test(next.text.trim())
      ) {
        const more = lines[k + 2];
        add(t.split(/\s+/).pop()!, next.text + (more && Math.abs(more.size - next.size) < 0.3 ? " " + more.text : ""));
        return;
      }
      const h = splitHeading(t);
      if (
        !h.no ||
        !/^[\p{Lu}“"‘'(\p{N}]/u.test(h.title) ||
        h.title.length < 3 ||
        (/\s\d{1,4}$/.test(h.title) && (l.y === top || /\.\s?\.\s?\./.test(h.title)))
      )
        return;
      if (l.size < body * 1.06 && (l.font === usual || !h.no.includes(".") || (l.y === top && begun(h.no)))) return;
      add(
        h.no,
        h.title +
          (next &&
          next.font === l.font &&
          Math.abs(next.size - l.size) < 0.1 &&
          l.size > body * 1.06 &&
          l.y - next.y < l.size * 1.6 &&
          !splitHeading(next.text).no
            ? " " + next.text
            : ""),
      );
    });
    if (here.length < 9 && here.filter((h) => /\s\d{1,4}$/.test(h.title)).length < 3) found.push(...here); // more than that is a table of contents
  });
  return counting(found);
}
function bodySize(pages: Line[][]) {
  const n = new Map<number, number>();
  for (const p of pages)
    for (const l of p) {
      const s = Math.round(l.size * 10) / 10;
      n.set(s, (n.get(s) || 0) + l.text.length);
    }
  return [...n].sort((a, b) => b[1] - a[1])[0]?.[0] || 10;
}

/** Between 2.1.2 and 2.1.5 stand two headings without a number: they are 2.1.3 and 2.1.4, when the count fits. And what
 *  "6.1, 6.2, 6.3" stand under is 6. */
function countOut(list: Heading[]) {
  // For each depth the headings beside each other: the newest, the number they stand under, the last one counted, and those without since.
  const open: { now: Heading; under?: string; last: number; bare: Heading[] }[] = [];
  for (const h of list) {
    open.length = Math.min(open.length, h.depth + 1);
    const up = open[h.depth - 1]?.now;
    const run = (open[h.depth] ??= { now: h, last: 0, bare: [] });
    run.now = h;
    const [, under, n] = /^(.*?)(\d+)$/.exec(h.no || "") || [];
    if (!n) {
      run.bare.push(h);
      continue;
    }
    if (up && !up.no && under.endsWith(".")) up.no = under.slice(0, -1);
    if ((run.under ?? (up?.no && up.no + ".")) === under && +n - run.last - 1 === run.bare.length)
      run.bare.forEach((x, i) => (x.no = under + (run.last + 1 + i)));
    Object.assign(run, { under, last: +n, bare: [] });
  }
}

/** The file's own outline, with section numbers filled in from the pages and the missing levels added; or one read from the pages. */
export function fullOutline(own: Heading[], pages: Line[][], down: Down): Heading[] {
  const found = headingsIn(pages, down);
  const thin = own.length < 3 || (own.length < pages.length / 60 && found.length > own.length * 4);
  if (thin) return found.length > 2 ? found : own;
  const list = own.map((h) => ({ ...h, ...(h.no ? {} : splitHeading(h.title)) }));
  const same = (a: string, b: string) => {
    const x = words(a).replaceAll(" ", "");
    const y = words(b).replaceAll(" ", "");
    return x === y || (x.length > 8 && y.length > 8 && (x.startsWith(y) || y.startsWith(x)));
  };
  if (list.filter((h) => h.no).length < list.length * 0.3) {
    // The top line of a page is its running head: "41 Linear Algebra" there is page 41.
    for (const h of list)
      if (!h.no) {
        const on = pages[h.page - 1] || [];
        const top = Math.max(...on.map((l) => l.y));
        const l = on
          .filter((l) => l.y < top || h.y < 0.1)
          .map((l) => splitHeading(l.text))
          .find((l) => l.no && same(l.title, h.title));
        if (l) h.no = l.no;
      }
    const sound = new Set(counting(list.filter((h) => h.no)));
    for (const h of list) if (!sound.has(h)) delete h.no;
  }
  countOut(list);
  const have = new Set(list.map((h) => h.no));
  const out: Heading[] = [];
  const add = found.filter((h) => !have.has(h.no));
  let k = 0;
  list.forEach((h, i) => {
    out.push(h);
    const next = list[i + 1];
    while (k < add.length && before(add[k], h)) k++;
    for (; k < add.length && (!next || before(add[k], next)); k++)
      if (h.no && add[k].no!.startsWith(h.no + ".") && parts(add[k].no!).length === parts(h.no).length + 1)
        out.push({ ...add[k], depth: h.depth + 1 });
  });
  return out;
}
const before = (a: Place, b: Place) => a.page < b.page || (a.page === b.page && (a.y ?? 0) < (b.y ?? 0));

/** Where a cited section starts: "9.8", "Section 9.8", "Chapter 6", or words from its title. */
/** Where a reading is, as people write it: "§§7.1–7.3, p. 671", "Ch. 5", "App. B.2". The first section and the first page count. */
export function cited(at: string): { section?: string; page?: string } {
  return {
    section: /(?:§+|\b(?:ch(?:apter)?|sec(?:tion)?|app(?:endix)?)\b\.?)\s*((?:\d+|[A-Z]\b)(?:\.\d+)*)/i.exec(at)?.[1],
    page: /\bpp?\.\s?(\w+)/.exec(at)?.[1],
  };
}
export function findSection(outline: Heading[], section: string): Heading | undefined {
  const no = /^(?:ch(?:apter|\.)?|sec(?:tion|\.)?|§|part|appendix)?\s*((?:\d+|[A-Z](?![a-z]))(?:\.\d+)*)\.?$/i.exec(
    section.trim(),
  )?.[1];
  if (no) return outline.find((h) => h.no?.toLowerCase() === no.toLowerCase());
  const { no: n, title } = splitHeading(section);
  const q = words(title);
  return (
    outline.find((h) => words(h.title) === q) ||
    (n && outline.find((h) => h.no === n)) ||
    outline.find((h) => q.length > 3 && words(h.title).includes(q)) ||
    undefined
  );
}
/** The heading a place falls under. */
export function headingAt(outline: Heading[], at: Place): number {
  let i = -1;
  for (let k = 0; k < outline.length; k++)
    if (outline[k].page < at.page || (outline[k].page === at.page && outline[k].y <= (at.y ?? 0) + 0.02)) {
      if (i < 0 || !before(outline[k], outline[i])) i = k;
    }
  return i;
}

/* ── Titles: naming a file, and matching what a lesson cites to a book on the shelf ───────────── */

export function nameFrom(file: string): { title: string; by?: string; aka: string[] } {
  const stem = file.replace(/^.*\//, "").replace(/\.pdf$/i, "");
  const [first, ...rest] = stem.split("_");
  const said = first.includes("-") && rest.length > 0;
  const aka = [...stem.matchAll(/(?<![A-Za-z])[A-Z][A-Z0-9]{2,6}(?![a-z])/g)].map((m) => m[0]);
  let title = (said ? first : stem).replace(/[-_]+/g, " ").replace(/\s+/g, " ").trim();
  if (aka.length && title.split(" ").length > 3) title = title.replace(new RegExp(`\\s${aka.at(-1)}$`), "");
  const by = said
    ? rest
        .find((r) => !/^(v?\d+(\.\d+)*|\d+e|\d+(st|nd|rd|th)?)$/i.test(r))
        ?.replace(/-et-al$/i, " et al.")
        .replace(/-/g, " ")
    : undefined;
  return { title, by, aka };
}
/** Titles in the file itself are often left over from whatever made it. */
export const goodTitle = (t?: string) => {
  const s = (t || "")
    .replace(/\s+/g, " ")
    .replace(/\s*\((mon|tue|wed|thu|fri|sat|sun)\b[^)]*\)$/i, "")
    .trim();
  return s.length > 3 &&
    /\p{L}{2}/u.test(s) &&
    !/^(untitled|microsoft word|slide \d|document\d*$|title$)|\.(dvi|indd|docx?|tex|pdf|qxd|ps|pptx?|fm)\b|^[\d_.\s-]+$/i.test(
      s,
    )
    ? s
    : undefined;
};
export const goodAuthor = (a?: string) => {
  const s = (a || "")
    .replace(/\s*\([^)]*\)/g, "")
    .replace(/;\s*$/, "")
    .split(/\s*;\s*/)
    .map((x) => x.replace(/^([\p{L}'’-]+), ((?:\p{Lu}[\p{L}.]*\s?)+)$/u, "$2 $1").trim())
    .filter(Boolean)
    .join(", ");
  return s.length > 2 && !/^(author|user|admin|unknown|owner|administrator|\w+@.*)$/i.test(s) ? s : undefined;
};

const small = new Set([
  "a",
  "an",
  "the",
  "of",
  "to",
  "and",
  "in",
  "for",
  "with",
  "on",
  "from",
  "by",
  "edition",
  "ed",
  "2nd",
  "3rd",
  "4th",
  "5th",
  "1st",
  "second",
  "third",
  "fourth",
  "fifth",
  "global",
  "international",
  "book",
]);
/** Names people use that are not the title's initials. */
const known: Record<string, string> = {
  "k and r": "the c programming language",
  kandr: "the c programming language",
  clrs: "introduction to algorithms",
  "dragon book": "compilers principles techniques and tools",
  esl: "the elements of statistical learning",
  prml: "pattern recognition and machine learning",
  sicp: "structure and interpretation of computer programs",
  rlbook: "reinforcement learning an introduction",
};
const telling = (s: string) =>
  words(s)
    .split(" ")
    .filter((w) => w && !small.has(w));
/** What stands before the subtitle. */
const main = (s: string) => s.split(/:|,|\s[-–—(]|\s(?=(?:an?|the)\s)/i)[0];
/** How well a cited title names this book, from 0 to 1. Below 0.75 it is another book: a wrong one is worse than none. */
export function titleMatch(cited: string, book: { title: string; by?: string; aka?: string[] }): number {
  const raw = words(cited);
  const q = known[raw] || raw;
  const t = words(book.title);
  const key = q.replace(/ /g, "");
  if (!q || !t) return 0;
  if (q === t) return 1;
  const all = t.split(" ");
  const initials = (l: string[]) => l.map((w) => w[0]).join("");
  const short = [
    initials(all),
    initials(all.filter((w) => !small.has(w))),
    ...(book.aka || []).map((a) => a.toLowerCase()),
  ];
  if (key.length >= 3 && key.length <= 8 && short.includes(key)) return 0.98;
  if (raw in known) return t.startsWith(q) || t === q.replace(/^the /, "") ? 0.95 : 0;
  const a = telling(q);
  const b = telling(book.title);
  if (!a.length || !b.length) return 0;
  const same = (x: string[], y: string[]) => x.join() === y.join();
  if (same(a, b)) return 0.97;
  // One of the two without its subtitle: "Computer Systems".
  if (same(a, telling(main(book.title))) || same(telling(main(cited)), b)) return 0.93;
  // Cut short, but still saying which book it is: "Hands-On Machine Learning" with nothing about Scikit-Learn.
  const plainly = (l: string[]) => l.filter((w) => w !== "introduction");
  const [x, y] = [plainly(a), plainly(b)];
  if (x.length >= 3 && same(x, y)) return 0.9;
  let k = 0;
  while (k < x.length && x[k] === y[k]) k++;
  if (k >= 5 || (k >= 3 && k === Math.min(x.length, y.length))) return 0.85;
  const have = new Set(b);
  const hit = a.filter((w) => have.has(w)).length;
  return Math.min(hit / a.length, hit / b.length) >= 0.8 ? 0.8 : 0;
}

/* ── Addresses ───────────────────────────────────────────────────────────────────────────────── */

/** "100%25" → "100%". What has a stray "%" in it stays as it is. */
export function decoded(s: string): string {
  try {
    return decodeURIComponent(s);
  } catch {
    return s;
  }
}
/** The last part of an address, as a name. */
export const lastOf = (u: URL) =>
  decoded(u.pathname.split("/").filter(Boolean).pop() || u.hostname.replace(/^www\./, ""));
/** The PDF behind an address, when its form gives it away: arXiv, OpenReview, ACL, GitHub, or a plain .pdf. */
export function pdfAddress(u: URL): { url: string; title: string } | null {
  const host = u.hostname.replace(/^www\./, "");
  const last = lastOf(u).replace(/\.pdf$/i, "");
  if (/(^|\.)arxiv\.org$/.test(host)) {
    const m = /^\/(?:abs|pdf)\/(.+?)(?:\.pdf)?\/?$/.exec(u.pathname);
    return m && { url: `https://arxiv.org/pdf/${m[1]}`, title: `arXiv ${m[1]}` };
  }
  if (host === "openreview.net" && /^\/(forum|pdf)$/.test(u.pathname) && u.searchParams.get("id"))
    return {
      url: `https://openreview.net/pdf?id=${encodeURIComponent(u.searchParams.get("id")!)}`,
      title: "OpenReview paper",
    };
  if (host === "aclanthology.org" && /^\/[\w.-]+\d\/?$/.test(u.pathname))
    return { url: `https://aclanthology.org${u.pathname.replace(/\/$/, "")}.pdf`, title: last };
  if (host === "github.com" && /^\/[^/]+\/[^/]+\/blob\/.+\.pdf$/i.test(u.pathname))
    return { url: u.origin + u.pathname.replace("/blob/", "/raw/"), title: last };
  return /\.pdf$/i.test(u.pathname) ? { url: u.href, title: last.replace(/[-_]+/g, " ") } : null;
}

/** A file is read in pieces of this size. */
export const PIECE = 1 << 14;
/** Numbers of pieces: those that are needed to open the file, and those more that a page needs. */
export type Needs = { size: number; open: number[]; page: number[] };
