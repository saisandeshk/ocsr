// The Markdown the notes understand: GitHub's, plus math. The editor reads it with Lezer (it needs positions and has to
// keep up with typing), everything that is only shown is made with marked. Both are told the same exceptions: a line
// under a paragraph never turns it into a heading, and indented text is not code.
import { defineLanguageFacet, Language, LanguageSupport } from "@codemirror/language";
import { GFM, parser, type MarkdownConfig } from "@lezer/markdown";
import DOMPurify from "dompurify";
import { Marked, type Tokens } from "marked";
import { placeOf, readLabel, referenceOf } from "../../../../shared/notes";
import { esc, svg } from "./icons";
import { tex } from "./math";

// `$x$` holds no space next to its signs and no digit after it, so prices stay prices.
const inline = /^\$\$(?!\$)([^$\n]+?)\$\$|^\$(?![\s$])((?:\\.|[^$\\\n])*?(?:\\.|[^$\\\s]))\$(?!\d)/;
const math: MarkdownConfig = {
  defineNodes: [{ name: "BlockMath", block: true }, "InlineMath"],
  parseInline: [
    {
      name: "InlineMath",
      parse(cx, next, pos) {
        const m = next === 36 && inline.exec(cx.slice(pos, cx.end));
        return m ? cx.addElement(cx.elt("InlineMath", pos, pos + m[0].length)) : -1;
      },
    },
  ],
  // From a line that starts with $$ to one that ends with it. A formula holds no empty line, so an open one ends there.
  parseBlock: [
    {
      name: "BlockMath",
      before: "FencedCode",
      endLeaf: (_, line) => line.text.startsWith("$$", line.pos),
      parse(cx, line) {
        if (!line.text.startsWith("$$", line.pos) || /\$\$\s*\S/.test(line.text.slice(line.pos + 2))) return false;
        const from = cx.lineStart + line.pos;
        let to = cx.lineStart + line.text.length;
        let closed = /\S.*\$\$\s*$/.test(line.text.slice(line.pos + 2));
        while (!closed && cx.nextLine() && line.text.slice(line.basePos).trim()) {
          to = cx.lineStart + line.text.length;
          closed = /\$\$\s*$/.test(line.text);
        }
        if (closed) cx.nextLine();
        cx.addElement(cx.elt(closed ? "BlockMath" : "Paragraph", from, to));
        return true;
      },
    },
  ],
};
const facet = defineLanguageFacet({ commentTokens: { block: { open: "<!--", close: "-->" } } });
export const language = new LanguageSupport(
  new Language(facet, parser.configure([GFM, math, { remove: ["SetextHeading", "IndentedCode"] }]), [], "markdown"),
);

/* ── Showing ─────────────────────────────────────────────────────────────── */

/** Pictures of a note are files of its workspace. */
export const imageAt = (workspace: string, href: string) =>
  /^(https?|data|blob):/i.test(href)
    ? href
    : `/api/workspaces/${workspace}/file/${href.replace(/^\.\//, "").split("#")[0]}?raw=1`;
// Whose pictures are being shown: marked has no way to pass it along.
let whose = "";
/** Whether pictures from the web are fetched. */
let fetches = true;
const web = /^\s*https?:/i;
/** The little sign of a source: its icon, the moment or the page, the title. */
export const chip = (label: string, href: string, kind: string) => {
  const { where, title } = readLabel(label);
  return `<a class="chip" href="${esc(href)}">${svg(kind)}${where ? `<b>${esc(where)}</b>` : ""}<span>${esc(title)}</span></a>`;
};

/** Where a later line begins like this. Marked leaves out the first letter of what it hands over, so what stands there is no beginning:
 *  the "[" of a picture is not one. */
