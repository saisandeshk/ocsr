// Between the language server protocol's words and Monaco's. Lines and columns count from 0 there and from 1 here.
import type * as M from "monaco-editor/editor/editor.api.js";
import type { Whose } from "../../../../shared/lsp.ts";
import { foreign } from "../../../../shared/ordinary.ts";
import type { Problem, Severity } from "../../../../shared/types";

type Model = M.editor.ITextModel;
export const range = (r: any): M.IRange => ({
  startLineNumber: r.start.line + 1,
  startColumn: r.start.character + 1,
  endLineNumber: r.end.line + 1,
  endColumn: r.end.character + 1,
});
export const place = (p: M.IPosition) => ({ line: p.lineNumber - 1, character: p.column - 1 });
export const stretch = (r: M.IRange) => ({
  start: { line: r.startLineNumber - 1, character: r.startColumn - 1 },
  end: { line: r.endLineNumber - 1, character: r.endColumn - 1 },
});
export const edit = (e: any) => ({ range: range(e.range), text: e.newText as string });
export const at = (m: Model, p: M.IPosition) => ({ textDocument: { uri: m.uri.toString() }, position: place(p) });

/** Text with or without markup. Examples in it take the colors of the file you are in: clangd calls C "cpp", TypeScript calls JavaScript "typescript". */
export function prose(c: any, lang: string): M.IMarkdownString {
  if (Array.isArray(c))
    return {
      value: c
        .map((x) => prose(x, lang).value)
        .filter(Boolean)
        .join("\n\n"),
    };
  if (c?.language) c = { kind: "markdown", value: "```" + c.language + "\n" + c.value + "\n```" };
  const v: string = (typeof c === "string" ? c : c?.value) || "";
  if (c?.kind === "plaintext") return { value: v.replace(/[\\`*_{}[\]()#+\-.!<>|~]/g, "\\$&").replace(/\n/g, "  \n") };
  return { value: v.trim().replace(/^```(cpp|c|typescript|ts|js|javascript)$/gm, "```" + lang) };
}

/* ── Completion ──────────────────────────────────────────────────────────── */

/** What a suggestion is, as it stands in a program: servers give its name in one place and the rest in another. */
export function shape(i: any, lang: string): string {
  const detail: string = i.detail?.trim() ?? "";
  const label: string = i.label.trim();
  if (!detail || i.kind === 17 || i.kind === 19) return ""; // a file or a folder is what its name says
  const name = /[\w$]+(?:::\w+)*!?/.exec(label)?.[0] ?? label;
  if (/^(func|fn)\s*[(<]/.test(detail)) return detail.replace(/^(func|fn)\s*/, `$1 ${name}`);
  if (!/^(c|cpp)$/.test(lang)) return detail;
  const whole = label + (i.labelDetails?.detail ?? "");
  const ways = /^\[(\d+) overloads\]$/.exec(detail)?.[1];
  return ways ? `${whole} // in ${ways} ways` : `${detail}${/[*&]$/.test(detail) ? "" : " "}${whole}`;
}
/** What stands beside the list: that, in the colors of the language, and what is said about it. */
export function beside(i: any, lang: string): M.IMarkdownString | undefined {
  const said = i.documentation ? prose(i.documentation, lang).value : "";
  const is = shape(i, lang);
  if (!is || said.startsWith("```")) return said ? { value: said } : undefined;
  // Where it would come from is said in words: "Add import from "react"".
  const [, words = "", rest = is] = /^((?:Add|Update|Change) [^\n]*)\n?([^]*)$/.exec(is) ?? [];
  const code = rest && "```" + lang + "\n" + rest + "\n```";
  return { value: [words, code, said].filter(Boolean).join("\n\n---\n") };
}

const kinds = [18, 18, 0, 1, 2, 3, 4, 5, 7, 8, 9, 12, 13, 15, 17, 28, 19, 20, 21, 23, 16, 14, 6, 10, 11, 24];
const spans = (e: any) => (e.insert ? { insert: range(e.insert), replace: range(e.replace) } : range(e.range || e));
/** Monaco keeps the item it was given, so the original travels along for the moment it is resolved. */
export type Suggestion = M.languages.CompletionItem & { lsp: any; lang: string; whose?: Whose };
/** What changes another line than the one that is written brings an import, or a header. Behind `np.` or `std::` all do, and are meant. */
const brings = (i: any, line: number) => !!i.additionalTextEdits?.some((e: any) => e.range.start.line !== line);
export function suggestions(
  r: any,
  m: Model,
  p: M.IPosition,
  command: (c: any) => M.languages.Command | undefined,
): M.languages.CompletionList {
  const items: any[] = Array.isArray(r) ? r : r?.items || [];
  const base = r?.itemDefaults || {};
  const before = m.getWordUntilPosition(p);
  const line = { startLineNumber: p.lineNumber, startColumn: before.startColumn, endLineNumber: p.lineNumber };
  const word = {
    insert: { ...line, endColumn: p.column },
    replace: { ...line, endColumn: Math.max(p.column, m.getWordAtPosition(p)?.endColumn ?? 0) },
  };
  const named = /([^.]\.|::|->)$/.test(m.getLineContent(p.lineNumber).slice(0, before.startColumn - 1));
  return {
    incomplete: !!r?.isIncomplete,
    suggestions: items.map((i): Suggestion => {
      const label = i.label.trim();
      const snippet = (i.insertTextFormat ?? base.insertTextFormat) === 2;
      const text = i.textEdit?.newText ?? (base.editRange && i.textEditText) ?? i.insertText ?? label;
      return {
        lsp: base.data !== undefined && i.data === undefined ? { ...i, data: base.data } : i,
        lang: m.getLanguageId(),
        whose: i.whose ?? (!named && brings(i, p.lineNumber - 1) ? foreign(i.filterText ?? label) : undefined),
        label: i.labelDetails ? { label, ...i.labelDetails } : label,
        kind: kinds[i.kind || 1],
        insertText: text,
        insertTextRules: snippet ? 4 : 0,
        range: i.textEdit ? spans(i.textEdit) : base.editRange ? spans(base.editRange) : word,
        documentation: beside(i, m.getLanguageId()),
        sortText: i.sortText,
        filterText: i.filterText,
        preselect: i.preselect,
        tags: i.tags || (i.deprecated ? [1] : undefined),
        commitCharacters: i.commitCharacters || base.commitCharacters,
        additionalTextEdits: i.additionalTextEdits?.map(edit),
        command: i.command && command(i.command),
      };
    }),
  };
}

/* ── Problems ────────────────────────────────────────────────────────────── */

const levels = [8, 8, 4, 2, 1];
const names: Severity[] = ["error", "error", "warning", "info", "hint"];
const code = (d: any) => (d.code === undefined ? undefined : String(d.code?.value ?? d.code));
export const marker = (d: any, uri: (u: string) => M.Uri): M.editor.IMarkerData => ({
  ...range(d.at || d.range),
  severity: levels[d.severity || 1],
  message: d.message,
  source: d.source,
  code: d.codeDescription?.href ? { value: code(d) || "about", target: uri(d.codeDescription.href) } : code(d),
  tags: d.tags,
  relatedInformation: d.relatedInformation?.map((r: any) => ({
    ...range(r.location.range),
    resource: uri(r.location.uri),
    message: r.message,
  })),
});
export const problem = (d: any, path: string, server: string, pathOf: (uri: string) => string): Problem => {
  const at = range(d.at || d.range);
  return {
    path,
    line: at.startLineNumber,
    column: at.startColumn,
    endLine: at.endLineNumber,
    endColumn: at.endColumn,
    severity: names[d.severity || 1],
    message: d.message,
    source: d.source || server,
    code: code(d),
    notes: d.relatedInformation?.map((r: any) => {
      const { startLineNumber: line, startColumn: column } = range(r.location.range);
      return { message: r.message, path: pathOf(r.location.uri), line, column };
    }),
  };
};

/* ── Symbols and places ──────────────────────────────────────────────────── */

export const symbol = (s: any): M.languages.DocumentSymbol => ({
  name: s.name || "(no name)",
  detail: s.detail || "",
  kind: s.kind - 1,
  tags: s.tags || [],
  containerName: s.containerName,
  range: range(s.range || s.location.range),
  selectionRange: range(s.selectionRange || s.location.range),
  children: s.children?.map(symbol),
});
/** Definitions and the like, which come as places or as links. */
export const links = (r: any, uri: (u: string) => M.Uri): M.languages.LocationLink[] =>
  [r]
    .flat()
    .filter(Boolean)
    .map((l) =>
      l.targetUri
        ? {
            originSelectionRange: l.originSelectionRange && range(l.originSelectionRange),
            uri: uri(l.targetUri),
            range: range(l.targetRange),
            targetSelectionRange: range(l.targetSelectionRange),
          }
        : { uri: uri(l.uri), range: range(l.range) },
    );

/* ── Colors ──────────────────────────────────────────────────────────────── */

// The server knows what a name is; our theme knows scopes of the grammars. What the grammar already gets right is left to it.
const scopes = [
  "entity.name.type",
  "entity.name.namespace",
  "entity.name.function",
  "entity.name.function.preprocessor",
  "variable.other.enummember",
  "variable",
  "entity.name.function.decorator",
  "comment",
];
export const legend = { tokenTypes: scopes, tokenModifiers: [] };
const meaning: Record<string, number> = {
  type: 0,
  class: 0,
  enum: 0,
  interface: 0,
  struct: 0,
  typeParameter: 0,
  concept: 0,
  union: 0,
  typeAlias: 0,
  builtinType: 0,
  namespace: 1,
  function: 2,
  method: 2,
  procMacro: 2,
  macro: 2,
  macroBang: 2,
  enumMember: 4,
  const: 4,
  constParameter: 4,
  static: 4,
  variable: 5,
  parameter: 5,
  property: 5,
  decorator: 6,
  attribute: 6,
  derive: 6,
  deriveHelper: 6,
  builtinAttribute: 6,
  attributeBracket: 6,
  toolModule: 6,
};
/** Each of a server's token types as one of our scopes, or -1. In C a macro is worth telling from a function, and what the preprocessor left out is marked as a comment. */
export const palette = (types: string[], server: string) =>
  types.map((t) =>
    server === "clangd" && t === "macro" ? 3 : server === "clangd" && t === "comment" ? 7 : (meaning[t] ?? -1),
  );
export function recolor(data: ArrayLike<number>, map: number[]) {
  const out: number[] = [];
  let line = 0;
  let col = 0;
  let l = 0;
  let c = 0;
  for (let i = 0; i < data.length; i += 5) {
    if (data[i]) {
      line += data[i];
      col = data[i + 1];
    } else col += data[i + 1];
    const t = map[data[i + 3]] ?? -1;
    if (t < 0) continue;
    out.push(line - l, line === l ? col - c : col, data[i + 2], t, 0);
    l = line;
    c = col;
  }
  return new Uint32Array(out);
}
