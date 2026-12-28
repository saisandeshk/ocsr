// A Markdown tree → the HTML described in HTML.md: sections, steps, boxes, figures, code with its output, questions.
import { createHash } from "node:crypto";
import katex from "katex";
import type { Token } from "markdown-it";
import type { Cell, Question, TocItem } from "../../../shared/types.ts";
import { Slugger, type Target } from "./courses.ts";
import type { Figure } from "./figure.ts";
import { esc, inline, parseInfo, phrasing, plain, type Node } from "./markdown.ts";
import { label, langId, paint } from "./paint.ts";

type Of<T extends Node["t"]> = Extract<Node, { t: T }>;
export type Options = {
  /** Where a link leads. */
  link: (href: string) => Target;
  figure?: (path: string) => Figure | null;
  /** What each fence is, by its number, when it was planned (lessons). */
  cells?: (Cell | null)[];
  /** How far the source's headings are below ours: 1 when its sections are ###. */
  shift?: number;
  /** Slugs that are taken before the first heading: the title. */
  title?: string;
};

/** Headings of the standard sections → data-sec. */
const SECTIONS: Record<string, string> = {
  "new words in this lesson": "words",
  "where we are": "where",
  "the question that starts it all": "question",
  "building the idea, step by step": "build",
  "picture it": "picture",
  "step through it": "trace",
  "a worked example": "example",
  "why it works": "why",
  "where people get lost": "lost",
  "under the hood": "hood",
  "in code": "code",
  "where this shows up later": "later",
  "your model so far": "model",
  "check your understanding": "check",
  "what you have built": "built",
  "the picture of this layer": "picture",
  "the big ideas you met": "ideas",
  "explain it back": "explain",
  "self-check before moving on": "check",
  "what comes next": "next",
  "how much it costs": "cost",
  "what most people never realize": "realize",
  "trade-offs": "tradeoffs",
  "how lumen changes": "change",
  "what you will learn": "goals",
  "by the end you will understand": "goals",
  "try it": "code",
  "the thing nobody tells you": "realize",
  "common errors decoded": "lost",
  "the insight, up front": "why",
};
/** How a box begins → its kind. The first match wins. */
const BOXES: [string, string][] = [
  ["code note", "setup"],
  ["key insight", "insight"],
  ["the key insight", "insight"],
  ["insight", "insight"],
  ["new word", "word"],
  ["jargon", "word"],
  ["pause and predict", "predict"],
  ["where people get lost", "lost"],
  ["careful", "lost"],
  ["common trap", "lost"],
  ["gotcha", "lost"],
  ["myth", "lost"],
  ["warning", "lost"],
  ["big idea", "idea"],
  ["bi-", "idea"],
  ["definition", "definition"],
  ["theorem", "theorem"],
  ["lemma", "theorem"],
  ["corollary", "theorem"],
  ["proof", "theorem"],
  ["connection", "connection"],
  ["worked calculation", "example"],
  ["example", "example"],
  ["try it yourself", "example"],
  ["mental model", "insight"],
  ["worked example", "example"],
  ["try it", "example"],
  ["kestrel", "example"],
  ["invariant", "definition"],
  ["in code", "setup"],
];
const SPEAKERS = new Set([
  "dave",
  "product lead",
  "platform lead",
  "interviewer",
  "olivia",
  "designer",
  "candidate",
  "engineer",
  "manager",
  "user",
  "pm",
  "you",
]);
const STEP = /^Step\s+(\d+)\s*[:.]\s*/;
const ENDED = /^\[(?:terminated by|killed by|exit status|exited with|stopped by)[^\]]*\]$/;
/** Leftover joining words between the lessons of "You will need". */
const FRONT = /^(?:\s*(?:[,;:.)]|and\b|plus\b)\s*)+/;
const BACK = /(?:\s*(?:,|;|\.|\band|\bplus)\s*)+$/;

const attr = (k: Token, name: string) => String(k.attrGet(name) ?? "");
const blank = (k: Token) =>
  k.type === "softbreak" || k.type === "hardbreak" || (k.type === "text" && !k.content.trim());
