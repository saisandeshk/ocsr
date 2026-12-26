// What the words of a paper point to: its bibliography, its figures, tables, formulas, theorems and footnotes, and every
// place that speaks of one. Read from the text, with the file's own links as witnesses where it has some. A reader who is
// shown the wrong figure is worse off than one who is shown none, so what cannot be told for sure is left out.
import { boxOf, layouts, paragraphs, roomOf, type Box, type Column, type Room } from "./cut.ts";
import { findSection, plain, type Heading, type Line, type Span } from "./pdf.ts";

/** One entry of the bibliography. Without a `title`, `text` is all that could be told. */
export type Entry = {
  label?: string;
  text: string;
  authors?: string;
  title?: string;
  /** Where it appeared, and when. */ where?: string;
  year?: string;
  arxiv?: string;
  doi?: string;
  url?: string;
  page: number;
  at: number;
  end: number;
};
export type Kind = "figure" | "table" | "algorithm" | "formula" | "statement" | "section" | "note";
/** Something that a sentence can point to. `at` and `end` are its caption, its number or its words, in the page's text. */
export type Thing = {
  kind: Kind;
  /** As one speaks of it: "Figure 2", "Theorem 1", "Equation 4". */ name: string;
  page: number;
  at: number;
  end: number;
  /** What it says, for a footnote; its caption, for a figure; how it begins, for a section. */ text?: string;
  /** Where it stands on its page: a theorem, a formula with the lines around it. */ box?: Box;
  /** It stands at the end of its page, where it may go on on the next. */ ends?: true;
  /** For a figure, of which only the ink of its page can tell that. */ room?: Room;
};
/** Words that point somewhere: to entries of the bibliography, or to one thing. */
export type Point = { at: number; end: number; cites?: number[]; thing?: number };
/** A paper that was opened from an entry: a book of the library, or an address, of its PDF or of its publisher's page. */
export type Cited = {
  entry: number;
  title: string;
  by?: string;
  id?: string;
  url?: string;
  paper?: boolean;
  at: number;
};
export type Paper = { entries: Entry[]; things: Thing[]; points: Record<number, Point[]> };

/** A link of the file: its corners in points, and where it leads. */
export type Jump = {
  box: [x0: number, y0: number, x1: number, y1: number];
  name?: string;
  url?: string;
  to?: { page: number; x: number | null; y: number | null };
};
export type Leaf = { text: string; lines: Line[]; links: Jump[]; /** The page itself. */ view: Box };

/** A stretch of a line without a gap in it: a line of a column, a cell of a table, the number beside a formula. The text of
 *  a figure often runs into its caption without so much as a space, and only their places tell them apart. */
export type Bit = Omit<Span, "turn" | "w"> & { text: string; x2: number; first: Span };
export function bitsOf(lines: Line[], text: string): Bit[] {
  const out: Bit[] = [];
  for (const l of lines) {
    let b: Bit | undefined;
    let most = 0;
    for (const s of l.spans) {
      const said = text.slice(s.at, s.end);
      if (!said.trim() || Math.abs(s.turn) > 0.02) continue;
      const size = Math.max(b?.size ?? 0, s.size);
      // An ornament before a caption is no letter of it.
      const lone = b && b.end - b.at === 1 && b.size > s.size * 1.8;
      if (!b || lone || Math.abs(s.y - b.y) > size * 0.8 || s.x < b.x2 - size * 2 || s.x > b.x2 + size * 1.6) {
        b = { at: s.at, end: s.end, x: s.x, x2: s.x, y: s.y, size: s.size, font: s.font, text: "", first: s };
        most = 0;
        out.push(b);
      }
      b.end = s.end;
      b.x2 = Math.max(b.x2, s.x + s.w);
      b.text = text.slice(b.at, b.end);
      if (said.length > most) {
        most = said.length;
        b.y = s.y;
        b.size = s.size;
        b.font = s.font;
      }
    }
  }
  return out;
}
/** How much of the narrower of two lies over or under the other. */
export const shared = (a: { x: number; x2: number }, b: { x: number; x2: number }) =>
  (Math.min(a.x2, b.x2) - Math.max(a.x, b.x)) / Math.max(1, Math.min(a.x2 - a.x, b.x2 - b.x));
/** The value that most letters have. */
export function usual<T>(bits: Bit[], of: (b: Bit) => T): T | undefined {
  const n = new Map<T, number>();
  for (const b of bits) n.set(of(b), (n.get(of(b)) ?? 0) + b.text.length);
  let best: T | undefined;
  let most = 0;
  for (const [k, v] of n)
    if (v > most) {
      best = k;
      most = v;
    }
  return best;
}
const tenth = (v: number) => Math.round(v * 10) / 10;

/** The lines that go on under this one in the same type, as those of a caption do. They keep one distance, and none of them
 *  has a gap in it, as the first row of a table has. */
export function under(bits: Bit[], b: Bit, most = 16): Bit[] {
  const out = [b];
  let step = b.size * 1.65;
  for (let last = b, n = 1; n < most; n++) {
    const next = bits.find(
      (n) =>
        last.y - n.y > last.size * 0.75 &&
        last.y - n.y < step &&
        Math.abs(n.size - b.size) < 0.35 &&
        n.x > b.x - b.size * 3 &&
        shared(n, b) > 0.6,
    );
    if (!next) break;
    const right = Math.max(...out.map((o) => o.x2));
    const row = bits
      .filter((o) => Math.abs(o.y - next.y) < 2 && o.x >= next.x && o.x < right)
      .sort((a, b) => a.x - b.x);
    if (row.some((o, i) => i > 0 && o.x - row[i - 1].x2 > b.size)) break;
    if (n === 1) step = (last.y - next.y) * 1.15;
    out.push(...row);
    last = next;
  }
  return out;
}

/* ── Words ───────────────────────────────────────────────────────────────────────────────────── */