const lineWith = (s: string, sign: string) => {
  const i = s.indexOf("\n" + sign);
  return i < 0 ? undefined : i + 1;
};
const marked = new Marked({
  gfm: true,
  breaks: true,
  tokenizer: { lheading: () => undefined, code: () => undefined },
  renderer: {
    link({ href, tokens }: Tokens.Link) {
      const p = placeOf(href);
      return `<a href="${esc(href)}">${p && p.kind !== "site" ? svg(p.kind) : ""}${this.parser.parseInline(tokens)}</a>`;
    },
    image: ({ href, text }: Tokens.Image) =>
      !fetches && web.test(href)
        ? `<a href="${esc(href)}">${esc(text || href)}</a>`
        : `<img src="${esc(imageAt(whose, href))}" alt="${esc(text)}">`,
    checkbox: ({ checked }: Tokens.Checkbox) =>
      `<i class="check" role="img" aria-label="${checked ? "Done" : "Not done"}"${checked ? " data-on" : ""}></i>`,
    // HTML shows as it was written, as it does in the editor.
    html: ({ text }: Tokens.HTML | Tokens.Tag) => (/^\s*<!--[^]*-->\s*$/.test(text) ? "" : esc(text)),
    code: ({ text, lang }: Tokens.Code) =>
      `<pre data-lang="${esc((lang || "").split(/\s/)[0])}"><code>${esc(text)}</code></pre>`,
  },
  extensions: [
    {
      name: "blockMath",
      level: "block",
      start: (s) => lineWith(s, "$$"),
      tokenizer(s) {
        const m = /^\$\$((?:(?!\n\s*\n|\$\$)[^])+)\$\$[ \t]*(?:\n|$)/.exec(s);
        return m ? { type: "blockMath", raw: m[0], text: m[1] } : undefined;
      },
      renderer: (t) => `<div class="math">${tex(t.text, true)}</div>`,
    },
    {
      name: "inlineMath",
      level: "inline",
      start: (s) => {
        const i = s.indexOf("$");
        return i < 0 ? undefined : i;
      },
      tokenizer(s) {
        const m = inline.exec(s);
        return m ? { type: "inlineMath", raw: m[0], text: m[1] ?? m[2], wide: !!m[1] } : undefined;
      },
      renderer: (t) => tex(t.text, t.wide),
    },
    // A line that is only a link says where something came from.
    {
      name: "reference",
      level: "block",
      start: (s) => lineWith(s, "["),
      tokenizer(s) {
        const raw = /^[^\n]*(?:\n|$)/.exec(s)![0];
        const r = raw && referenceOf(raw.trimEnd());
        return r ? { type: "reference", raw, label: r.label, href: r.href, kind: r.place.kind } : undefined;
      },
      renderer: (t) => `<p class="from">${chip(t.label, t.href, t.kind)}</p>`,
    },
  ],
});
/** Markdown as HTML that is safe to put on the page. What a website said can end up in a note, and a script on this page could run code on the machine. */
export function html(text: string, workspace: string) {
  whose = workspace;
  return DOMPurify.sanitize(marked.parse(text, { async: false }), {
    ALLOWED_URI_REGEXP: /^(?:(?:https?|mailto|ocsr|blob):|[^a-z]|[a-z+.-]+(?:[^a-z+.\-:]|$))/i,
    FORBID_TAGS: ["style", "form", "input", "button", "iframe", "video", "audio"],
    FORBID_ATTR: ["id", "name"],
  });
}
/** What somebody who thinks along has written. They have read what strangers wrote, who may ask them for a picture at an address that
 *  holds what else they saw, and to show it would send that there. So pictures from the web are links. */
export function told(text: string, workspace: string) {
  fetches = false;
  try {
    return html(text, workspace);
  } finally {
    fetches = true;
  }
}
/** The same for a text that goes into the notes, where pictures are shown. */
export function linked(text: string) {
  marked.walkTokens(marked.lexer(text), (t) => {
    if (t.type !== "image" || !web.test(t.href)) return;
    const link = `[${t.text.replace(/[[\]]/g, "") || t.href}](${t.href})`;
    // Behind another "!" it would be a picture again.
    text = text.replaceAll(t.raw, (_, at: number, all: string) => (all[at - 1] === "!" ? " " : "") + link);
  });
  return text;
}