const isOutput = (n?: Node): n is Of<"fence"> => n?.t === "fence" && /^text\b.*\boutput\b/.test(n.info);
/** The bold words a paragraph opens with, and what follows them. */
export function lead(kids: Token[]): { bold: Token[]; rest: Token[]; text: string } | null {
  if (kids[0]?.type !== "strong_open") return null;
  const end = kids.findIndex((k) => k.type === "strong_close");
  const bold = kids.slice(1, end);
  const rest = kids.slice(end + 1);
  while (rest.length && blank(rest[0])) rest.shift();
  return { bold, rest, text: plain(bold) };
}
/** Without the colon or dash that joined it to a label. */
const cut = (kids: Token[], re = /^\s*[:—–-]?\s*/) =>
  kids[0]?.type === "text"
    ? [{ ...kids[0], content: kids[0].content.replace(re, "") } as Token, ...kids.slice(1)].filter(
        (k) => k.type !== "text" || k.content,
      )
    : kids;

/** Something folded away. Once it is open, an answer is called that and nothing else; a program keeps the name it had. */
export const fold = (name: string, html: string) =>
  `<details class="answer${!name || /\b(answers?|solutions?|check)\b/i.test(name.replace(/<[^>]+>/g, "")) ? "" : " named"}"><summary>${name || "Show the answer"}</summary>\n${html}</details>\n`;

const formulas = new Map<string, string>();
export class Show {
  toc: TocItem[] = [];
  questions: Question[] = [];
  predictions: Question[] = [];
  cells: Cell[] = [];
  needs: { ref: string; title: string; why?: string }[] = [];
  /** What a careful reader of the source would want to know. */
  dead: string[] = [];
  broken: string[] = [];
  private o: Options;
  private ids = new Set<string>();
  private slugs = new Slugger();
  private inner = new Slugger();
  private section = "";
  private fence = 0;
  private shift: number;
  constructor(o: Options) {
    this.o = o;
    this.shift = o.shift ?? 0;
    if (o.title) this.slugs.slug(o.title);
  }

  private id(want: string) {
    let id = want || "x";
    for (let n = 2; this.ids.has(id); n++) id = `${want}-${n}`;
    this.ids.add(id);
    return id;
  }