/** Old files set an accent before its letter: "Lo¨ıc", "Ca˘glar". Only the cedilla comes after it: "Franc¸ois". */
const accents: Record<string, string> = {
  "¨": "\u0308",
  "´": "\u0301",
  ˆ: "\u0302",
  "˜": "\u0303",
  ˇ: "\u030c",
  "˘": "\u0306",
  "˚": "\u030a",
  "¯": "\u0304",
  "˙": "\u0307",
  "`": "\u0300",
};
export const mended = (s: string) =>
  s
    .replace(/(\p{L})\s?¸/gu, (_, c) => `${c}\u0327`.normalize("NFC"))
    .replace(/([¨´ˆ˜ˇ˘˚¯˙]|(?<=\p{L})`)\s?(\p{L})/gu, (_, a, c) =>
      (({ ı: "i", ȷ: "j" })[c as string] ?? c).concat(accents[a]).normalize("NFC"),
    )
    .replace(/[ﬀ-ﬆ]/g, (c) => c.normalize("NFKC"));
/** Lines as one text: a word that the line's end has split is whole again, unless the paper writes it with its hyphen elsewhere. */
export function joined(lines: string[], said = ""): string {
  let out = "";
  for (const line of lines) {
    const t = mended(line.replace(/\s+/g, " ").trim());
    const a = /([\p{L}\p{M}]+)[-‐]$/u.exec(out)?.[1];
    const b = /^\p{Ll}[\p{L}\p{M}]*/u.exec(t)?.[0];
    const [x, y] = [`${a}-${b}`.toLowerCase(), `${a}${b}`.toLowerCase()];
    if (a && b) out = said.includes(x) && !said.includes(y) ? out + t : out.slice(0, -1) + t;
    else out += (out && !/[-‐–/]$/.test(out) ? " " : "") + t;
  }
  return out;
}

/* ── One entry ───────────────────────────────────────────────────────────────────────────────── */

const name = "\\p{Lu}[\\p{L}\\p{M}'’.-]*";
/** "Ba, J. L., Kiros, J. R., and Hinton, G. E. " */
const turned = new RegExp(
  `^(?:(?:(?:and|&)\\s+)?(?:(?:van|von|de|den|der|la|le|di|da|el|al)\\s+)*${name}(?:[\\s-]${name}){0,2},\\s(?:\\p{L}\\p{Ll}?\\.[\\s-]?)+(?:,?\\s*(?:Jr|Sr|II|III)\\.)?(?:[,;]\\s*|\\s*(?=(?:and|&)\\s)|(?=\\s|$)))+(?:(?:and\\s+)?(?:et al\\.|others\\.?)\\s*)?`,
  "u",
);
const short = /(?:^|[\s(-])(?:\p{Lu}|vs|St|Jr|Sr|Dr|no|vol|eds?|pp?|cf|e\.g|i\.e|Proc|Conf|Int|Trans)\.$/u;
/** The end of the first sentence. The point after an initial ends one only before words that cannot be a name: "Ruslan R. Improving neural". */
function stop(s: string, from = 0): number {
  for (const m of s.slice(from).matchAll(/[.?!]["”’)]?(?=\s+["“‘(]?[\p{Lu}\d\p{Ll}])/gu)) {
    const end = from + m.index + m[0].length;
    const next = /^\s+["“]?\p{Lu}[\p{L}\d-]*(?::|\s+(?!(?:and|et|de|den|der|van|von|la|le|di|da|dos)\s)\p{Ll})/u;
    if (
      m[0][0] === "." &&
      short.test(s.slice(0, end)) &&
      !(/[\s-]\p{Lu}\.$/u.test(s.slice(0, end)) && next.test(s.slice(end)))
    )
      continue;
    if (/^\s+\p{Ll}/u.test(s.slice(end)) && !/^\s+(arXiv|bioRxiv|preprint|in |url|doi|pages|pp)/i.test(s.slice(end)))
      continue;
    return end;
  }
  return -1;
}
const trim = (s: string) => s.replace(/^[\s,.;:]+|[\s,;:]+$/g, "").replace(/([^.])\.$/, "$1");
const years = /(?<![\d./:-])(?:19|20)\d\d[a-z]?(?![\d/-]|\.\d)/g;
/** What an entry says, taken apart: who, what, where and when. The styles differ, and one that fits none stays whole. */
export function entryOf(said: string): Pick<Entry, "authors" | "title" | "where" | "year" | "arxiv" | "doi" | "url"> {
  const text = said.replace(/\s+/g, " ").trim();
  const all = [...text.matchAll(years)].map((m) => m[0]);
  const arxiv =
    /(?:arxiv[:.\s/]*(?:abs\/|pdf\/)?|\babs\/)((?:\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?\/\d{7}))(?!\d)/i.exec(
      text,
    )?.[1];
  const doi = /\b10\.\d{4,9}\/[^\s"<>]+/.exec(text)?.[0].replace(/[.,;)]+$/, "");
  const url = /\bhttps?:\/\/[^\s"<>]+/.exec(text)?.[0].replace(/[.,;)]+$/, "");
  const out = { year: all.at(-1), arxiv, doi, url };
  const fits = (authors: string, title: string, where: string, year = out.year) => {
    const t = trim(title);
    return t.length > 5 && t.length < 260 && /\p{L}{3}/u.test(t) && authors.length < 1500
      ? { ...out, year, authors: trim(authors) || undefined, title: t, where: trim(where) || undefined }
      : out;
  };
  const quoted = /^(.{0,600}?)[,.:]?\s*[“"]([^”"]{6,})[”"][,.]?\s*(.*)$/.exec(text);
  if (quoted) return fits(quoted[1], quoted[2], quoted[3]);
  /** What is left behind the names: the title, and then the rest. */
  const rest = (authors: string, s: string, when = "") => {
    const end = stop(s);
    const [title, where] = end < 0 ? [s, ""] : [s.slice(0, end), s.slice(end)];
    // "Title, 2001." has its year in the title's own sentence.
    const tail = !where.trim() && /^(.{6,}?),\s+((?:[^,]+,\s+)?(?:19|20)\d\d[a-z]?\.?)$/.exec(title);
    const [t, w] = tail ? [tail[1], tail[2]] : [title, where];
    return fits(
      authors,
      t,
      when && !w.includes(when.slice(0, 4)) ? `${trim(w)}${trim(w) && ", "}${when}` : w,
      when || undefined,
    );
  };
  const list = turned.exec(text)?.[0];
  // "Names. 2018. Title. Where." and "Names (2018). Title. Where."
  const dated = /^(.{3,900}?)[.,]?\s+\(?((?:19|20)\d\d[a-z]?)\)?[.,:]\s+(?=\S)/.exec(text);
  if (dated && (stop(dated[1] + " X") < 0 || (list && list.length >= dated[1].length - 3)))
    return rest(dated[1], text.slice(dated[0].length), dated[2]);
  if (list && list.length > 6) return rest(list, text.slice(list.length));
  const end = stop(text);
  return end < 0 ? out : rest(text.slice(0, end), text.slice(end).trim());
}

/* ── The bibliography ────────────────────────────────────────────────────────────────────────── */

type Row = Bit & { page: number };
/** What stands at the edge of many pages: running heads and page numbers. */
export function furniture(pages: Bit[][]): Set<Bit> {
  const seen = new Map<string, number>();
  const key = (b: Bit) => `${b.text.replace(/[\divxlc]+/g, "#").trim()} ${Math.round(b.y / 3)}`;
  const edges = pages.flatMap((bits) => {
    if (!bits.length) return [];
    const by = [...bits].sort((a, b) => b.y - a.y);
    const near = (e: Bit) => by.filter((b) => Math.abs(b.y - e.y) < 3);
    const rows = [near(by[0]), near(by.at(-1)!)];
    for (const k of new Set(rows.flat().map(key))) seen.set(k, (seen.get(k) ?? 0) + 1);
    return rows.map((row) => ({ row, bits }));
  });
  const again = (b: Bit) => seen.get(key(b))! > 2;
  const number = (b: Bit) => /^\W*\d{1,4}\W*$/.test(b.text);
  // Tables at the top of their pages may begin with the same word. But their next row is close.
  const apart = ({ row, bits }: (typeof edges)[0]) =>
    row.every((b) => again(b) || number(b)) ||
    !bits.some((o) => Math.abs(o.y - row[0].y) > 3 && Math.abs(o.y - row[0].y) < row[0].size * 1.9);
  return new Set(edges.flatMap((e) => e.row.filter((b) => number(b) || (again(b) && apart(e)))));
}
const closing = /^(references(andnotes)?|bibliography|literature(cited)?|workscited|referencesandfurtherreading)$/;
const isBibliography = (t: string) =>
  closing.test(
    t
      .replace(/^(\d+|[A-Z]|[IVX]+)(\.\d+)*\.?\s+(?=\S{4})/, "")
      .replace(/[\s.:]+/g, "")
      .toLowerCase(),
  );
const label = /^\s*(?:\[([^\]\s][^\]]{0,18})\]|(\d{1,3})\.(?=\s))\s*/;

/** The line of a heading, by its words and its height on the page. */
function headed(bits: Bit[] | undefined, h: Heading, down: (page: number, y: number) => number): Bit | undefined {
  const bare = (s: string) =>
    plain(s)
      .toLowerCase()
      .replace(/[^\p{L}\p{N}]/gu, "");
  const top = down(h.page, h.y);
  const off = (b: Bit) => Math.abs(b.y + b.size - top);
  const title = bare(h.title).slice(0, 18);
  return title
    ? bits?.filter((b) => bare(b.text).includes(title) && off(b) < 40).sort((a, b) => off(a) - off(b))[0]
    : undefined;
}

type Shelf = { from: { page: number; y: number }; entries: number[] };
function bibliography(
  pages: Leaf[],
  bits: Bit[][],
  skip: Set<Bit>,
  outline: Heading[],
  down: (page: number, y: number) => number,
  said: string,
): { entries: Entry[]; shelves: Shelf[]; rows: Row[][] } {
  const entries: Entry[] = [];
  const rows: Row[][] = [];
  const shelves: Shelf[] = [];
  const heads = bits.flatMap((l, i) =>
    l
      .filter(
        (b) =>
          b.text.length < 40 &&
          isBibliography(b.text) &&
          !skip.has(b) &&
          !l.some((o) => o !== b && Math.abs(o.y - b.y) < 2 && o.x > b.x && /^[\s.\d]+$/.test(o.text)),
      )
      .map((b) => ({ page: i + 1, b })),
  );
  heads.forEach((head, k) => {
    // Up to the next heading of any kind, or the next bibliography. In two columns, what is lower on the page may come before.
    const index = (b?: Bit) => (b ? bits[head.page - 1].indexOf(b) : -1);
    const next = outline.find(
      (h) =>
        !isBibliography(h.title) &&
        (h.page > head.page || (h.page === head.page && index(headed(bits[h.page - 1], h, down)) > index(head.b))),
    );
    const until = heads[k + 1];
    const all: Row[] = [];
    let size = 0;
    reading: for (let p = head.page; p <= pages.length; p++)
      for (const b of bits[p - 1].slice(p === head.page ? bits[p - 1].indexOf(head.b) + 1 : 0)) {
        if (skip.has(b)) continue;
        if (until && until.page === p && until.b === b) break reading;
        if (next && (p > next.page || (p === next.page && b === headed(bits[p - 1], next, down)))) break reading;
        size ||= b.size;
        if (
          /^((\d+|[A-Z])\.?)?(appendi|supplement)/i.test(b.text.replace(/\s/g, "")) ||
          (b.size > size * 1.12 && b.text.length < 90)
        )
          break reading;
        const last = all.at(-1);
        // "[BMR+20]" stands well apart from the names behind it.
        if (last?.page === p && Math.abs(last.y - b.y) < size * 0.4 && b.x >= last.x2 && b.x - last.x2 < size * 9)
          Object.assign(last, { x2: b.x2, end: b.end, text: `${last.text} ${b.text}` });
        else all.push({ ...b, page: p });
      }
    const kind = label.exec(all[0]?.text ?? "");
    const numbered = kind && /^\d+$/.test(kind[1] ?? kind[2]);
    // How far apart lines of one entry are, for a list that neither counts nor indents.
    const steps = all
      .slice(1)
      .map((r, i) => (all[i].page === r.page ? all[i].y - r.y : 0))
      .filter((d) => d > 0);
    const step = steps.sort((a, b) => a - b)[Math.floor(steps.length * 0.4)] ?? 12;
    const edge = (r: Row) => Math.min(...all.filter((o) => o.page === r.page && shared(o, r) > 0.5).map((o) => o.x));
    const hangs = !kind && all.filter((r) => r.x > edge(r) + 3).length > all.length * 0.25;
    let count = 0;
    let own: Row[] = [];
    const from = entries.length;
    const done = () => {
      if (!own.length) return;
      const [first] = own;
      const whole = joined(
        own.map((r) => r.text),
        said,
      );
      const l = kind && label.exec(whole);
      const text = l ? whole.slice(l[0].length) : whole;
      const links = pages[first.page - 1].links.filter(
        (j) => j.url && own.some((r) => r.page === first.page && hits(j, r)),
      );
      const e = entryOf(text);
      const web = links.map((j) => j.url!);
      entries.push({
        ...(l ? { label: l[1] ?? l[2] } : {}),
        text,
        ...e,
        arxiv:
          e.arxiv ??
          web.map((u) => /arxiv\.org\/(?:abs|pdf)\/([^\s?#]+?)(?:v\d+)?(?:\.pdf)?$/i.exec(u)?.[1]).find(Boolean),
        doi: e.doi ?? web.map((u) => /doi\.org\/(10\..+)$/i.exec(u)?.[1]).find(Boolean),
        url: web.find((u) => !/arxiv\.org|doi\.org/i.test(u)) ?? e.url,
        page: first.page,
        at: first.at,
        end: own.findLast((r) => r.page === first.page)!.end,
      });
      rows.push(own);
      own = [];
    };
    for (const [i, r] of all.entries()) {
      const l = kind && label.exec(r.text);
      const no = l && Number(l[1] ?? l[2]);
      const before = all[i - 1];
      const starts = kind
        ? l && !!l[1] === !!kind[1] && (!numbered || (no! > count && no! <= count + 3))
        : hangs
          ? r.x <= edge(r) + 3
          : !before || before.page !== r.page || before.y < r.y || before.y - r.y > step * 1.3;
      if (starts) {
        done();
        count = no || 0;
      } else if (!own.length || own.length > 24) break;
      own.push(r);
    }
    done();
    // Where the entries neither count nor carry a label, three in a row without a year are no entries any more.
    if (!kind)
      for (let i = from; i < entries.length; i++)
        if (entries.slice(i, i + 3).every((e) => !e.year)) entries.length = rows.length = i;
    // Two or three lines under such a heading are a sentence.
    if (entries.length - from < 2) {
      entries.length = rows.length = from;
    } else
      shelves.push({ from: { page: head.page, y: head.b.y }, entries: entries.slice(from).map((_, i) => from + i) });
  });
  return { entries, shelves, rows };
}

/* ── Figures, formulas, theorems, footnotes ──────────────────────────────────────────────────── */

const no = "(?:[A-Z]{1,2}[.-]?)?\\d+(?:[.-]\\d+)*|[IVXL]+(?![\\p{L}\\d])";
const captioned = new RegExp(
  `^(Figure|Fig\\.?|FIGURE|FIG\\.?|Table|TABLE|Algorithm|ALGORITHM|Listing|LISTING)\\s*(${no})(\\s*[:.|]|\\s+[–—-]\\s|(?=\\s)|$)(.?)`,
  "u",
);
const states =
  "Theorem|Lemma|Proposition|Corollary|Definition|Assumption|Claim|Remark|Example|Conjecture|Fact|Property|Condition|Hypothesis|Observation";
const stated = new RegExp(`^(${states})\\s+(${no})`, "iu");
const kinds: [RegExp, Kind, string][] = [
  [/^fig/i, "figure", "Figure"],
  [/^tab/i, "table", "Table"],
  [/^(alg|list)/i, "algorithm", ""],
];
const cased = (s: string) => s[0].toUpperCase() + s.slice(1).toLowerCase();

type Found = Thing & { no: string; y: number; sure: number; own: Bit[] };
function captions(bits: Bit[], page: number, said: string, size: number, font?: string): Found[] {
  const out: Found[] = [];
  let leaders = 0;
  for (const b of bits) {
    const m = captioned.exec(b.text);
    if (!m) continue;
    const [all, word, n, sep, after] = m;
    const above = bits
      .filter((o) => o !== b && o.y > b.y + 1 && o.y - b.y < b.size * 1.5 && shared(o, b) > 0.3)
      .sort((x, y) => x.y - y.y)[0];
    const runs = b.first.end - b.at;
    const bold = b.first.font !== b.font && runs <= all.length + 2;
    let sure = /[:|]/.test(sep) ? 2 : sep.trim() ? 1 : after ? 0 : 1;
    if (bold || (!after && b.font !== font)) sure += 2;
    if (Math.abs(b.size - size) > size * 0.03) sure++;
    if (!above) sure++;
    // In the middle of a paragraph, the line only happens to begin with it.
    else if (above.font === b.font && Math.abs(above.size - b.size) < 0.2 && above.text.length > 30) sure -= 3;
    if (!sep.trim() && /^\s\p{Ll}/u.test(b.text.slice(all.length - after.length))) sure -= 2;
    if (
      /(\.\s?){4,}|\s\d{1,4}$/.test(b.text) ||
      bits.some((o) => o.x > b.x2 && Math.abs(o.y - b.y) < 2 && /^[\s.]*\d{1,4}$/.test(o.text))
    )
      leaders++;
    if (sure < 2) continue;
    const [, kind, as] = kinds.find(([r]) => r.test(word))!;
    // The number may stand in the margin, and its words beside it.
    const beside =
      b.text.trim() === all.trim() &&
      bits.find((o) => o.x > b.x2 && o.x - b.x2 < b.size * 4 && Math.abs(o.y - b.y) < b.size * 0.5);
    const lines = beside ? [b, ...under(bits, beside)] : under(bits, b);
    out.push({
      kind,
      no: n,
      name: `${as || cased(word)} ${n}`,
      page,
      at: b.at,
      end: Math.max(...lines.map((l) => l.end)),
      // Its number is its name already.
      text: joined(
        lines.map((l) => l.text),
        said,
      )
        .slice(all.length - after.length)
        .replace(/^[\s:.|–—-]+/, ""),
      y: b.y,
      sure,
      own: lines,
    });
  }
  return leaders > 3 && leaders > out.length * 0.6 ? [] : out; // a list of figures
}
function formulas(bits: Bit[], page: number): Found[] {
  const ends = new Map<number, number>();
  for (const b of bits)
    if (b.text.length > 30)
      for (const d of [-1, 0, 1]) ends.set(Math.round(b.x2) + d, (ends.get(Math.round(b.x2) + d) ?? 0) + 1);
  return bits.flatMap((b) => {
    const m = /^\(((?:[A-Z]\.?)?\d+(?:\.\d+)*[a-z]?)\)$/.exec(b.text.trim());
    // At the right edge of a column, with a formula and not a sentence before it.
    if (!m || ![...ends].some(([x, n]) => n > 4 && Math.abs(x - b.x2) < 4)) return [];
    const beside = bits.some((o) => o !== b && o.x2 < b.x && b.x - o.x2 < 460 && Math.abs(o.y - b.y) < b.size * 2.6);
    return beside
      ? [
          {
            kind: "formula" as const,
            no: m[1],
            name: `Equation ${m[1]}`,
            page,
            at: b.at,
            end: b.end,
            y: b.y,
            sure: 3,
            own: [b],
          },
        ]
      : [];
  });
}
function statements(bits: Bit[], page: number, font?: string): Found[] {
  return bits.flatMap((b, i) => {
    const m = stated.exec(b.text);
    if (!m || b.first.font === font) return [];
    // As far as its own type goes; one in the type of the body, to the end of its paragraph.
    const own = usual(
      [b, ...(bits[i + 1] ? [bits[i + 1]] : [])].filter((x) => x.font !== b.first.font),
      (x) => x.font,
    );
    const lines = [b];
    for (const n of bits.slice(i + 1)) {
      const last = lines.at(-1)!;
      const gap = last.y - n.y;
      if (gap > b.size * 4.5 || gap < -b.size * 2 || lines.length > 22 || n.x > b.x2 + 200) break;
      if (n.size > b.size * 1.12 && /\p{L}{4}/u.test(n.text)) break;
      if (/^(Proof|Remark|Theorem|Lemma|Proposition|Corollary|Definition|Example)\b/.test(n.text)) break;
      const words = /\p{L}{3}.*\p{L}{3}/u.test(n.text);
      const item = /^(\(?([ivx]+|\d{1,2}|[a-z])[.)]|[•▪–])\s/.test(n.text);
      const inward = n.x > b.x + b.size * 0.8 && last.x < b.x + b.size * 0.8;
      if (words && (own && own !== font ? n.font === font : !item && (gap > b.size * 1.55 || inward))) break;
      lines.push(n);
    }
    while (lines.length > 1 && lines.at(-1)!.y > lines.at(-2)!.y + 3) lines.pop();
    return [
      {
        kind: "statement" as const,
        no: m[2],
        name: `${cased(m[1])} ${m[2]}`,
        page,
        at: b.at,
        end: lines.at(-1)!.end,
        y: b.y,
        sure: 3,
        own: lines,
      },
    ];
  });
}
/** A small raised number behind a word, and the small lines at the foot of the page that begin with it. */
function footnotes(leaf: Leaf, bits: Bit[], page: number, size: number): { note: Found; at: number; end: number }[] {
  const low = bits.filter(
    (b) =>
      b.size < size * 0.95 &&
      b.first.size < b.size * 0.85 &&
      /^\d{1,2}$/.test(leaf.text.slice(b.first.at, b.first.end).trim()),
  );
  return low.flatMap((b) => {
    const n = leaf.text.slice(b.first.at, b.first.end).trim();
    if (low.filter((o) => leaf.text.slice(o.first.at, o.first.end).trim() === n).length > 1) return [];
    const marks = leaf.lines.flatMap((l) =>
      l.spans.filter((s, i) => {
        const before = l.spans.slice(0, i).findLast((b) => leaf.text.slice(b.at, b.end).trim());
        const words = leaf.text.slice(l.at, s.at);
        return (
          s !== b.first &&
          leaf.text.slice(s.at, s.end).trim() === n &&
          before &&
          s.size < before.size * 0.8 &&
          s.y > before.y + before.size * 0.2 &&
          s.y > b.y + size &&
          /[\p{L}.,;:)”"’]\s*$/u.test(words) &&
          !/(?:^|\s)\p{L}\s*$/u.test(words)
        );
      }),
    );
    if (marks.length !== 1) return [];
    const all = under(bits, b, 12);
    // Up to the next one, which begins with a small number too.
    const next = all.findIndex((x, i) => i > 0 && low.includes(x));
    const lines = next < 0 ? all : all.slice(0, next);
    const text = joined(
      lines.map((l) => l.text),
      "",
    ).replace(/^\d+\s*/, "");
    const note = {
      kind: "note" as const,
      no: n,
      name: `Footnote ${n}`,
      page,
      at: b.at,
      end: lines.at(-1)!.end,
      text,
      y: b.y,
      sure: 3,
      own: lines,
    };
    return [{ note, at: marks[0].at, end: marks[0].end }];
  });
}

/* ── Who points where ────────────────────────────────────────────────────────────────────────── */

const wide = (c: string) =>
  /[mwMW@—]/.test(c) ? 0.85 : /[\][(){}iljtfrI.,;:'|!\- ]/.test(c) ? 0.32 : /[A-Z]/.test(c) ? 0.68 : 0.5;
/** Where a letter stands, near enough to tell which link lies over it. */
function spotOf(leaf: Leaf, at: number): { x: number; y: number } | null {
  for (const l of leaf.lines) {
    if (at < l.at || at >= l.end) continue;
    const s = l.spans.find((s) => at >= s.at && at < s.end);
    if (!s) return null;
    const w = [...leaf.text.slice(s.at, s.end)].map(wide);
    const sum = (n: number) => w.slice(0, n).reduce((a, b) => a + b, 0);
    return { x: s.x + (s.w * (sum(at - s.at) + w[at - s.at] / 2)) / sum(w.length), y: s.y + s.size * 0.3 };
  }
  return null;
}
const hits = (j: Jump, b: { x: number; x2: number; y: number; size: number }) =>
  j.box[2] > b.x && j.box[0] < b.x2 && j.box[3] > b.y && j.box[1] < b.y + b.size * 0.8;
const covers = (j: Jump, p: { x: number; y: number }, by = 3) =>
  p.x > j.box[0] - by && p.x < j.box[2] + by && p.y > j.box[1] - 1 && p.y < j.box[3] + 1;

const gap = "[\\s\\u00a0]*";
const lists = `(?:${no}|[A-Z](?:\\.\\d+)*(?![\\p{L}\\d]))(?:${gap}\\(?[a-z]\\)?(?![\\p{L}\\d]))?`;
/** A word that the end of a line may have split: "Algo-⏎rithm". */
const split = (w: string) => [...w].join("(?:-\\n)?");
const counts = new RegExp(no, "gu");
/** A section may be a letter alone: Appendix C. */
const marks = new RegExp(`${no}|(?<![\\p{L}\\d])[A-Z](?:\\.\\d+)*(?![\\p{L}\\d])`, "gu");
const speaks = new RegExp(
  `(?<![\\p{L}\\d])(${["figure", "table", "algorithm", "equation", "section", "chapter"].map((w) => `${split(w)}s?`).join("|")}|${split("append")}(?:${split("ix")}|${split("ices")})|(?:${states.split("|").map(split).join("|")})s?|Figs?\\.?|Tab\\.?|Alg\\.?|Listings?|Eqn?s?\\.?|Secs?\\.?|§§?|App\\.?|Chap\\.?|Ch\\.?|Thm\\.?|Lem\\.?|Prop\\.?|Cor\\.?|Def\\.?)${gap}(\\(?${lists}\\)?(?:${gap}(?:,|and|&|to|or|[–-]|,${gap}and)${gap}\\(?${lists}\\)?)*)`,
  "giu",
);
const cut: Record<string, string> = {
  thm: "theorem",
  lem: "lemma",
  prop: "proposition",
  cor: "corollary",
  def: "definition",
};
const family = (w: string): Kind | string => {
  const s = w.toLowerCase().replace(/-\n/g, "").replace(/\.$/, "");
  return s.startsWith("fig")
    ? "figure"
    : s.startsWith("tab")
      ? "table"
      : /^(alg|listing)/.test(s)
        ? "algorithm"
        : s.startsWith("eq")
          ? "formula"
          : /^(sec|§|app|ch)/.test(s)
            ? "section"
            : (cut[s] ?? s.replace(/ies$/, "y").replace(/s$/, ""));
};

/** Reads a paper. `outline` is what the reader shows as its contents, and `down` turns a height in it back into points. */
export function readPaper(pages: Leaf[], outline: Heading[], down: (page: number, y: number) => number): Paper {
  const bits = pages.map((p) => bitsOf(p.lines, p.text));
  const skip = furniture(bits);
  const said = pages
    .map((p) => p.text)
    .join("\n")
    .toLowerCase();
  const flat = bits.flat();
  const size = usual(flat, (b) => tenth(b.size)) ?? 10;
  const font = usual(
    flat.filter((b) => tenth(b.size) === size),
    (b) => b.font,
  );
  const { entries, shelves, rows } = bibliography(pages, bits, skip, outline, down, said);
  const listed = (page: number, at: number) =>
    rows.some((l) => l.some((r) => r.page === page && at >= r.at && at < r.end));

  const found: Found[] = [];
  const notes: { note: Found; at: number; end: number }[][] = [];
  const pagesOf = layouts(
    bits.map((l, i) => l.filter((b) => !skip.has(b) && !listed(i + 1, b.at))),
    size,
  );
  let columns: Column[] = [];
  pages.forEach((leaf, i) => {
    const page = i + 1;
    const own = bits[i].filter((b) => !skip.has(b) && !listed(page, b.at));
    // A font has another name on every page, so what is usual is asked of the page.
    const here =
      usual(
        own.filter((b) => Math.abs(b.size - size) < 0.4),
        (b) => b.font,
      ) ?? font;
    const titled = captions(own, page, said, size, here);
    const counted = formulas(own, page);
    const proven = statements(own, page, here);
    const small = footnotes(leaf, own, page, size);
    found.push(...titled, ...counted, ...proven);
    notes.push(small);
    // Where they lie. A column that is all figure is where it was on the page before, and a page that is one has none.
    const cols = pagesOf[i];
    const known = cols.every((c) => columns.some((o) => Math.abs(o[0] - c[0]) < 4));
    if (!cols.length) columns = [[leaf.view[0] + 24, leaf.view[2] - 24]];
    else if (!known || cols.length > columns.length) columns = cols;
    if (!titled.length && !counted.length && !proven.length) return;
    const names = new Set(titled.flatMap((f) => f.own));
    const text = paragraphs(
      own.filter((b) => !names.has(b)),
      columns,
      size,
      here,
    );
    const across = (f: Found) => {
      const [x0, , x1] = boxOf([f.own[0]]);
      return columns.find(([l, r]) => x0 > l - 8 && x1 < r + 8) ?? [x0, x1];
    };
    /** From one edge of the column to the other, and on where a formula sticks out. */
    const whole = ([l, r]: Column, low: number, top: number): Box => {
      const on = own.filter((b) => b.y > low && b.y < top && b.x < r && b.x > l - 4);
      return [Math.min(l, ...on.map((b) => b.x)), low, Math.max(r, ...on.map((b) => b.x2)), top];
    };
    const last = own.findLast((b) => !small.some((n) => n.note.own.includes(b)) && b.size > size * 0.9);
    for (const f of proven) {
      if (f.own.includes(last!)) f.ends = true;
      const [, low, , top] = boxOf(f.own);
      f.box = whole(across(f), low, top);
    }
    for (const f of counted) {
      const [l, r] = across(f);
      // With the two lines over it and under it.
      const near = text.filter((b) => b.x < r && b.x2 > l && Math.abs(b.y - f.y) < 90).sort((a, b) => a.y - b.y);
      const over = near.filter((b) => b.y > f.y + size).slice(0, 2);
      const under = near.filter((b) => b.y < f.y - size).slice(-2);
      const [, low, , top] = boxOf([...f.own, ...over, ...under]);
      f.box = whole([l, r], low - (under.length ? 0 : size), top + (over.length ? 0 : size));
    }
    if (!titled.length) return;
    const walls = [
      ...text,
      ...bits[i].filter((b) => skip.has(b) || listed(page, b.at)),
      ...outline.flatMap((h) => (h.page === page && headed(own, h, down)) || []),
      ...counted.flatMap((f) => f.own),
      ...small.flatMap((n) => n.note.own),
    ];
    for (const f of titled) {
      const ruled = f.kind === "algorithm";
      const others = titled.filter((o) => o !== f).map((o) => o.own);
      f.room = roomOf(f.own, others, ruled ? walls.slice(text.length) : walls, own, columns, leaf.view);
      if (ruled) f.room.ruled = true;
    }
  });
  const things: Thing[] = [];
  const index = new Map<Found, number>();
  const put = (f: Found) => {
    let i = index.get(f);
    if (i === undefined) {
      i = things.length;
      index.set(f, i);
      const { no: _, y: __, sure: ___, own: ____, ...thing } = f;
      things.push(thing);
    }
    return i;
  };
  const sections = new Map<Heading | Bit, Found | null>();
  /** The first sentences under a heading. */
  const opening = (page: number, b: Bit) => {
    const on = bits[page - 1];
    const rows = on
      .slice(on.indexOf(b) + 1)
      .filter((o) => !skip.has(o) && Math.abs(o.size - size) < 0.4 && Math.abs(o.y - b.y) > 2);
    const lines: string[] = [];
    for (const o of rows)
      if (lines.join(" ").length < 420 && !captioned.test(o.text)) lines.push(o.text);
      else break;
    const all = joined(lines, said);
    if (all.length < 420 && /[.?!:]$/.test(all)) return all;
    // Up to the last sentence that is whole.
    const end = all.slice(0, 420).search(/[.?!](?=\s)(?!.*[.?!]\s)/u);
    return end > 90 ? all.slice(0, end + 1) : all.slice(0, 400).replace(/\s\S*$/, "…") || undefined;
  };
  const sectionOf = (h: Heading) => {
    let f = sections.get(h);
    if (f === undefined) {
      const b = headed(bits[h.page - 1], h, down);
      f = b
        ? {
            kind: "section",
            no: h.no ?? "",
            name: `${h.no ? h.no + " " : ""}${h.title}`,
            text: opening(h.page, b),
            page: h.page,
            at: b.at,
            end: b.end,
            y: b.y,
            sure: 3,
            own: [b],
          }
        : null;
      sections.set(h, f);
    }
    return f;
  };
  /** "Appendix C": counted by a letter alone, which the contents keep in the title, or do not have and only the link knows. */
  const section = (n: string, link?: Jump) => {
    const h = findSection(outline, n);
    if (h?.no || !/^[A-Z]$/.test(n)) return h && sectionOf(h);
    const starts = new RegExp(`^(?:Appendix\\s+)?${n}[.:]?(?:\\s+\\p{Lu}|$)`, "u");
    const listed = outline.filter((h) => !h.no && h.page >= (shelves[0]?.from.page ?? 1) && starts.test(h.title));
    if (listed.length === 1) return sectionOf(listed[0]);
    const to = link?.to;
    const row = to && bits[to.page - 1]?.filter((b) => to.y !== null && Math.abs(b.y + b.size - to.y) < 30);
    const b = row?.find((b) => starts.test(b.text));
    if (!b) return;
    const said = sections.get(b);
    if (said) return said;
    const line = row!.filter((o) => Math.abs(o.y - b.y) < 2 && o.x >= b.x && o.x - b.x < 300);
    const { at, y } = b;
    const f: Found = {
      kind: "section",
      no: n,
      name: "",
      page: to!.page,
      at,
      end: line.at(-1)!.end,
      y,
      sure: 3,
      own: line,
    };
    f.name = line.map((o) => o.text.trim()).join(" ");
    f.text = opening(f.page, line.at(-1)!);
    sections.set(b, f);
    return f;
  };
  /** The one with this number. Where a file counts twice, only its own link can tell. */
  const thing = (kind: string, n: string, link?: Jump) => {
    const same = (a: string, b: string) => a.replace(/-/g, ".").toLowerCase() === b.replace(/-/g, ".").toLowerCase();
    const all = found.filter(
      (f) => same(f.no, n) && (f.kind === "statement" ? f.name.toLowerCase().startsWith(kind) : f.kind === kind),
    );
    const best = Math.max(...all.map((f) => f.sure));
    const good = all.filter((f) => f.sure === best);
    if (good.length === 1) return good[0];
    // A paper may say "Table 3" of what its file knows, and links, as Figure 3.
    const on =
      link?.to && (good.length ? good : found.filter((f) => same(f.no, n))).filter((f) => f.page === link.to!.page);
    return on?.length === 1 ? on[0] : undefined;
  };
  const entryAt = (to: Jump["to"]) => {
    if (!to || to.y === null) return -1;
    let best = -1;
    let least = 16;
    rows.forEach(([r], i) => {
      const d = Math.abs(r.y + r.size - to.y!) + (to.x !== null && (to.x > r.x2 || to.x < r.x - 60) ? 99 : 0);
      if (r.page === to.page && d < least) {
        least = d;
        best = i;
      }
    });
    return best;
  };
  /** The entries that a place in the text can mean: the bibliography of its own chapter, or the one there is. */
  const shelfOf = (page: number) =>
    (shelves.length < 2 ? shelves[0] : (shelves.find((s) => s.from.page >= page) ?? shelves.at(-1)))?.entries ?? [];
  const isCite = (j: Jump) => /^cite[.:]/i.test(j.name ?? "") || (!!j.to && !j.name && entryAt(j.to) >= 0);
  const linked = pages.reduce((n, p) => n + p.links.filter(isCite).length, 0) > 4;
  const authorless = entries.filter((e) => e.label).length < entries.length / 2;
  const keys = entries.map((e) => {
    const t = plain(e.text).toLowerCase();
    return { first: t.slice(0, Math.max(0, t.search(/,| and |\(|\d/))) || t.slice(0, 40), names: t.slice(0, 400) };
  });

  /** Whether these words can stand for this entry: its number, or its names and its year. */
  const means = (e: number, says: string) => {
    const { label, text, year } = entries[e];
    if (label) return label === says;
    const parts =
      plain(mended(says))
        .toLowerCase()
        .match(/\p{L}{3,}|\d+[a-z]?/gu) ?? [];
    const all = `${plain(text).toLowerCase()} ${year}`;
    return parts.length > 0 && parts.every((w) => all.includes(w));
  };

  const points: Record<number, Point[]> = {};
  pages.forEach((leaf, i) => {
    const page = i + 1;
    const out: Point[] = [];
    const { text } = leaf;
    const free = (at: number, end: number) => !out.some((p) => p.at < end && p.end > at);
    const linkAt = (at: number) => {
      const p = spotOf(leaf, at);
      return p ? leaf.links.find((j) => covers(j, p)) : undefined;
    };
    const add = (p: Point, f?: Found) => {
      if (free(p.at, p.end) && !listed(page, p.at)) out.push(f ? { ...p, thing: put(f) } : p);
    };
    const shelf = shelfOf(page);
    const labels = new Map(shelf.filter((e) => entries[e].label).map((e) => [entries[e].label!.replace(/\s/g, ""), e]));

    // [13], [3, 17, 21], [5–8], [BMR+20], [13, Theorem 2]
    if (labels.size)
      for (const m of text.matchAll(/\[([^[\]]{1,120})\]/g)) {
        const cites: number[] = [];
        let good = true;
        for (const part of m[1].split(/[,;]/).map((s) => s.replace(/\s+/g, ""))) {
          const [, a, b] = /^(\d+)[–—-](\d+)$/.exec(part) ?? [];
          const one = labels.get(part);
          if (one !== undefined) cites.push(one);
          else if (a && +b > +a && +b - +a < 30 && labels.has(a) && labels.has(b)) {
            for (let n = +a; n <= +b; n++) if (labels.has(`${n}`)) cites.push(labels.get(`${n}`)!);
          } else if (
            !cites.length ||
            !/^(p|pp|sec|section|thm|theorem|lemma|ch|chapter|app|§|prop|eq|fig|tab|def)/i.test(part)
          )
            good = false;
        }
        const at = m.index;
        const end = at + m[0].length;
        // An index or an interval looks the same: x[1], [1, 2]. Where the file links its citations, a link has to be there.
        const near = text.slice(Math.max(0, at - 2), at);
        const sure = linked
          ? [...m[1].matchAll(/\d+|\p{L}+/gu)].some((x) => {
              const j = linkAt(at + 1 + x.index);
              return j && isCite(j);
            })
          : !/[\p{L}\d∈=×(]$/u.test(near) && !/[∈=×]\s$/.test(near);
        if (good && cites.length && sure) add({ at, end, cites });
      }
    // Vaswani et al. (2017), (Howard and Ruder, 2018; Radford, 2018, 2019)
    if (authorless && entries.length)
      for (const m of text.matchAll(
        /((?<!\p{L})(?:(?:van|von|de|den|der|la|le|di|da)\s)*\p{Lu}[\p{L}\p{M}'’¨´ˆ˜ˇ-]*(?:-\n\p{L}+)?)(?:\s*(?:et\s+al\.?|(?:and|&)\s+(\p{Lu}[\p{L}\p{M}'’¨´ˆ˜ˇ-]*(?:-\n\p{L}+)?)))?,?\s*[([]?((?:19|20)\d\d[a-z]?)((?:\s*,\s*(?:(?:19|20)\d\d)?[a-z]?(?![\p{L}\d]))*)/gu,
      )) {
        const whole = (s: string) => plain(mended(s.replace(/\s+/g, " "))).toLowerCase();
        const who = [whole(m[1].replace(/-\n/, "")), whole(m[1].replace(/-\n/, "-"))];
        const and = m[2] && whole(m[2].replace(/-\n/, ""));
        const has = (s: string, w: string) =>
          new RegExp(`(?<![\\p{L}])${w.replace(/[^\p{L}\s'’-]/gu, ".?")}(?![\\p{L}])`, "u").test(s);
        const at = m.index;
        let year = "";
        for (const y of (m[3] + m[4]).matchAll(/((?:19|20)\d\d)?([a-z])?/g)) {
          if (!y[0]) continue;
          year = y[1] ?? year;
          const when = year + (y[2] ?? "");
          const where = at + m[0].indexOf(m[3]) + y.index;
          const link = linkAt(where) ?? linkAt(at + 1);
          const byLink = link && isCite(link) ? entryAt(link.to) : -1;
          const fit = shelf.filter(
            (e) =>
              entries[e].year &&
              (y[2] ? entries[e].year === when : entries[e].year!.startsWith(when)) &&
              who.some((w) => has(keys[e].first, w)) &&
              (!and || has(keys[e].names, and)),
          );
          // Many a file's links lead to the entry before or after the one that they mean. So the name decides, and a link only
          // between two that fit.
          const e = fit.length === 1 && (!linked || link) ? fit[0] : fit.includes(byLink) ? byLink : -1;
          if (e < 0) continue;
          const first = out.every((p) => p.at !== at) && y.index === 0;
          const end = where + y[0].length;
          const shut = first && text[end] === ")" && text.slice(at, end).includes("(") ? 1 : 0;
          add({ at: first ? at : where, end: end + shut, cites: [e] });
        }
      }
    for (const { note, at, end } of notes[i]) add({ at, end }, note);
    // Figure 2, Figs. 3 and 4, Eq. (1), Section 3.2, §4, Theorem 1
    for (const m of text.matchAll(speaks)) {
      const kind = family(m[1]);
      const from = m.index + m[0].length - m[2].length;
      const find = (n: string, at: number) => {
        if (kind !== "section") return thing(kind, n, linkAt(at));
        const f = section(n, linkAt(at));
        return f && (f.page !== page || Math.abs(f.y - (spotOf(leaf, at)?.y ?? 0)) > 24) ? f : undefined;
      };
      const letters = /^(app|sec|§)/i.test(m[1]);
      const nos = [...m[2].matchAll(letters ? marks : counts)].flatMap((n) => {
        // "2-1" may be one figure of a book, or two sections and all between them.
        const at = from + n.index;
        const cut = n[0].indexOf("-");
        return cut > 0 && !find(n[0], at)
          ? [
              { n: n[0].slice(0, cut), at },
              { n: n[0].slice(cut + 1), at: at + cut + 1 },
            ]
          : [{ n: n[0], at }];
      });
      nos.forEach(({ n, at }, k) => {
        const f = find(n, at);
        // Its own caption does not point to it.
        if (
          !f ||
          (f.page === page && f.at <= m.index && f.end > m.index && f.kind !== "statement") ||
          (f.page === page && f.at === m.index)
        )
          return;
        const open = text[at + n.length] === ")" && text[at - 1] === "(" ? 1 : 0;
        const part = /^[\s\u00a0]*\(?[a-z]\)?(?![\p{L}\d])/u.exec(text.slice(at + n.length))?.[0] ?? "";
        const tail = kind === "formula" || !/^\(|^[a-z]/.test(part) ? "" : part;
        add({ at: k ? at - open : m.index, end: at + n.length + (open || tail.length) }, f);
      });
    }
    // What is left are links whose words say little: "(4)", a raised number.
    for (const j of leaf.links) {
      if (!j.to) continue;
      const cite = isCite(j);
      const e = cite ? entryAt(j.to) : -1;
      const f =
        !cite && /^(equation|AMS|align)/i.test(j.name ?? "") && j.to.y !== null
          ? found
              .filter((f) => f.kind === "formula" && f.page === j.to!.page && Math.abs(f.y - j.to!.y!) < 60)
              .sort((a, b) => Math.abs(a.y - j.to!.y!) - Math.abs(b.y - j.to!.y!))[0]
          : undefined;
      const near = (g?: Found | null) =>
        g && g.page === j.to!.page && (j.to!.y === null || Math.abs(g.y - j.to!.y) < 60) ? g : undefined;
      const l = leaf.lines.filter((l) => l.spans.some((s) => hits(j, { x: s.x, x2: s.x + s.w, y: s.y, size: s.size })));
      const words = l.flatMap((l) =>
        [...text.slice(l.at, l.end).matchAll(/\([\w.]+\)|[\p{L}\d+’'.]+/gu)].map((w) => ({
          at: l.at + w.index,
          end: l.at + w.index + w[0].length,
        })),
      );
      const own = words.filter((w) => {
        const p = spotOf(leaf, (w.at + w.end) >> 1);
        return p && covers(j, p, 1);
      });
      if (!own.length) continue;
      const p = { at: own[0].at, end: own.at(-1)!.end };
      const says = text.slice(p.at, p.end).replace(/[().]+$|^\(/g, "");
      // "As described in 2.2" says a section only because the link leads there.
      const h = !cite && !f && /^([A-Z]|\d+)(\.\d+)*$/.test(says) ? section(says, j) : undefined;
      const to = f ? (says === f.no ? f : undefined) : near(h);
      if (to) add(p, to);
      else if (e >= 0 && means(e, says)) add({ ...p, cites: [e] });
    }
    if (out.length) points[page] = out.sort((a, b) => a.at - b.at);
  });
  // Figures that no sentence names are kept: they can be held in view as well. Of formulas and theorems, only what is spoken of.
  for (const f of found) if (/^(figure|table|algorithm)$/.test(f.kind) && thing(f.kind, f.no) === f) put(f);
  return { entries, things, points };
}

/** The sentence around some words. */
export function sentenceAt(text: string, at: number, end: number): [number, number] {
  const ends = /[.?!]["”’)\]]*(?=\s+["“‘([]?[\p{Lu}\d•])|\n(?=\s*[•▪–]\s)/gu;
  let a = 0;
  for (const m of text.matchAll(ends)) {
    const stop = m.index + m[0].length;
    if (
      m[0][0] === "." &&
      (short.test(text.slice(Math.max(0, m.index - 12), stop)) ||
        /\b(Figs?|Eqn?s?|Secs?|Tabs?|Refs?|Thm|App|Alg|Ch)\.$/.test(text.slice(Math.max(0, m.index - 8), m.index + 1)))
    )
      continue;
    if (stop <= at) a = stop;
    else if (stop >= end) return [a + /^\s*/.exec(text.slice(a))![0].length, stop];
  }
  return [a + /^\s*/.exec(text.slice(a))![0].length, text.length];
}
