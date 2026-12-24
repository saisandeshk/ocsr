// Markdown as a tree. The parser is the one VS Code's preview uses, with the same rules for math, so a text means
// here what its author saw. Raw HTML becomes part of the tree or plain text, never raw output: whatever a source
// holds, the page stays well formed and nothing in it can run.
import MarkdownIt from "markdown-it";
import type { StateBlock, StateInline, Token } from "markdown-it";

export type Cell = { kids: Token[]; align: string };
export type Node =
  | { t: "head"; level: number; raw: string; kids: Token[] }
  | { t: "text"; raw: string; kids: Token[] }
  | { t: "list"; ordered: boolean; start: number; items: Node[][] }
  | { t: "quote"; kids: Node[] }
  | { t: "fence"; info: string; text: string }
  | { t: "math"; tex: string }
  | { t: "table"; head: Cell[]; rows: Cell[][] }
  | { t: "details"; summary: Token[]; kids: Node[] }
  | { t: "rule" };

const escaped = (s: string, i: number) => {
  let n = 0;
  while (s[--i] === "\\") n++;
  return n % 2 === 1;
};
const digit = (c: string | undefined) => !!c && c >= "0" && c <= "9";
const space = (c: string | undefined) => !c || /\s/.test(c);

// $…$ and $$…$$ inside a line: no space just inside the dollars and no digit just outside, so prices stay prices.
function mathInline(state: StateInline, silent: boolean) {
  const { src, pos } = state;
  if (src[pos] !== "$" || escaped(src, pos) || digit(src[pos - 1])) return false;
  const wide = src[pos + 1] === "$" ? 2 : 1;
  let end = pos + wide;
  for (;;) {
    end = src.indexOf("$", end);
    if (end < 0) return false;
    if (!escaped(src, end) && (wide === 1 || src[end + 1] === "$")) break;
    end++;
  }
  const tex = src.slice(pos + wide, end);
  if (!tex.trim() || (wide === 1 && (space(tex[0]) || space(tex.at(-1)))) || digit(src[end + wide])) return false;
  if (!silent) {
    const t = state.push(wide === 2 ? "math_display" : "math_inline", "", 0);
    t.content = tex;
  }
  state.pos = end + wide;
  return true;
}
// $$ at the start of a line, up to the line that ends with $$.
function mathBlock(state: StateBlock, start: number, last: number, silent: boolean) {
  const line = (n: number) => state.src.slice(state.bMarks[n] + state.tShift[n], state.eMarks[n]);
  if (state.sCount[start] - state.blkIndent >= 4 || !line(start).startsWith("$$")) return false;
  let end = start;
  const first = line(start).slice(2).trimEnd();
  if (!(first.length > 2 && first.endsWith("$$") && !escaped(first, first.length - 2))) {
    if (first.includes("$$")) return false;
    do {
      end++;
      if (end >= last || (state.sCount[end] < state.blkIndent && !state.isEmpty(end))) return false;
    } while (!line(end).trimEnd().endsWith("$$"));
  }
  if (silent) return true;
  const t = state.push("math_block", "", 0);
  t.content = (
    end === start ? first : [first, ...Array.from({ length: end - start }, (_, i) => line(start + 1 + i))].join("\n")
  )
    .trimEnd()
    .replace(/\$\$$/, "")
    .trim();
  t.block = true;
  t.map = [start, end + 1];
  state.line = end + 1;
  return true;
}

const md = new MarkdownIt("commonmark", { html: true }).enable(["table", "strikethrough"]).disable("lheading");
md.inline.ruler.before("escape", "math", mathInline);
md.block.ruler.before("fence", "math", mathBlock, { alt: ["paragraph", "reference", "blockquote", "list"] });

/** The parts of a line. `**` and the like leave empty pieces of text around them; without those, the first piece is what the reader sees first. */
export const inline = (text: string, env: Record<string, unknown> = {}): Token[] =>
  trim(md.parseInline(text, env)[0]?.children);
