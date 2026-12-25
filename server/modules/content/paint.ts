// Code in color, with the editor's own grammars, engine and rules, so that a lesson's code and the reader's look the same.
import { createHighlighterCore, type HighlighterCore } from "shiki/core";
import { createJavaScriptRegexEngine } from "shiki/engine/javascript";
import { langName, syntaxTheme, tokenNames, type Colors } from "../../../shared/syntax.ts";
import { esc } from "./markdown.ts";

/** Names the sources use for a language → [grammar, label]. Without a grammar the text stays plain. */
const NAMES: Record<string, [string, string?]> = {
  c: ["c"],
  h: ["c"],
  cpp: ["cpp"],
  "c++": ["cpp"],
  cc: ["cpp"],
  python: ["python"],
  py: ["python"],
  python3: ["python"],
  pycon: ["python"],
  bash: ["bash"],
  sh: ["bash"],
  shell: ["bash"],
  zsh: ["bash"],
  console: ["shellsession", "Terminal"],
  sql: ["sql"],
  rust: ["rust"],
  zig: ["zig"],
  go: ["go"],
  javascript: ["javascript"],
  js: ["javascript"],
  typescript: ["typescript"],
  ts: ["typescript"],
  jsx: ["jsx", "JSX"],
  tsx: ["tsx", "TSX"],
  java: ["java"],
  asm: ["asm"],
  nasm: ["asm"],
  json: ["json"],
  markdown: ["markdown"],
  md: ["markdown"],
  makefile: ["make"],
  make: ["make"],
  yaml: ["yaml", "YAML"],
  toml: ["toml", "TOML"],
  ini: ["ini", "INI"],
  html: ["html", "HTML"],
  css: ["css", "CSS"],
  xml: ["xml", "XML"],
  diff: ["diff", "Diff"],
  dockerfile: ["docker", "Dockerfile"],
  http: ["http", "HTTP"],
  cuda: ["cpp", "CUDA"],
  protobuf: ["proto", "Protocol Buffers"],
  proto: ["proto", "Protocol Buffers"],
  lua: ["lua", "Lua"],
  graphql: ["graphql", "GraphQL"],
  cypher: ["cypher", "Cypher"],
  nginx: ["nginx", "nginx"],
  tla: ["", "TLA+"],
  mermaid: ["mermaid", "Mermaid"],
  csv: ["", "CSV"],
  bibtex: ["", "BibTeX"],
  latex: ["latex", "LaTeX"],
  r: ["r", "R"],
  kotlin: ["kotlin", "Kotlin"],
  swift: ["swift", "Swift"],
};
export const label = (lang: string) =>
  NAMES[lang]?.[1] ??
  langName[NAMES[lang]?.[0]] ??
  (["", "text", "txt", "plaintext"].includes(lang)
    ? "Text"
    : lang.length < 5
      ? lang.toUpperCase()
      : lang[0].toUpperCase() + lang.slice(1));
/** The language as the desk names it (`Lang`), where it has one. */
export const langId = (lang: string) =>
  NAMES[lang]?.[0] && langName[NAMES[lang][0]]
    ? NAMES[lang][0]
    : ["", "txt", "plaintext"].includes(lang)
      ? "text"
      : lang;

let core: Promise<HighlighterCore> | undefined;
let now: HighlighterCore | undefined;
const got = new Map<string, Promise<void>>();
const theme = syntaxTheme("ocsr", "dark", Object.fromEntries(tokenNames.map((n) => [n, `var(--s-${n})`])) as Colors);
/** Loads the grammars a document needs. After this, `paint` answers at once. */
export async function ready(langs: Iterable<string>) {
  now = await (core ??= createHighlighterCore({
    themes: [theme as any],
    langs: [],
    engine: createJavaScriptRegexEngine({ forgiving: true }),
  }));
  await Promise.all(
    [...new Set([...langs].map((l) => NAMES[l]?.[0]).filter(Boolean))].map(
      (g) =>
        got.get(g!) ??
        (got.set(
          g!,
          // Python with what people write in notebooks besides it, as in the editor.
          (g === "python" ? import("../../../shared/magics.ts") : import(`shiki/langs/${g}.mjs`)).then((m) =>
            now!.loadLanguage(m.default),
          ),
        ),
        got.get(g!)),
    ),
  );
}

/** The code as HTML. Colors are `var(--s-…)`, so they follow the theme. */
export function paint(code: string, lang: string): string {
  const g = NAMES[lang]?.[0];
  if (!g || !now || !now.getLoadedLanguages().includes(g)) return esc(code);
  let html = "";
  let style = "";
  let text = "";
  const flush = () => {
    if (text) html += style ? `<span style="${style}">${esc(text)}</span>` : esc(text);
    text = "";
  };
  now.codeToTokensBase(code, { lang: g, theme: "ocsr" }).forEach((line, i) => {
    if (i) text += "\n";
    for (const t of line) {
      const f = t.fontStyle || 0;
      const next = [
        t.color && t.color !== "var(--s-text)" ? `color:${t.color}` : "",
        f > 0 && f & 1 ? "font-style:italic" : "",
        f > 0 && f & 2 ? "font-weight:600" : "",
      ]
        .filter(Boolean)
        .join(";");
      if (next !== style && t.content.trim()) {
        const gap = /\s*$/.exec(text)![0];
        if (style) text = text.slice(0, text.length - gap.length);
        flush();
        if (style) html += gap;
        style = next;
      }
      text += t.content;
    }
  });
  flush();
  return html;
}