  /* ── inside a line ── */
  math(tex: string, wide: boolean): string {
    const key = (wide ? "$$" : "$") + tex;
    let html = formulas.get(key);
    if (html === undefined) {
      try {
        html = katex.renderToString(tex, {
          displayMode: wide,
          throwOnError: true,
          strict: "ignore",
          trust: false,
          output: "html",
          maxExpand: 5000,
          maxSize: 50,
          macros: { "\\textmu": "\\text{µ}" },
        });
      } catch (e: any) {
        this.broken.push(`${tex} (${e.message})`);
        return `<code class="long">${esc(tex)}</code>`;
      }
      if (formulas.size > 20000) formulas.clear();
      formulas.set(key, html);
    }
    return html;
  }
  line(kids: Token[]): string {
    let out = "";
    const open: string[] = [];
    const shut = (tag: string) => {
      if (!open.includes(tag)) return;
      for (;;) {
        const t = open.pop()!;
        out += `</${t}>`;
        if (t === tag) return;
      }
    };
    for (const k of kids)
      switch (k.type) {
        case "text":
          out += esc(k.content);
          break;
        case "softbreak":
          out += "\n";
          break;
        case "hardbreak":
          out += "<br>";
          break;
        case "code_inline":
          out += `<code${k.content.length > 28 ? ' class="long"' : ""}>${esc(k.content)}</code>`;
          break;
        case "math_inline":
          out += `<span class="math" data-tex="${esc(k.content)}">${this.math(k.content, false)}</span>`;
          break;
        case "math_display":
          out += `<span class="math math-wide" data-tex="${esc(k.content)}">${this.math(k.content, true)}</span>`;
          break;
        case "strong_open":
        case "em_open":
        case "s_open":
          out += `<${k.tag}>`;
          open.push(k.tag);
          break;
        case "strong_close":
        case "em_close":
        case "s_close":
          shut(k.tag);
          break;
        case "link_open": {
          const [a, tag] = this.anchor(attr(k, "href"));
          out += a;
          open.push(tag);
          break;
        }
        case "link_close":
          shut(open.findLast((t) => t === "a" || t === "span") || "a");
          break;
        case "image": {
          const f = this.o.link(attr(k, "src"));
          const size = f.kind === "figure" ? this.o.figure?.(f.path) : null;
          out +=
            f.kind === "figure"
              ? `<img src="/api/figure/${esc(f.path)}"${size ? ` width="${size.width}" height="${size.height}"` : ""} alt="${esc(k.content)}" loading="lazy" decoding="async">`
              : esc(k.content);
          break;
        }
        case "html_inline": {
          const m = /^<(\/?)([a-z][a-z0-9]*)/i.exec(k.content);
          const tag = m?.[2].toLowerCase() ?? "";
          if (!phrasing(tag)) {
            if (m && !HIDE.test(k.content)) out += esc(k.content);
          } else if (tag === "br") out += "<br>";
          else if (m![1]) shut(tag);
          else {
            out += `<${tag}>`;
            open.push(tag);
          }
          break;
        }
      }
    while (open.length) out += `</${open.pop()}>`;
    return out.trim();
  }
  anchor(href: string): [string, string] {
    const to = this.o.link(href);
    if (to.kind === "doc") {
      const ref = to.ref + (to.id ? "#" + to.id : "");
      return [`<a class="ref" data-ref="${esc(ref)}" href="#/read/${esc(ref)}">`, "a"];
    }
    if (to.kind === "file")
      return [`<a class="file" data-file="${esc(to.path)}" href="/api/course-file/${esc(encodeURI(to.path))}">`, "a"];
    if (to.kind === "figure") return [`<a class="file" data-file="" href="/api/figure/${esc(to.path)}">`, "a"];
    if (to.kind === "web" && /^(https?|mailto):/i.test(to.url))
      return [`<a class="ext" href="${esc(to.url)}" target="_blank" rel="noopener">`, "a"];
    this.dead.push(href);
    return [
      `<span class="dead" title="${esc(to.kind === "dead" ? to.why : "This address cannot be opened.")}">`,
      "span",
    ];
  }
  private para(kids: Token[], cls = "") {
    const l = lead(kids);
    const named = l && l.text.length < 90 && /[.:?!]$/.test(l.text) && l.rest.length;
    const html = named ? `<strong class="run-in">${this.line(l.bold)}</strong> ${this.line(l.rest)}` : this.line(kids);
    return html ? `<p${cls ? ` class="${cls}"` : ""}>${html}</p>\n` : "";
  }

  /* ── a whole document ── */
  /** Sections, each opened by a heading of the first level. */
  page(nodes: Node[]): string {
    nodes = tuck(nodes);
    let out = "";
    let part: Node[] = [];
    let head: Of<"head"> | null = null;
    const flush = () => {
      if (!head) {
        out += this.blocks(part, true);
        part = [];
        return;
      }
      const title = plain(head.kids);
      const sec = SECTIONS[title.toLowerCase().replace(/[.:]+$/, "")];
      this.section = sec ?? "";
      const top = this.heading(head, true);
      let more = "";
      const last = part.at(-1);
      if (last?.t === "text" && /^(\*\*|__)More practice/.test(last.raw)) {
        part.pop();
        more = "x";
      }
      out += `<section class="sec"${sec ? ` data-sec="${sec}"` : ""}>\n${top}${this.blocks(sec === "check" ? gather(part) : part, true)}</section>\n`;
      if (more && last?.t === "text") out += this.para(last.kids, "more");
      part = [];
      this.section = "";
    };
    for (const n of nodes)
      if (n.t === "head" && n.level - this.shift <= 2) {
        flush();
        head = n;
      } else part.push(n);
    flush();
    return out;
  }
  heading(n: Of<"head">, top: boolean): string {
    const level = Math.min(6, Math.max(2, n.level - this.shift));
    const id = this.id(top ? this.slugs.slug(n.raw) : "h-" + this.inner.slug(n.raw));
    let kids = n.kids.filter((k) => !k.type.startsWith("link_"));
    let no = "";
    const step = top && level > 2 ? STEP.exec(kids[0]?.type === "text" ? kids[0].content : "") : null;
    if (step) {
      no = `<span class="step-no">${step[1]}</span> `;
      kids = cut(kids, STEP);
    }
    if (top && level <= 3) this.toc.push({ id, title: plain(kids), depth: level - 1 });
    return `<h${level} id="${esc(id)}">${no}${this.line(kids)}</h${level}>\n`;
  }

