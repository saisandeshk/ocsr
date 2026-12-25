// One set of syntax rules for all code: lessons (colored on the server) and the editor (colored in the browser).
// `c` maps our token names to colors, or to `var(--s-…)` when the page supplies them.
export const tokenNames = [
  "text",
  "comment",
  "keyword",
  "type",
  "string",
  "number",
  "function",
  "variable",
  "constant",
  "meta",
  "punct",
] as const;
export type Colors = Record<(typeof tokenNames)[number], string>;
export function syntaxTheme(name: string, type: "dark" | "light", c: Colors, ui: Record<string, string> = {}) {
  const r = (scope: string[], foreground: string, fontStyle?: string) => ({
    scope,
    settings: { foreground, ...(fontStyle !== undefined ? { fontStyle } : {}) },
  });
  return {
    name,
    type,
    colors: { "editor.foreground": c.text, ...ui },
    settings: [
      { settings: { foreground: c.text } },
      r(["comment", "punctuation.definition.comment", "string.quoted.docstring"], c.comment, "italic"),
      r(
        [
          "keyword",
          "storage.modifier",
          "storage.type.modifier",
          "keyword.control",
          "keyword.operator.new",
          "keyword.operator.sizeof",
          "keyword.operator.logical.python",
          "storage.type.function",
          "storage.type.class",
          "storage.type.rust",
          "storage.type.js",
          "storage.type.ts",
          "variable.language.this",
          "variable.language.self",
        ],
        c.keyword,
      ),
      r(
        [
          "storage.type",
          "support.type",
          "entity.name.type",
          "entity.name.class",
          "entity.other.inherited-class",
          "support.class",
          "entity.name.namespace",
          "storage.type.built-in",
        ],
        c.type,
      ),
      r(["string", "string.quoted", "punctuation.definition.string", "markup.inline.raw"], c.string),
      r(
        ["constant.numeric", "constant.character.escape", "constant.other.placeholder", "keyword.other.unit"],
        c.number,
      ),
      r(
        [
          "entity.name.function",
          "support.function",
          "meta.function-call.generic",
          "entity.name.function.macro",
          "support.macro",
        ],
        c.function,
      ),
      r(
        [
          "constant.language",
          "constant.other",
          "variable.other.constant",
          "support.constant",
          "variable.other.enummember",
          "entity.name.tag",
          "support.type.property-name",
          "support.type.property-name.json",
          "variable.other.property.ini",
        ],
        c.constant,
      ),
      r(
        [
          "meta.preprocessor",
          "keyword.control.directive",
          "punctuation.definition.directive",
          "entity.name.function.preprocessor",
          "entity.name.function.decorator",
          "meta.function.decorator",
          "meta.attribute",
          "entity.other.attribute-name",
          "keyword.control.import.include",
        ],
        c.meta,
      ),
      r(["keyword.operator", "punctuation", "meta.brace"], c.punct),
      r(["variable", "variable.parameter", "variable.other"], c.variable),
      r(["markup.heading", "entity.name.section"], c.function, "bold"),
      r(["markup.bold"], c.text, "bold"),
      r(["markup.italic"], c.text, "italic"),
      r(["markup.underline.link", "string.other.link"], c.type),
      r(["markup.inserted"], c.string),
      r(["markup.deleted"], c.constant),
    ],
  };
}
/** Whose colors, brackets and snippets a language has: a notebook is worked on as Python. */
export const grammarOf = (lang: string) => (lang === "notebook" ? "python" : lang);
/** Files by name. Languages without an entry open as plain text. */
export const langOf = (path: string): string => {
  const n = path.split("/").pop()!.toLowerCase();
  const x = n.includes(".") ? n.split(".").pop()! : "";
  if (/^\/.*\/c\+\+\//.test(path)) return "cpp"; // the C++ library's own files have no ending
  return (
    (
      {
        c: "c",
        h: "c",
        cc: "cpp",
        cpp: "cpp",
        cxx: "cpp",
        hpp: "cpp",
        hh: "cpp",
        hxx: "cpp",
        tcc: "cpp",
        inl: "cpp",
        py: "python",
        pyi: "python",
        rs: "rust",
        zig: "zig",
        go: "go",
        js: "javascript",
        mjs: "javascript",
        cjs: "javascript",
        jsx: "jsx",
        ts: "typescript",
        mts: "typescript",
        cts: "typescript",
        tsx: "tsx",
        java: "java",
        sh: "bash",
        bash: "bash",
        sql: "sql",
        md: "markdown",
        json: "json",
        yaml: "yaml",
        yml: "yaml",
        toml: "toml",
        s: "asm",
        asm: "asm",
        html: "html",
        css: "css",
        mk: "make",
        cu: "cpp",
        ipynb: "notebook",
        xml: "xml",
        svelte: "svelte",
      } as Record<string, string>
    )[x] || (/^(gnu)?makefile$/.test(n) ? "make" : n === "dockerfile" ? "docker" : "text")
  );
};
export const langName: Record<string, string> = {
  c: "C",
  cpp: "C++",
  python: "Python",
  rust: "Rust",
  zig: "Zig",
  go: "Go",
  javascript: "JavaScript",
  typescript: "TypeScript",
  java: "Java",
  bash: "Shell",
  sql: "SQL",
  markdown: "Markdown",
  asm: "Assembly",
  make: "Makefile",
  json: "JSON",
  notebook: "Notebook",
  text: "Text",
};
/** Two letters for the little sign beside a file. */
export const langSign: Record<string, string> = {
  c: "C",
  cpp: "C+",
  python: "PY",
  rust: "RS",
  zig: "ZG",
  go: "GO",
  javascript: "JS",
  jsx: "JS",
  typescript: "TS",
  tsx: "TS",
  java: "JV",
  bash: "SH",
  sql: "SQ",
  markdown: "MD",
  notebook: "NB",
  asm: "AS",
  make: "MK",
  json: "{}",
  yaml: "YM",
  toml: "TM",
  html: "HT",
  css: "CS",
  docker: "DK",
};
