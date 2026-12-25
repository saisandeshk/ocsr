// The functions, types and headings of a text. A language server knows best; until one answers, patterns do well enough.
import type * as M from "monaco-editor/editor/editor.api.js";
import { grammarOf } from "../../../shared/syntax";
import type { Doc } from "./docs.svelte";
import { ide } from "./ide.svelte";
export type Sym = { name: string; kind: string; line: number; column: number; endLine: number; depth: number };

/** The protocol's kinds of symbols, from its number 1. */
export const kinds = [
  "file",
  "module",
  "namespace",
  "package",
  "class",
  "method",
  "property",
  "field",
  "constructor",
  "enum",
  "interface",
  "function",
  "variable",
  "constant",
  "string",
  "number",
  "boolean",
  "array",
  "object",
  "key",
  "null",
  "value",
  "struct",
  "event",
  "operator",
  "type",
];
const word = "([A-Za-z_$][\\w$]*)";
const not = "(?!(?:if|for|while|switch|return|else|do|sizeof|case|goto)\\b)";
const js: [string, RegExp][] = [
  ["function", RegExp(`^\\s*(?:export\\s+)?(?:default\\s+)?(?:async\\s+)?function\\*?\\s+${word}`)],
  ["class", RegExp(`^\\s*(?:export\\s+)?(?:default\\s+)?(?:abstract\\s+)?class\\s+${word}`)],
  ["type", RegExp(`^\\s*(?:export\\s+)?(?:interface|type|enum)\\s+${word}`)],
  ["function", RegExp(`^(?:export\\s+)?const\\s+${word}\\s*=\\s*(?:async\\s*)?(?:\\([^)]*\\)|\\w+)\\s*=>`)],
  ["method", RegExp(`^\\s+(?:static\\s+|async\\s+|get\\s+|set\\s+)*${not}${word}\\s*\\([^;]*\\)\\s*\\{\\s*$`)],
];
const c: [string, RegExp][] = [
  [
    "struct",
    RegExp(
      `^\\s*(?:typedef\\s+)?(?:struct|union|enum(?:\\s+class)?|class)\\s+${word}\\s*(?:final\\s*)?(?::[^;]*)?\\{?\\s*$`,
    ),
  ],
  ["type", RegExp(`^\\}\\s*${word}\\s*;`)],
  ["constant", RegExp(`^#\\s*define\\s+${word}`)],
  ["namespace", RegExp(`^\\s*namespace\\s+${word}`)],
  [
    "function",
    RegExp(`^${not}(?:[\\w:<>,*&\\s\\[\\]]+?[\\s*&])?((?:\\w+::)*~?[A-Za-z_]\\w*)\\s*\\([^;=]*(?:\\)[^;]*|,\\s*)$`),
  ],
];
const patterns: Record<string, [string, RegExp][]> = {
  c,
  cpp: c,
  javascript: js,
  typescript: js,
  jsx: js,
  tsx: js,
  python: [
    ["class", RegExp(`^\\s*class\\s+${word}`)],
    ["function", RegExp(`^\\s*(?:async\\s+)?def\\s+${word}`)],
    ["constant", /^([A-Z][A-Z0-9_]+)\s*(?::[^=]+)?=/],
  ],
  rust: [
    [
      "function",
      RegExp(`^\\s*(?:pub(?:\\([^)]*\\))?\\s+)?(?:const\\s+|async\\s+|unsafe\\s+|extern\\s+"C"\\s+)*fn\\s+${word}`),
    ],
    ["struct", RegExp(`^\\s*(?:pub(?:\\([^)]*\\))?\\s+)?(?:struct|enum|trait|union|type|mod)\\s+${word}`)],
    ["class", /^\s*impl(?:<[^>]*>)?\s+([^{]+?)\s*\{/],
    ["function", RegExp(`^\\s*macro_rules!\\s*${word}`)],
  ],
  zig: [
    ["function", RegExp(`^\\s*(?:pub\\s+|export\\s+|inline\\s+)*fn\\s+${word}`)],
    ["struct", RegExp(`^\\s*(?:pub\\s+)?const\\s+${word}\\s*=\\s*(?:packed\\s+|extern\\s+)?(?:struct|enum|union)`)],
    ["function", /^\s*test\s+"([^"]+)"/],
  ],
  go: [
    ["function", RegExp(`^func\\s+(?:\\([^)]*\\)\\s*)?${word}`)],
    ["type", RegExp(`^type\\s+${word}`)],
  ],
  java: [
    [
      "class",
      RegExp(
        `^\\s*(?:(?:public|private|protected|static|final|abstract|sealed)\\s+)*(?:class|interface|enum|record)\\s+${word}`,
      ),
    ],
    [
      "method",
      RegExp(
        `^\\s+(?:(?:public|private|protected|static|final|abstract|synchronized)\\s+)*${not}[\\w<>\\[\\],.? ]+\\s+${word}\\s*\\([^;]*$`,
      ),
    ],
  ],
  bash: [["function", /^\s*(?:function\s+)?([\w-]+)\s*\(\)\s*\{?/]],
  make: [["function", /^([\w./%$(){}-]+(?:\s+[\w./%-]+)*)\s*:(?!=)/]],
  asm: [["function", /^([A-Za-z_][\w.$]*):/]],
  markdown: [["string", /^#{1,6}\s+(.+?)\s*#*$/]],
  sql: [
    [
      "type",
      /^\s*create\s+(?:or\s+replace\s+)?(?:temp(?:orary)?\s+)?(?:unique\s+)?(?:table|view|materialized\s+view|index|function|type|trigger)\s+(?:if\s+not\s+exists\s+)?([\w."]+)/i,
    ],
  ],
  css: [["class", /^([.#:@\w][^{]*?)\s*\{/]],
  toml: [["module", /^\[+([^\]]+)\]+/]],
  yaml: [["key", /^([\w-]+):/]],
  docker: [["module", /^FROM\s+(.+)$/i]],
};
function guess(m: M.editor.ITextModel, lang: string): Sym[] {
  const rules = patterns[lang];
  if (!rules) return [];
  const all = m.getLinesContent();
  const out: Sym[] = [];
  const open: Sym[] = [];
  const pad = (l: string) => /^\s*/.exec(l)![0].replace(/\t/g, "    ").length;
  let fence = false;
  const pads: number[] = [];
  all.forEach((l, i) => {
    if (!l.trim()) return;
    if (lang === "markdown") {
      if (/^\s*(```|~~~)/.test(l)) fence = !fence;
      if (fence) return;
    }
    const deep = lang === "markdown" ? (/^#+/.exec(l)?.[0].length ?? 99) : pad(l);
    for (const [kind, re] of rules) {
      const g = re.exec(l);
      if (!g) continue;
      while (open.length && pads[pads.length - 1] >= deep) {
        pads.pop();
        open.pop()!.endLine = i;
      }
      const s = {
        name: g[1].trim(),
        kind,
        line: i + 1,
        column: l.indexOf(g[1]) + 1,
        endLine: all.length,
        depth: open.length,
      };
      out.push(s);
      if (kind !== "constant" && kind !== "type") {
        open.push(s);
        pads.push(deep);
      }
      return;
    }
    // A closing brace at the same depth, or a line further out, ends what was open.
    if (lang !== "markdown")
      while (
        open.length &&
        (deep < pads[pads.length - 1] ||
          (deep === pads[pads.length - 1] && (/^\s*[}\])]/.test(l) || lang === "python")))
      ) {
        pads.pop();
        open.pop()!.endLine = lang === "python" ? i : i + 1;
      }
  });
  return out;
}
const cache = new WeakMap<M.editor.ITextModel, { version: number; served: boolean; list: Promise<Sym[]> }>();
/** Asks a language server when there is one, in the order of the text. */
export function symbols(d: Doc): Promise<Sym[]> {
  const m = d.model;
  const version = m.getVersionId();
  const old = cache.get(m);
  if (old?.version === version && old.served) return old.list;
  const list = (async () => {
    const [{ StandaloneServices }, { ILanguageFeaturesService }, { CancellationToken }] = await Promise.all([
      import("monaco-editor/editor/standalone/browser/standaloneServices.js"),
      import("monaco-editor/editor/common/services/languageFeatures.js"),
      import("monaco-editor/base/common/cancellation.js"),
    ]);
    for (const p of (StandaloneServices.get(ILanguageFeaturesService) as any).documentSymbolProvider.ordered(m)) {
      const r = (await Promise.race([
        Promise.resolve(p.provideDocumentSymbols(m, CancellationToken.None)).catch(() => null),
        new Promise<null>((done) => setTimeout(() => done(null), 700)),
      ])) as any[] | null;
      if (!r?.length) continue;
      const out: Sym[] = [];
      const add = (l: any[], depth: number) => {
        for (const s of l) {
          const at = s.selectionRange ?? s.range ?? s.location?.range;
          out.push({
            name: s.name,
            kind: kinds[s.kind] ?? "",
            line: at.startLineNumber,
            column: at.startColumn,
            endLine: (s.range ?? at).endLineNumber,
            depth,
          });
          if (s.children) add(s.children, depth + 1);
        }
      };
      add(r, 0);
      const c = cache.get(m);
      if (c) c.served = true;
      return out.sort((a, b) => a.line - b.line || a.depth - b.depth);
    }
    return m.isDisposed() ? [] : guess(m, grammarOf(d.lang));
  })();
  cache.set(m, { version, served: false, list });
  return list;
}
/** The symbols around a line, outermost first. */
export function around(list: Sym[], line: number) {
  const out: Sym[] = [];
  for (const s of list) {
    if (s.line > line) break;
    if (s.endLine >= line && s.endLine > s.line) {
      while (out.length && (out.at(-1)!.endLine < line || out.at(-1)!.depth >= s.depth)) out.pop();
      out.push(s);
    }
  }
  return out;
}
/** Symbols of the active text. */
export const here = async () => {
  const d = ide.tab?.doc;
  return d ? symbols(d) : [];
};