  blocks(nodes: Node[], top = false): string {
    let out = "";
    let step = false;
    for (let i = 0; i < nodes.length; i++) {
      const n = nodes[i];
      switch (n.t) {
        case "head": {
          const level = n.level - this.shift;
          const s = level === 3 && top ? STEP.exec(plain(n.kids)) : null;
          if (step && level <= 3) {
            out += "</div>\n";
            step = false;
          }
          if (s) {
            out += `<div class="step" data-step="${s[1]}">\n`;
            step = true;
          }
          out += this.heading(n, top);
          break;
        }
        case "text": {
          const next = nodes[i + 1];
          const pic = n.kids.filter((k) => !blank(k));
          if (pic.length === 1 && pic[0].type === "image") {
            const f = this.picture(pic[0], next?.t === "text" ? next : null);
            if (f) {
              out += f.html;
              if (f.used) i++;
              break;
            }
          }
          if (top && this.section === "check" && lead(n.kids)) {
            let j = i + 1;
            while (
              /^(text|fence|math|table|quote)$/.test(nodes[j]?.t) &&
              !(nodes[j].t === "text" && lead((nodes[j] as Of<"text">).kids))
            )
              j++;
            if (nodes[j]?.t === "details") {
              out += this.ask(nodes.slice(i, j + 1), "div");
              i = j;
              break;
            }
          }
          out += (top && this.required(n.kids)) || this.para(n.kids);
          break;
        }
        case "list":
          out += this.list(n, top);
          break;
        case "quote":
          out += this.box(n);
          break;
        case "fence": {
          const next = nodes[i + 1];
          const runs = /\brun\b/.test(n.info) && isOutput(next);
          out += this.code(n, runs ? next : undefined);
          if (runs) i++;
          break;
        }
        case "math":
          out += `<div class="math-block" data-tex="${esc(n.tex)}">${this.math(n.tex, true)}</div>\n`;
          break;
        case "table":
          out += this.table(n);
          break;
        case "details":
          out += this.answer(n);
          break;
      }
    }
    return out + (step ? "</div>\n" : "");
  }
  private list(n: Of<"list">, top: boolean): string {
    const asks = (i: Node[]) => i.some((k) => k.t === "details");
    const check = this.section === "check" && n.ordered && n.items.some(asks);
    const trace = top && this.section === "trace" && n.ordered;
    const tag = n.ordered ? "ol" : "ul";
    // A list whose items are single paragraphs is set tight.
    const item = (i: Node[]) =>
      i.length && i[0].t === "text" && i.slice(1).every((k) => k.t === "list")
        ? this.line(i[0].kids) + (i.length > 1 ? "\n" + this.blocks(i.slice(1)) : "")
        : this.blocks(i);
    const items = n.items.map((i, k) =>
      check && asks(i)
        ? this.ask(i, "li")
        : `<li${n.ordered && k === 0 && n.start !== 1 ? ` value="${n.start}"` : ""}>${trace ? this.blocks(i) : item(i)}</li>\n`,
    );
    return `<${tag}${check ? ' class="questions"' : trace ? ' class="trace"' : ""}>\n${items.join("")}</${tag}>\n`;
  }
  private answer(n: Of<"details">) {
    return fold(this.line(n.summary), this.blocks(n.kids));
  }