const trim = (kids: Token[] | null | undefined) => (kids || []).filter((k) => k.type !== "text" || k.content);

const PHRASING = new Set([
  "sub",
  "sup",
  "br",
  "kbd",
  "b",
  "strong",
  "i",
  "em",
  "u",
  "s",
  "del",
  "ins",
  "mark",
  "small",
  "code",
  "q",
  "cite",
]);
const BLOCK = new Set([
  "p",
  "div",
  "section",
  "center",
  "summary",
  "details",
  "blockquote",
  "ul",
  "ol",
  "li",
  "hr",
  "h1",
  "h2",
  "h3",
  "h4",
  "h5",
  "h6",
]);
const GONE = new Set([
  "script",
  "style",
  "button",
  "canvas",
  "label",
  "input",
  "select",
  "textarea",
  "iframe",
  "object",
  "embed",
  "form",
  "svg",
  "template",
  "noscript",
  "video",
  "audio",
]);
const TAG = /<!--[\s\S]*?(?:-->|$)|<(\/?)([a-zA-Z][\w-]*)((?:"[^"]*"|'[^']*'|[^>"'])*)>/g;

type Box = { kids: Node[]; node?: Node; tag?: string };
export function parse(text: string, env: Record<string, unknown> = {}): Node[] {
  const root: Box = { kids: [] };
  const stack = [root];
  let gone = "";
  let summary: string | null = null;
  const top = () => stack.at(-1)!;
  const put = (n: Node) => {
    top().kids.push(n);
    return n;
  };
  const words = (raw: string) => {
    if (raw.trim()) {
      const kids = inline(raw.trim(), env);
      put({ t: "text", raw: raw.trim(), kids });
    }
  };
  function html(source: string) {
    let at = 0;
    let buffer = "";
    const flush = () => {
      if (summary !== null) summary += buffer;
      else words(buffer);
      buffer = "";
    };
    for (const m of source.matchAll(TAG)) {
      if (!gone) buffer += source.slice(at, m.index);
      at = m.index + m[0].length;
      const tag = m[2]?.toLowerCase();
      const close = m[1] === "/";
      if (!tag) continue; // a comment
      if (gone) {
        if (close && tag === gone) gone = "";
        continue;
      }
      if (GONE.has(tag)) {
        if (!close && tag !== "input" && tag !== "embed" && !m[3].endsWith("/")) gone = tag;
        continue;
      }
      if (!BLOCK.has(tag)) {
        buffer += PHRASING.has(tag) ? `<${m[1]}${tag}>` : m[0].replace("<", "&lt;");
        continue;
      }
      flush();
      if (tag === "details" && !close) stack.push({ kids: [], node: { t: "details", summary: [], kids: [] }, tag });
      else if (tag === "details") {
        if (top().tag === "details") pop();
      } else if (tag === "summary" && !close) summary = "";
      else if (tag === "summary") {
        const d = top().node;
        if (d?.t === "details") d.summary = inline(summary?.trim() || "", env);
        summary = null;
      }
    }
    if (!gone) buffer += source.slice(at);
    flush();
  }
  function pop() {
    const b = stack.pop()!;
    if (b.node?.t === "details") {
      b.node.kids = b.kids;
      put(b.node);
    }
    return b.kids;
  }
  // `char **"` in a bold line is a type in quotes, not the start of more bold.
  const tokens = md.parse(text.replace(/\b(char|int|void) \*\*(?=")/g, "$1 \\*\\*"), env);
  const marks: { box: Box; node: any }[] = [];
  const open = (node: any) => {
    const box: Box = { kids: [] };
    stack.push(box);
    marks.push({ box, node });
  };
  // Closing a list item, a quotation or the document also closes any <details> left open inside it.
  const close = () => {
    const { box, node } = marks.pop()!;
    while (top() !== box) pop();
    stack.pop();
    summary = null;
    gone = "";
    return { kids: box.kids, node };
  };
  let table: { head: Cell[]; rows: Cell[][] } | null = null;
  let row: Cell[] = [];
  for (let i = 0; i < tokens.length; i++) {
    const k = tokens[i];
    switch (k.type) {
      case "heading_open":
        put({ t: "head", level: Number(k.tag[1]), raw: tokens[i + 1].content, kids: trim(tokens[i + 1].children) });
        i += 2;
        break;
      case "paragraph_open":
        put({ t: "text", raw: tokens[i + 1].content, kids: trim(tokens[i + 1].children) });
        i += 2;
        break;
      case "bullet_list_open":
      case "ordered_list_open":
        put({ t: "list", ordered: k.type[0] === "o", start: Number(k.attrGet("start") ?? 1), items: [] });
        marks.push({ box: top(), node: top().kids.at(-1) });
        break;
      case "bullet_list_close":
      case "ordered_list_close":
        marks.pop();
        break;
      case "list_item_open":
        open(marks.at(-1)!.node);
        break;
      case "list_item_close": {
        const { kids, node } = close();
        node.items.push(kids);
        break;
      }
      case "blockquote_open":
        open(null);
        break;
      case "blockquote_close":
        put({ t: "quote", kids: close().kids });
        break;
      case "fence":
        put({ t: "fence", info: k.info.trim(), text: k.content.replace(/\n$/, "") });
        break;
      case "code_block":
        put({ t: "fence", info: "text", text: k.content.replace(/\n$/, "") });
        break;
      case "math_block":
        put({ t: "math", tex: k.content });
        break;
      case "hr":
        put({ t: "rule" });
        break;
      case "html_block":
        html(k.content);
        break;
      case "table_open":
        table = { head: [], rows: [] };
        break;
      case "table_close":
        put({ t: "table", ...table! });
        table = null;
        break;
      case "tr_open":
        row = [];
        break;
      case "tr_close":
        if (tokens[i - 1].type === "th_close") table!.head = row;
        else table!.rows.push(row);
        break;
      case "th_open":
      case "td_open":
        row.push({
          kids: trim(tokens[i + 1].children),
          align: /text-align:(\w+)/.exec(String(k.attrGet("style")))?.[1] ?? "",
        });
        i++;
        break;
    }
  }
  while (stack.length > 1) pop();
  return root.kids;
}

/** A fence's info string: the language, then flags and name=value pairs, quoted like a shell command. */
export function parseInfo(info: string): { lang: string; attrs: Record<string, string> } {
  const words = [...info.matchAll(/(?:[^\s"']|"(?:\\.|[^"\\])*"|'[^']*')+/g)].map((m) =>
    m[0].replace(/"((?:\\.|[^"\\])*)"|'([^']*)'/g, (_, a, b) =>
      a !== undefined ? a.replace(/\\(["\\$`])/g, "$1") : b,
    ),
  );
  return {
    lang: (words[0] || "").toLowerCase(),
    attrs: Object.fromEntries(
      words.slice(1).map((w) => {
        const i = w.indexOf("=");
        return i < 0 ? [w, ""] : [w.slice(0, i), w.slice(i + 1)];
      }),
    ),
  };
}

export const esc = (s: string) =>
  s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);
/** What a line says, without its markup. Formulas keep their TeX. */
export const plain = (kids: Token[]): string =>
  kids
    .map((k) =>
      k.type === "softbreak" || k.type === "hardbreak"
        ? " "
        : k.type === "image"
          ? plain(k.children || []) || k.content
          : /^(text|code_inline|math_\w+)$/.test(k.type)
            ? k.content
            : "",
    )
    .join("")
    .replace(/\s+/g, " ")
    .trim();
export const phrasing = (tag: string) => PHRASING.has(tag);
/** Every node, outside in, in reading order. */
export function* walk(nodes: Node[]): Generator<Node> {
  for (const n of nodes) {
    yield n;
    if (n.t === "list") for (const i of n.items) yield* walk(i);
    else if (n.t === "quote" || n.t === "details") yield* walk(n.kids);
  }
}
