// A page as the lines that somebody reads in it: headings, rows of tables, items of lists, with their links. The course in it is
// found from these (course.ts). It reads a page as the server fetches it, and the short form of one that is open (`page` in
// helper/study.js), and forgives what a browser forgives.

/** `text` is empty for a link that is a picture without a name. */
export type Link = { text: string; url: string };
/** What stands in a line, in order. "\n" is where a new line begins inside it. */
export type Bit = string | Link;
/** `again`: it reaches down from a row above. `wide`: over how many columns it goes. */
export type Cell = { bits: Bit[]; again?: true; wide?: number };
/** `nav`: it stands in a menu, at the side or at the foot of the page. */
export type Line = { nav?: true } & (
  | { as: "head"; /** 1 to 6, as in h1 to h6. */ size: number; bits: Bit[] }
  | { as: "item"; /** 1 for an item of a list, 2 for one of a list inside it. */ deep: number; bits: Bit[] }
  | {
      as: "row";
      /** Which of the page's tables. */ table: number;
      cells: Cell[];
      /** It names the columns. */ head?: true;
    }
  | { as: "text"; bits: Bit[] }
);
export type Outline = { url: string; title: string; lines: Line[] };

/* ── From letters to a tree ──────────────────────────────────────────────── */

type Node = { name: string; is: Record<string, string>; kids: (Node | string)[] };
const alone = /^(area|base|br|col|embed|hr|img|input|link|meta|param|source|track|wbr)$/;
/** What is in them is no text of the page. */
const mute = /^(script|style|noscript|template|svg|select|textarea|object|video|audio|canvas|math)$/;
/** Where only the end tag ends it, whatever looks like a tag before. */
const raw = /^(script|style|textarea|iframe|title|noscript)$/;
const names: Record<string, string> = {
  amp: "&",
  lt: "<",
  gt: ">",
  quot: '"',
  apos: "'",
  nbsp: " ",
  ndash: "–",
  mdash: "—",
  middot: "·",
  para: "¶",
  bull: "•",
  hellip: "…",
  rsquo: "’",
  lsquo: "‘",
  ldquo: "“",
  rdquo: "”",
  rarr: "→",
  times: "×",
};
const said = (s: string) =>
  s.includes("&")
    ? s.replace(/&(?:#(\d{1,7})|#x([\da-f]{1,6})|(\w{2,8}));/gi, (all, d, x, n) =>
        d || x
          ? String.fromCodePoint(Math.min(0x10ffff, d ? Number(d) : parseInt(x, 16)) || 0xfffd)
          : (names[n.toLowerCase()] ?? all),
      )
    : s;
/** An end tag that nobody wrote: what a new one of these closes, and what it does not look beyond. */
const closes: Record<string, [RegExp, RegExp]> = {
  li: [/^li$/, /^(ul|ol|menu)$/],
  dt: [/^d[td]$/, /^dl$/],
  dd: [/^d[td]$/, /^dl$/],
  tr: [/^tr$/, /^table$/],
  td: [/^t[dh]$/, /^(tr|table)$/],
  th: [/^t[dh]$/, /^(tr|table)$/],
  tbody: [/^t(head|body|foot)$/, /^table$/],
  tfoot: [/^t(head|body|foot)$/, /^table$/],
  a: [/^a$/, /^(table|td|th|li)$/],
};
const block =
  /^(address|article|aside|blockquote|center|details|dialog|div|dl|dt|dd|fieldset|figure|figcaption|footer|form|h[1-6]|header|hr|li|main|menu|nav|ol|p|pre|section|summary|table|tbody|thead|tfoot|tr|td|th|ul)$/;

/** Reads tag after tag, and never goes over the same letters again and again, however broken they are. */
export function tree(html: string): Node {
  const top: Node = { name: "", is: {}, kids: [] };
  const open = [top];
  /** Closes the nearest of these, with all that is still open in it. */
  const shut = (which: RegExp, stop: RegExp) => {
    for (let i = open.length - 1; i > 0; i--) {
      if (which.test(open[i].name)) return void (open.length = i);
      if (stop.test(open[i].name)) return;
    }
  };
  // Where the last quote of each kind is. Behind it nobody looks for another.
  const last: Record<string, number> = { '"': html.lastIndexOf('"'), "'": html.lastIndexOf("'") };
  for (let i = 0; i < html.length;) {
    const kids = open[open.length - 1].kids;
    const lt = html.indexOf("<", i);
    if (lt !== i) kids.push(said(html.slice(i, lt < 0 ? undefined : lt)));
    if (lt < 0) break;
    if (html.startsWith("<!--", lt)) {
      const end = html.indexOf("-->", lt + 4);
      if (end < 0) break;
      i = end + 3;
      continue;
    }
    const ends = html[lt + 1] === "/";
    let j = lt + (ends ? 2 : 1);
    if (!/[a-z!?]/i.test(html[j] ?? "")) {
      kids.push("<");
      i = lt + 1;
      continue;
    }
    const from = j;
    while (/[\w:-]/.test(html[j] ?? "")) j++;
    const name = html.slice(from, j).toLowerCase();
    const is: Record<string, string> = {};
    while (j < html.length && html[j] !== ">") {
      if (/[\s/]/.test(html[j])) {
        j++;
        continue;
      }
      const a = j++;
      while (j < html.length && !/[\s=>/]/.test(html[j])) j++;
      const key = html.slice(a, j).toLowerCase();
      while (/\s/.test(html[j] ?? "")) j++;
      if (html[j] !== "=") {
        is[key] ??= "";
        continue;
      }
      j++;
      while (/\s/.test(html[j] ?? "")) j++;
      const quote = html[j];
      const quoted = last[quote] > j;
      const b = quoted ? j + 1 : j;
      if (quoted) j = html.indexOf(quote, b);
      else while (j < html.length && !/[\s>]/.test(html[j])) j++;
      is[key] ??= said(html.slice(b, j));
      if (quoted) j++;
    }
    i = j + 1;
    if (!name) continue;
    if (ends) {
      // One too many in a cell ends nothing outside of it.
      shut(new RegExp(`^${name}$`), /^t(able|body|head|foot|r|d|h)$/.test(name) ? /^table$/ : /^(table|t[dh])$/);
      continue;
    }
    if (closes[name]) shut(...closes[name]);
    if (block.test(name)) shut(/^p$/, /^(div|td|th|li|section|article|main|body)$/);
    const n: Node = { name, is, kids: [] };
    open[open.length - 1].kids.push(n);
    if (raw.test(name)) {
      const end = seek(html, "</" + name, i);
      if (name === "title" && end > i) n.kids.push(said(html.slice(i, end)));
      const gt = end < 0 ? -1 : html.indexOf(">", end);
      if (gt < 0) break;
      i = gt + 1;
    } else if (!alone.test(name) && open.length < 300) open.push(n);
  }
  return top;
}
/** Where an end tag begins, in small letters or large. */
function seek(html: string, tag: string, from: number) {
  for (let i = html.indexOf("</", from); i >= 0; i = html.indexOf("</", i + 2))
    if (html.slice(i, i + tag.length).toLowerCase() === tag) return i;
  return -1;
}

/* ── From the tree to lines ──────────────────────────────────────────────── */

const heads = /^h[1-6]$/;
const lists = /^(ul|ol|menu|dl)$/;
const classes = (n: Node) => `${n.is.class ?? ""} ${n.is.id ?? ""}`;
/** Folded away until somebody opens it, which is no reason to leave it out. */
const folds = /(^|[\s_-])(collapse|collapsible|accordion|panel|tab|tabs|toggle|expand\w*)([\s_-]|$)/i;
const hidden = (n: Node) =>
  ("hidden" in n.is && n.is.hidden !== "until-found") ||
  // Hidden from those who listen: mostly an icon, but in the contents of a book its numbers.
  (n.is["aria-hidden"] === "true" && !/^[\d.]+$/.test(n.kids.join(""))) ||
  (/display\s*:\s*none|visibility\s*:\s*hidden/i.test(n.is.style ?? "") && !folds.test(classes(n))) ||
  /(^|\s)(sr-only|visually-hidden|screen-reader-text|headerlink|anchor-link|anchorjs-link|header-anchor)(\s|$)/.test(
    n.is.class ?? "",
  );
/** What a course has taken back. */
const struck = (n: Node) => /^(s|del|strike)$/.test(n.name) || /line-through/i.test(n.is.style ?? "");
const skip = (n: Node) => mute.test(n.name) || hidden(n) || struck(n);
const nodes = (n: Node) => n.kids.filter((k): k is Node => typeof k !== "string");
const seen = (n: Node) => nodes(n).filter((k) => !skip(k));
const has = (n: Node, what: (n: Node) => boolean): boolean => seen(n).some((k) => what(k) || has(k, what));
const main = (n: Node) => n.name === "main" || n.is.role === "main";
const aside = (n: Node) =>
  /^(nav|footer)$/.test(n.name) ||
  /^(navigation|contentinfo|search)$/.test(n.is.role ?? "") ||
  (/^(div|ul|ol|aside|header|section)$/.test(n.name) &&
    /(^|[\s_-])(nav|navbar|navigation|sidebar|side-?nav|footer|breadcrumbs?|menu|topbar)([\s_-]|$)/i.test(classes(n)) &&
    !has(n, main));

const count = (n: Node, what: (n: Node) => boolean): number =>
  seen(n).reduce((sum, k) => sum + Number(what(k)) + count(k, what), 0);
const letters = (n: Node): number =>
  n.kids.reduce((sum, k) => sum + (typeof k === "string" ? k.trim().length : skip(k) ? 0 : letters(k)), 0);

const LONG = 240;
/** Spaces as a reader sees them, no empty lines, and nothing longer than a title and a note. */
export function tidy(bits: Bit[]): Bit[] {
  const out: Bit[] = [];
  for (const b of bits) {
    const last = out.at(-1);
    if (typeof b === "string" && typeof last === "string") out[out.length - 1] = last + b;
    else out.push(b);
  }
  const short = (s: string) => (s.length > LONG ? s.slice(0, LONG) + "…" : s);
  const plain = (s: string) => s.replace(/[^\S\n]+/g, " ").replace(/ ?\n\s*/g, "\n");
  const all = out.map((b): Bit =>
    typeof b === "string" ? short(plain(b)) : { ...b, text: short(plain(b.text).trim()) },
  );
  const end = all.length - 1;
  if (typeof all[0] === "string") all[0] = all[0].trimStart();
  if (typeof all[end] === "string") all[end] = (all[end] as string).trimEnd();
  return all.filter((b) => b !== "");
}
export const textOf = (bits: Bit[]) => bits.map((b) => (typeof b === "string" ? b : b.text)).join("");
export const linksOf = (bits: Bit[]) => bits.filter((b): b is Link => typeof b !== "string");

const MANY = 6000;
export function outline(html: string, url: string, title = ""): Outline {
  const lines: Line[] = [];
  let base = url;
  let tables = 0;
  let nav = false;
  /** The words that belong to no heading, list or table, until the next block begins. */
  let loose: Bit[] = [];
  const put = (l: Line) => void (lines.length < MANY && lines.push(nav ? { ...l, nav } : l));
  const flush = () => {
    const bits = tidy(loose);
    loose = [];
    if (bits.length) put({ as: "text", bits });
  };
  const address = (href = "") => {
    const u = href.trim() ? URL.parse(href.trim(), base) : null;
    return u && /^https?:$/.test(u.protocol) ? u.href : "";
  };
  /** The words and links in something, with a new line where a block begins and ends. */
  function inline(n: Node | string, out: Bit[]): void {
    if (typeof n === "string") return void out.push(n.replace(/\s+/g, " "));
    if (skip(n)) return;
    if (n.name === "br") return void out.push("\n");
    if (n.name === "iframe") {
      const to = address(n.is.src || n.is["data-src"]);
      if (/youtu|vimeo/.test(to)) out.push({ text: n.is.title ?? "", url: to });
      return;
    }
    const to = n.name === "a" ? address(n.is.href) : "";
    if (to) {
      const text = textOf(tidy(whole(n).map((b) => (typeof b === "string" ? b : b.text))));
      return void out.push({ text: text || picture(n) || n.is.title || n.is["aria-label"] || "", url: to });
    }
    const own = block.test(n.name);
    if (own) out.push("\n");
    for (const k of n.kids) inline(k, out);
    if (own) out.push("\n");
  }
  const whole = (n: Node) => {
    const out: Bit[] = [];
    for (const k of n.kids) inline(k, out);
    return out;
  };
  const picture = (n: Node): string => nodes(n).reduce((name, k) => name || k.is.alt || picture(k), "");
  const deepens = (n: Node) => lists.test(n.name) || n.name === "table";
  /** An item: its own words first, and then the lists in it. */
  function item(kids: Node["kids"], deep: number) {
    const own: Bit[] = [];
    const rest: Node[] = [];
    const gather = (k: Node | string) => {
      if (typeof k === "string" || !(deepens(k) || has(k, deepens))) return inline(k, own);
      if (skip(k)) return;
      if (deepens(k)) return void rest.push(k);
      own.push("\n");
      k.kids.forEach(gather);
      own.push("\n");
    };
    kids.forEach(gather);
    const bits = tidy(own);
    if (bits.length) put({ as: "item", deep, bits });
    for (const r of rest) walk(r, deep);
  }
  /** Cards, or what looks like a table and is made of boxes: many alike beside each other, none of them more than an item. */
  function cards(n: Node) {
    const all = seen(n).filter(letters);
    const alike = [...Map.groupBy(all, (k) => `${k.name} ${(k.is.class ?? "").trim().split(/\s+/)[0]}`).values()].sort(
      (a, b) => b.length - a.length,
    )[0];
    if (!alike || alike.length < 3 || alike.length < all.length * 0.6) return;
    const small = (k: Node) =>
      letters(k) < 900 &&
      !has(k, (x) => x.name === "table") &&
      count(k, (x) => heads.test(x.name)) < 2 &&
      count(k, (x) => x.name === "li" || x.name === "a") < 9;
    if (
      /^(div|section|article|a|details)$/.test(alike[0].name) &&
      alike.filter(small).length >= alike.length * 0.8 &&
      alike.some((k) => count(k, (x) => block.test(x.name)) > 1)
    )
      return all.map((k) => ({ k, small: small(k) }));
  }
  function table(n: Node) {
    const rows: Node[] = [];
    const find = (x: Node) => {
      for (const k of seen(x)) {
        if (k.name === "tr") rows.push(k);
        else if (/^t(head|body|foot)$/.test(k.name)) find(k);
      }
    };
    find(n);
    const cellsOf = (r: Node) => nodes(r).filter((k) => /^t[dh]$/.test(k.name) && !hidden(k));
    // Some pages are laid out in a table. Then what is in its cells is the page.
    const layout =
      rows.every((r) => cellsOf(r).length < 2) ||
      rows.some((r) => cellsOf(r).some((c) => has(c, (x) => x.name === "table" || /^h[12]$/.test(x.name))));
    if (layout) {
      for (const c of rows.flatMap(cellsOf)) {
        flush();
        for (const k of c.kids) walk(k, 0);
      }
      return flush();
    }
    const no = ++tables;
    const down = new Map<number, { left: number; bits: Bit[] }>();
    rows.forEach((r, i) => {
      const cells: Cell[] = [];
      const reach = () => {
        for (let d; (d = down.get(cells.length));) {
          if (!--d.left) down.delete(cells.length);
          cells.push({ bits: d.bits, again: true });
        }
      };
      const own = cellsOf(r);
      for (const c of own) {
        reach();
        const bits = tidy(whole(c));
        const wide = Math.min(40, Number(c.is.colspan) || 1);
        const left = Math.min(400, Number(c.is.rowspan) || 1) - 1;
        if (left > 0) down.set(cells.length, { left, bits });
        cells.push({ bits, ...(wide > 1 ? { wide } : {}) });
        for (let k = 1; k < wide; k++) cells.push({ bits: [] });
      }
      reach();
      const head = i < 3 && own.length > 1 && own.every((c) => c.name === "th");
      if (cells.some((c) => c.bits.length)) put({ as: "row", table: no, cells, ...(head ? { head } : {}) });
    });
  }
  function walk(n: Node | string, deep: number): void {
    if (typeof n === "string") return inline(n, loose);
    if (n.name === "title") return void (title ||= textOf(tidy(n.kids as string[])));
    if (n.name === "base") return void (base = address(n.is.href) || base);
    if (skip(n)) return;
    if (!nav && aside(n)) {
      flush();
      nav = true;
      walk(n, deep);
      flush();
      nav = false;
    } else if (heads.test(n.name)) {
      flush();
      const bits = tidy(whole(n));
      if (bits.length) put({ as: "head", size: Number(n.name[1]), bits });
    } else if (n.name === "table") {
      flush();
      table(n);
    } else if (lists.test(n.name)) {
      flush();
      for (const k of seen(n))
        if (/^(li|dt|dd)$/.test(k.name)) item(k.kids, deep + (k.name === "dd" ? 2 : 1));
        else walk(k, deep);
      flush();
    } else if (n.name === "li") {
      flush();
      item(n.kids, deep + 1);
    } else if (/^(br|iframe)$/.test(n.name) || (n.name === "a" && !has(n, (x) => deepens(x) || heads.test(x.name))))
      inline(n, loose);
    else {
      const all = cards(n);
      const own = !!all || block.test(n.name);
      if (own) flush();
      if (all)
        for (const { k, small } of all)
          if (small) item([k], deep + 1);
          else walk(k, deep);
      else for (const k of n.kids) walk(k, deep);
      if (own) flush();
    }
  }
  walk(tree(html), 0);
  flush();
  return { url, title, lines };
}