  /** A question and its answer, with an id made of its words, so that it outlives edits around it. */
  ask(nodes: Node[], tag: "li" | "div" | "aside", box = "", head = ""): string {
    const at = nodes.findLastIndex((k) => k.t === "details");
    const d = nodes[at] as Of<"details">;
    const q = this.blocks(nodes.slice(0, at));
    const a = this.blocks(d.kids);
    const rest = this.blocks(nodes.slice(at + 1));
    return this.question(q, a, tag, box, head, rest);
  }
  question(q: string, a: string, tag: "li" | "div" | "aside", box = "", head = "", rest = ""): string {
    const words = q
      .replace(/ data-tex="([^"]*)"/g, ">$1<")
      .replace(/<[^>]*>/g, "")
      .replace(/&\w+;/g, "")
      .toLowerCase()
      .replace(/[^\p{L}\p{N}]+/gu, " ")
      .trim();
    const id = this.id("q-" + createHash("sha1").update(words).digest("hex").slice(0, 8));
    (tag === "aside" ? this.predictions : this.questions).push({ id, q: q.trim(), a: a.trim() });
    return `<${tag} class="${box}q" id="${id}">${head}${q}<details class="answer"><summary>Show the answer</summary>\n${a}</details>${rest}</${tag}>\n`;
  }

  /* ── boxes ── */
  private box(n: Of<"quote">): string {
    const first = n.kids[0];
    const l = first?.t === "text" ? lead(first.kids) : null;
    if (!l || first.t !== "text") return `<blockquote>\n${this.blocks(n.kids)}</blockquote>\n`;
    const name = l.text.replace(/:$/, "").trim();
    const low = name.toLowerCase().replace(/[:.]+$/, "");
    const second = n.kids[1];
    const meaning = !l.rest.length
      ? second?.t === "text" && /^[*_]Plain meaning/.test(second.raw)
      : plain(l.rest).startsWith("Plain meaning");
    const kind =
      BOXES.find(([p]) => low.startsWith(p))?.[1] ??
      (SPEAKERS.has(low) ? "voice" : /^["“]/.test(name) ? "myth" : meaning ? "term" : "note");
    // How to run the code elsewhere. Here every block has a button for that.
    if (kind === "setup" && /^\W*Copy the code in this lesson|Paste it into any Python/.test(plain(l.rest))) return "";
    const after = (re: RegExp) => {
      const t = l.text.replace(re, "");
      return t === l.text ? "" : this.line(drop(l.bold, l.text.length - t.length));
    };
    let shown = name.replace(/[.:]+$/, "");
    let title = "";
    let idea = "";
    if (kind === "lost") {
      if (low.startsWith("where people get lost")) {
        shown = "Where people get lost";
        title = after(/^where people get lost\s*[:—-]?\s*/i);
      }
    } else if (kind === "myth") {
      shown = "Where people get lost";
      title = this.line(l.bold);
    } else if (kind === "term") {
      shown = "New word";
      title = this.line(l.bold);
    } else if (kind === "word") {
      shown = low.startsWith("jargon") ? "Jargon" : "New word";
      title = after(/^(new word|jargon)\s*[:—-]?\s*/i);
    } else if (kind === "idea") {
      shown = "Big Idea";
      idea = /\bBI-\d+\b/.exec(name)?.[0] ?? "";
      title = after(/^(big idea\s*)?(BI-\d+)?\s*[:—-]?\s*/i);
    } else if (kind === "definition" || kind === "theorem" || kind === "connection") {
      const m = /^([A-Za-z]+)[.:]?\s*(.+)$/.exec(name);
      if (m) {
        shown = m[1];
        title = after(/^[A-Za-z]+[.:]?\s*[:—-]?\s*/);
      }
    } else if (kind === "predict") shown = "Pause and predict";
    else if (kind === "setup") shown = "Code note";
    else if (kind === "insight") shown = "Key insight";
    if (kind === "lost" || kind === "myth")
      title = title.replace(/^(&quot;|“)/, "“").replace(/(&quot;|”)([.:]?)$/, "”");
    const css = { myth: "lost", term: "word" }[kind] ?? kind;
    const rest = cut(l.rest);
    const kids: Node[] = rest.length ? [{ t: "text", raw: "", kids: rest }, ...n.kids.slice(1)] : n.kids.slice(1);
    const head = `<p class="box-name">${esc(shown)}</p>${title ? `<p class="box-title">${title}</p>` : ""}\n`;
    if (css === "predict" && kids.some((k) => k.t === "details"))
      return this.ask(kids, "aside", "box box-predict ", head);
    return `<aside class="box box-${css}"${idea ? ` data-idea="${idea}"` : ""}>${head}${this.blocks(kids)}</aside>\n`;
  }

  /* ── figures, tables ── */
  private picture(img: Token, next: Of<"text"> | null): { html: string; used: boolean } | null {
    const to = this.o.link(attr(img, "src"));
    const info = to.kind === "figure" ? this.o.figure?.(to.path) : null;
    if (to.kind !== "figure") {
      this.dead.push(attr(img, "src") || "an image without an address");
      return null;
    }
    const l = next && lead(next.kids);
    const no = l && /^Figure\b/.test(l.text) ? l.text.replace(/[.:]$/, "").trim() : "";
    const id = no
      ? this.id(
          "fig-" +
            no
              .toLowerCase()
              .replace("figure", "")
              .replace(/[^0-9a-z]+/g, "-")
              .replace(/^-|-$/g, ""),
        )
      : "";
    const cap = no
      ? `<figcaption><span class="fig-no">${esc(no)}</span> ${this.line(cut(l!.rest, /^\s*[—–:.-]?\s*/))}</figcaption>`
      : "";
    return {
      used: !!no,
      html: `<figure class="fig"${id ? ` id="${id}"` : ""}${info?.themes ? " data-themes" : ""}><img src="/api/figure/${esc(to.path)}"${info ? ` width="${info.width}" height="${info.height}"` : ""} alt="${esc(img.content)}" loading="lazy" decoding="async">${cap}</figure>\n`,
    };
  }
  private table(n: Of<"table">): string {
    const words = this.section === "words" && n.head.length > 1;
    // How a word is said is worth its place only where that isn't how it is written.
    const bare = (c: { kids: Token[] }) =>
      plain(c.kids)
        .toLowerCase()
        .replace(/\(.*?\)|^\W*(the|an?) /g, "")
        .replace(/[^\p{L}\p{N}]/gu, "");
    const plainly = (r: { kids: Token[] }[]) =>
      words && r.length === 3 && [bare(r[0]), "aswritten", ""].includes(bare(r[2]));
    const rows = n.rows.map((r) => (plainly(r) ? [r[0], r[1], { ...r[2], kids: [] }] : r));
    const columns = words && n.rows.every(plainly) ? 2 : Infinity;
    const cell = (tag: string, c: { kids: Token[]; align: string }, attrs = "") =>
      `<${tag}${attrs}${c.align && c.align !== "left" ? ` data-align="${c.align}"` : ""}>${this.line(c.kids)}</${tag}>`;
    const row = (r: { kids: Token[]; align: string }[]) =>
      `<tr>${r
        .slice(0, columns)
        .map((c, i) =>
          words && !i ? cell("th", c, ` scope="row" id="${this.id("w-" + slugOf(plain(c.kids)))}"`) : cell("td", c),
        )
        .join("")}</tr>\n`;
    return `<div class="table"><table${words ? ' class="words"' : ""}>\n${
      n.head.some((c) => c.kids.length)
        ? `<thead><tr>${n.head
            .slice(0, columns)
            .map((c) => cell("th", c, ' scope="col"'))
            .join("")}</tr></thead>\n`
        : ""
    }<tbody>\n${rows.map(row).join("")}</tbody></table></div>\n`;
  }

  /* ── "You will need" ── */
  private required(kids: Token[]): string {
    const l = lead(kids);
    const name = l?.text.replace(/:$/, "").trim() ?? "";
    if (!l || !/^(you will need|before you start|prerequisites)/i.test(name)) return "";
    // Lines after the first (Big Ideas, Outside reading) each open with a label of their own.
    const lines: Token[][] = [[]];
    for (const k of l.rest) k.type === "hardbreak" ? lines.push([]) : lines.at(-1)!.push(k);
    const items: { href: string; title: Token[]; after: Token[] }[] = [];
    let at: "before" | "title" | "after" = "before";
    for (const k of cut(lines[0], /^\s*:?\s*/)) {
      if (k.type === "link_open") {
        items.push({ href: attr(k, "href"), title: [], after: [] });
        at = "title";
      } else if (k.type === "link_close") at = "after";
      else if (at !== "before") items.at(-1)![at].push(k);
      else if (!blank(k)) return ""; // prose before the first link: it stays the sentence it is
    }
    const rows = items.map(({ href, title, after }) => {
      const last = after.length - 1;
      const why = this.line(
        after.map((k, i) =>
          k.type !== "text"
            ? k
            : ({
                ...k,
                content: (i === last ? (s: string) => s.replace(BACK, "") : String)(
                  (i ? String : (s: string) => s.replace(FRONT, ""))(k.content),
                ),
              } as Token),
        ),
      );
      const to = this.o.link(href);
      const said = plain(title);
      const m = /^((?:Lesson |Part )?[\d.]+\d)\s+(.+)$/.exec(said);
      const [a, tag] = this.anchor(href);
      if (to.kind === "doc" && !this.needs.some((x) => x.ref === to.ref))
        this.needs.push({
          ref: to.ref,
          title: to.title ?? said,
          ...(why ? { why: plain(after).replace(FRONT, "").replace(BACK, "") } : {}),
        });
      const no = (to.kind === "doc" && to.no) || m?.[1];
      return `<li>${a}${no ? `<span class="no">${esc(no)}</span> ` : ""}${m ? esc(m[2]) : this.line(title)}</${tag}>${why ? ` <span class="why">${why}</span>` : ""}</li>\n`;
    });
    if (!rows.length && plain(lines[0])) return "";
    return `<nav class="needs"><p class="needs-name">${esc(name)}</p>\n${rows.length ? `<ul>\n${rows.join("")}</ul>\n` : ""}${lines
      .slice(1)
      .map((x) => {
        while (x.length && blank(x[0])) x.shift();
        return x.length ? this.para(x, "needs-more") : "";
      })
      .join("")}</nav>\n`;
  }

  /* ── code ── */
  code(n: Of<"fence">, out?: Of<"fence">): string {
    const at = this.fence++;
    if (out) this.fence++;
    const { lang, attrs } = parseInfo(n.info);
    const text = n.text;
    if (lang === "text" && "output" in attrs) return this.output(text, attrs, wide(text)) + "\n";
    if (label(lang) === "Text" && !("file" in attrs)) return `<pre class="diagram">${esc(text)}</pre>\n`;
    const plan = this.o.cells?.[at];
    const cell: Cell = plan ?? {
      id: `c${at + 1}`,
      no: 0,
      lang: langId(lang),
      mode: "show",
      code: text,
      attrs: {},
      why: "is here to be read",
    };
    this.cells.push(cell);
    const has = (k: string) => k in attrs;
    const tags = [
      attrs.cflags,
      has("args") && `arguments: ${attrs.args}`,
      has("stdin") && `reads ${attrs.stdin}`,
      attrs.compile === "fail" && "does not compile, on purpose",
      has("warnings") && "compiles with warnings",
      has("exit") && attrs.exit !== "0" && `exits with ${attrs.exit}`,
      has("signal") && `stops with ${attrs.signal}`,
      (has("gpu") || has("host")) && "GPU",
      has("aslr") && "random addresses",
    ].filter(Boolean) as string[];
    const lines = text.split("\n").length;
    const bar = [
      cell.no ? `<span class="code-no">${cell.no}</span>` : "",
      `<span class="code-lang">${esc(label(lang))}</span>`,
      cell.file ? `<span class="code-file">${esc(cell.file)}</span>` : "",
      ...tags.map((t) => `<span class="code-tag">${esc(t)}</span>`),
    ]
      .filter(Boolean)
      .join(" ");
    return `<div class="code" id="${this.id(cell.id)}" data-cell="${cell.id}" data-mode="${cell.mode}" data-lang="${esc(cell.lang)}"${lines > 40 ? ` data-lines="${lines}"` : ""}${wide(text + "\n" + (out?.text ?? ""))}><div class="code-bar">${bar}</div><pre class="code-text"><code>${paint(text, lang)}</code></pre>${out ? this.output(out.text, { ...attrs, ...parseInfo(out.info).attrs }) : ""}</div>\n`;
  }
  private output(text: string, attrs: Record<string, string>, more = ""): string {
    const lines = text
      .split("\n")
      .map((l) =>
        l.trim() === "..."
          ? '<span class="cut">⋯</span>'
          : ENDED.test(l.trim())
            ? `<span class="ended">${esc(l.trim().slice(1, -1))}</span>`
            : esc(l),
      );
    return `<div class="out"${attrs.check === "skip" ? " data-varies" : ""}${lines.length > 40 ? ` data-lines="${lines.length}"` : ""}${more}><div class="out-bar">Output</div><pre>${lines.join("\n")}</pre></div>`;
  }
}

/** How many letters wide a line of code is. A tab goes to the next stop, as a browser draws it. */
const TAB = 8;
const across = (line: string) => {
  let n = 0;
  for (const c of line) n = c === "\t" ? (Math.floor(n / TAB) + 1) * TAB : n + 1;
  return n;
};
/** Lines that are a little too long for a page beside the editor: how long, so that their letters can be as much smaller there as it takes
 *  (lesson.css). One that is much too long has to be moved sideways in any case. */
const wide = (text: string) => {
  const most = Math.max(
    ...text
      .split("\n")
      .map(across)
      .filter((n) => n <= 92),
    0,
  );
  return most > 70 ? ` style="--wide: ${most}"` : "";
};
const HIDE =
  /^<\/?(?:div|section|center|p|details|summary|button|canvas|label|input|select|option|textarea|iframe|script|style|svg|form|a|img|font|span|table|tr|td|th|tbody|thead|ul|ol|li|h\d|hr|video|audio|source)\b/i;
const slugOf = (s: string) =>
  s
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, "-")
    .replace(/^-|-$/g, "")
    .slice(0, 60) || "word";
