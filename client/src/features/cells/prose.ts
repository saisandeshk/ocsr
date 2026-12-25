// The Markdown of notebooks as HTML: GitHub's, with math the way Jupyter reads it, and with the HTML people put in it.
import DOMPurify from "dompurify";
import { Marked, type Tokens } from "marked";
import { slug } from "../../../../shared/notebooks";
import { langName, langOf } from "../../../../shared/syntax";
import { esc } from "../notes/icons";
import { tex } from "../notes/math";

const wide =
  /^\$\$((?:(?!\n[ \t]*\n|\$\$)[^])+?)\$\$|^\\\\\[([^]+?)\\\\\]|^(\\begin\{(equation|align|gather|multline|eqnarray|alignat|split|[pbvBV]?matrix|cases)(\*?)\}[^]+?\\end\{\4\5\})/;
const small = /^\$(?!\$)((?:\\[^]|[^$\\\n]|\n(?![ \t]*\n))+?)\$(?!\d)|^\\\\\(([^]+?)\\\\\)/;
// Prices stay prices: what has room inside its signs must at least look like a formula.
const formula = (s: string) => /^\S(?:[^]*\S)?$/.test(s) || /[\\^_{}=<>+]/.test(s) || s.trim().length === 1;
/** KaTeX has no name for these. */
const fit = (s: string) => s.replace(/\\(begin|end)\{(?:eqnarray|multline)\*?\}/g, "\\$1{gather*}");

export { slug };

/** "python", "py" and "python3" are one language. */
const langNamed = (n: string) => (langName[n] ? n : /^i?python/.test(n) ? "python" : langOf("x." + n));

/* ── Colors for code in it: they come a moment after the words ───────────── */

const colors = new Map<string, string>();
const coming = new Set<string>();
const waiting = new Set<() => void>();
/** Calls back when code that was shown plain has its colors. */
export const onColors = (f: () => void) => {
  waiting.add(f);
  return () => void waiting.delete(f);
};
function colored(code: string, lang: string) {
  const key = lang + "\0" + code;
  const known = colors.get(key);
  if (known || coming.has(key)) return known;
  coming.add(key);
  void import("../../ide/monaco").then(async ({ ensureLang, monaco }) => {
    await ensureLang(lang);
    const html = await monaco.editor.colorize(code, lang, { tabSize: 4 });
    if (colors.size > 500) colors.clear();
    // It writes spaces that never break, and no shell or compiler takes those when they are copied.
    colors.set(key, html.replace(/<br\/>$/, "").replace(/&nbsp;|&#160;|\u00a0/g, " "));
    coming.delete(key);
    waiting.forEach((f) => f());
  });
  return undefined;
}
/** Colors that are known already: "python\0print(1)" → HTML. */
export function seed(known: Record<string, string>) {
  if (colors.size > 500) colors.clear();
  for (const [k, html] of Object.entries(known)) {
    const [lang, text] = [k.slice(0, k.indexOf("\0")), k.slice(k.indexOf("\0") + 1)];
    colors.set(langNamed(lang) + "\0" + text, html);
  }
}
/** Code as HTML, colored as soon as that can be. */
export const code = (text: string, lang: string) => (lang && lang !== "text" && colored(text, lang)) || esc(text);

const marked = new Marked({
  gfm: true,
  renderer: {
    heading({ tokens, depth, text }: Tokens.Heading) {
      return `<h${depth} data-slug="${esc(slug(text))}">${this.parser.parseInline(tokens)}</h${depth}>`;
    },
    code: ({ text, lang }: Tokens.Code) => {
      const named = langNamed((lang || "").split(/[\s,{]/)[0].toLowerCase());
      return `<pre data-lang="${esc(named)}"><code>${code(text, named)}</code></pre>`;
    },
    checkbox: ({ checked }: Tokens.Checkbox) => `<i class="check"${checked ? " data-on" : ""}></i>`,
  },
  extensions: [
    {
      name: "wide",
      level: "block",
      start: (s) => s.match(/^(?:\$\$|\\\\\[|\\begin\{)/m)?.index,
      tokenizer(s) {
        const m = wide.exec(s);
        const alone = m && /^[ \t]*(?:\n|$)/.test(s.slice(m[0].length));
        return alone ? { type: "wide", raw: m[0], text: m[1] ?? m[2] ?? m[3] } : undefined;
      },
      renderer: (t) => `<div class="math" data-tex="${esc(t.text.trim())}">${tex(fit(t.text), true)}</div>`,
    },
    {
      name: "small",
      level: "inline",
      start: (s) => {
        const i = s.search(/\$|\\\\[([]|\\begin\{/);
        return i < 0 ? undefined : i;
      },
      tokenizer(s) {
        const w = wide.exec(s);
        if (w) return { type: "small", raw: w[0], text: w[1] ?? w[2] ?? w[3], wide: true };
        const m = small.exec(s);
        const text = m ? (m[1] ?? m[2]) : "";
        return m && formula(text) ? { type: "small", raw: m[0], text, wide: false } : undefined;
      },
      renderer: (t) => `<span data-tex="${esc(t.text.trim())}">${tex(fit(t.text), t.wide)}</span>`,
    },
  ],
});

/** Markdown as HTML that is safe on this page: it comes from strangers. `picture` says where one of its pictures is. */
export function html(text: string, picture: (href: string) => string) {
  const root = DOMPurify.sanitize(marked.parse(text, { async: false }), {
    FORBID_TAGS: ["style", "form", "input", "button", "select", "textarea"],
    // KaTeX keeps a formula's source in there. Without its tags it would be read out as part of the formula.
    ADD_TAGS: ["semantics", "annotation"],
    ADD_ATTR: ["encoding"],
    ALLOWED_URI_REGEXP: /^(?:(?:https?|mailto|attachment|data):|[^a-z]|[a-z+.-]+(?:[^a-z+.\-:]|$))/i,
    RETURN_DOM_FRAGMENT: true,
  })!;
  for (const m of root.querySelectorAll("img, video, audio, source")) {
    const src = m.getAttribute("src");
    if (src) m.setAttribute("src", picture(src));
    if (src && m.tagName === "IMG") m.setAttribute("referrerpolicy", "no-referrer");
  }
  for (const t of root.querySelectorAll("table")) {
    const box = document.createElement("div");
    box.className = "table";
    t.replaceWith(box);
    box.append(t);
  }
  // GitHub's boxes: a quotation that begins with [!NOTE].
  for (const q of root.querySelectorAll("blockquote")) {
    const first = q.firstElementChild?.firstChild;
    const kind = first instanceof Text && /^\s*\[!(note|tip|important|warning|caution)\][ \t]*\n?/i.exec(first.data);
    if (!kind) continue;
    first.data = first.data.slice(kind[0].length);
    q.dataset.box = kind[1].toLowerCase();
    q.prepend(
      Object.assign(document.createElement("p"), {
        textContent: kind[1][0].toUpperCase() + kind[1].slice(1).toLowerCase(),
      }),
    );
  }
  const out = document.createElement("div");
  out.append(root);
  return out.innerHTML;
}