/** The kids without their first n characters of text. */
function drop(kids: Token[], n: number): Token[] {
  const out: Token[] = [];
  for (const k of kids) {
    const size = k.type === "text" ? k.content.length : plain([k]).length;
    if (n >= size && size) {
      n -= size;
      continue;
    }
    if (n > 0 && k.type === "text") {
      out.push({ ...k, content: k.content.slice(n).trimStart() } as Token);
      n = 0;
    } else out.push(k);
  }
  return out;
}

const hasAnswer = (n: Node[]) => n.some((k) => k.t === "details");
/** The answer to a "Pause and predict" sometimes stands after the box it belongs in. */
function tuck(nodes: Node[]): Node[] {
  const out: Node[] = [];
  for (const n of nodes) {
    const box = out.at(-1);
    const first = box?.t === "quote" ? box.kids[0] : null;
    if (
      n.t === "details" &&
      box?.t === "quote" &&
      first?.t === "text" &&
      /^(\*\*|__)\s*pause and predict/i.test(first.raw) &&
      !hasAnswer(box.kids)
    )
      out[out.length - 1] = { ...box, kids: [...box.kids, n] };
    else out.push(n);
  }
  return out;
}
/**
 * Puts the questions of "Check your understanding" into one list, each with its answer. Many lessons write them as lists of one
 * item, each followed by its answer and sometimes its code, which Markdown sees as many lists.
 */
function gather(nodes: Node[]): Node[] {
  const out: Node[] = [];
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    if (n.t === "list" && n.ordered) {
      const list: Of<"list"> = { ...n, items: n.items.map((x) => [...x]) };
      let at = i;
      for (;;) {
        let j = at + 1;
        while (
          j < nodes.length &&
          /^(text|fence|math|table)$/.test(nodes[j].t) &&
          !(nodes[j].t === "text" && lead((nodes[j] as Of<"text">).kids))
        )
          j++;
        const next = nodes[j];
        const last = list.items.at(-1)!;
        // One answer after a whole list of questions belongs to all of them, and stays where it is.
        if (
          next?.t === "details" &&
          (list.items.length === 1 || list.items.slice(0, -1).some(hasAnswer) || hasAnswer(last))
        ) {
          last.push(...nodes.slice(at + 1, j + 1));
          at = j;
        } else if (nodes[at + 1]?.t === "list" && (nodes[at + 1] as Of<"list">).ordered && at > i) {
          list.items.push(...(nodes[at + 1] as Of<"list">).items.map((x) => [...x]));
          at++;
        } else break;
      }
      out.push(list);
      i = at;
      continue;
    }
    out.push(n);
  }
  return out;
}

const PLACEHOLDER =
  /\*\*Where people get lost (?:"the tempting idea"|“the tempting idea”)\*\*([ \t]*\n(?:>[ \t]*\n)*>[ \t]*)(?:\*"([^"\n]+)"\*|"([^"\n]+)"|“([^”\n]+)”)[ \t]*/g;
const BARE = /\*\*Where people get lost (?:"the tempting idea"|“the tempting idea”)\*\*/g;
/** Some boxes kept their template's label, with the tempting idea at the start of the text. It belongs in the label. */
export const lift = (text: string) =>
  text.includes("the tempting idea")
    ? text
        .replace(PLACEHOLDER, (_, gap, a, b, c) => `**Where people get lost "${a ?? b ?? c}"**${gap}`)
        .replace(BARE, "**Where people get lost**")
    : text;
/** HTML of one line of Markdown, for texts that are not part of a page. */
export const short = (show: Show, text: string) => show.line(inline(text));
