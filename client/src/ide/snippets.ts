// Snippets: a short word and Tab. A few for every language, and the owner's own, which win.
import type * as M from "monaco-editor/editor/editor.api.js";
import { api } from "../core/api";
import { command } from "../core/commands.svelte";
import { fail } from "../core/toast.svelte";
import { ide } from "./ide.svelte";

type Set = Record<string, string>;
type Own = { text: string; list: Record<string, Set>; problem?: { line: number; text: string } };
const curly = {
  for: "for (int ${1:i} = 0; $1 < ${2:n}; $1++) {\n\t$0\n}",
  while: "while (${1:true}) {\n\t$0\n}",
  if: "if ($1) {\n\t$0\n}",
  ife: "if ($1) {\n\t$2\n} else {\n\t$0\n}",
  switch: "switch ($1) {\n\tcase $2:\n\t\t$0\n\t\tbreak;\n\tdefault:\n\t\tbreak;\n}",
};
const c: Set = {
  ...curly,
  main: "int main(int argc, char **argv) {\n\t$0\n\treturn 0;\n}",
  inc: "#include <${1:stdio.h}>",
  incl: '#include "${1:list.h}"',
  pr: 'printf("$1\\n"$2);',
  struct: "struct ${1:name} {\n\t$0\n};",
  tstruct: "typedef struct ${1:name} {\n\t$0\n} $1;",
  enum: "enum ${1:name} { $0 };",
  alloc: '${1:int} *${2:p} = malloc(${3:n} * sizeof *$2);\nif (!$2) {\n\tperror("malloc");\n\texit(1);\n}\n$0',
  guard: "#ifndef ${1:NAME}_H\n#define $1_H\n\n$0\n\n#endif",
};
const js: Set = {
  for: "for (let ${1:i} = 0; $1 < ${2:n}; $1++) {\n\t$0\n}",
  forof: "for (const ${1:x} of ${2:list}) {\n\t$0\n}",
  if: curly.if,
  ife: curly.ife,
  fn: "function ${1:name}($2) {\n\t$0\n}",
  af: "const ${1:name} = ($2) => $0;",
  class: "class ${1:Name} {\n\tconstructor($2) {\n\t\t$0\n\t}\n}",
  try: "try {\n\t$0\n} catch (e) {\n\t$1\n}",
  imp: 'import { $2 } from "${1:node:fs}";',
  log: "console.log($0);",
};
const cLike = {
  cpp: {
    ...c,
    main: "int main() {\n\t$0\n}",
    inc: "#include <${1:vector}>",
    fora: "for (const auto &${1:x} : ${2:list}) {\n\t$0\n}",
    class: "class ${1:Name} {\npublic:\n\t$1($2) {}\n\nprivate:\n\t$0\n};",
    cout: "std::cout << $1 << '\\n';",
    lambda: "[${1:&}]($2) { $0 }",
  },
  java: {
    ...curly,
    main: "public static void main(String[] args) {\n\t$0\n}",
    class: "public class ${1:Main} {\n\t$0\n}",
    sout: "System.out.println($0);",
    foreach: "for (${1:var} ${2:x} : ${3:list}) {\n\t$0\n}",
    try: "try {\n\t$0\n} catch (${1:Exception} e) {\n\t$2\n}",
  },
};
const own: Record<string, Set> = {
  c,
  ...cLike,
  javascript: js,
  typescript: { ...js, type: "type ${1:Name} = { $0 };", iface: "interface ${1:Name} {\n\t$0\n}" },
  jsx: js,
  tsx: js,
  python: {
    main: 'if __name__ == "__main__":\n\t$0',
    def: "def ${1:name}($2):\n\t$0",
    class: "class ${1:Name}:\n\tdef __init__(self$2):\n\t\t$0",
    dataclass: "@dataclass\nclass ${1:Name}:\n\t${2:x}: ${3:int}\n\t$0",
    for: "for ${1:x} in ${2:items}:\n\t$0",
    forr: "for ${1:i} in range(${2:n}):\n\t$0",
    if: "if $1:\n\t$0",
    while: "while ${1:True}:\n\t$0",
    with: "with open(${1:path}) as ${2:f}:\n\t$0",
    try: "try:\n\t$1\nexcept ${2:ValueError} as e:\n\t$0",
    test: "def test_${1:name}():\n\tassert $0",
    cell: "# %%\n$0",
  },
  rust: {
    main: "fn main() {\n\t$0\n}",
    fn: "fn ${1:name}($2)${3: -> ${4:()}} {\n\t$0\n}",
    for: "for ${1:x} in ${2:items} {\n\t$0\n}",
    if: "if $1 {\n\t$0\n}",
    iflet: "if let ${1:Some(x)} = $2 {\n\t$0\n}",
    while: "while $1 {\n\t$0\n}",
    match: "match $1 {\n\t$2 => $0,\n}",
    struct: "#[derive(Debug, Clone)]\nstruct ${1:Name} {\n\t$0\n}",
    enum: "#[derive(Debug, Clone)]\nenum ${1:Name} {\n\t$0\n}",
    impl: "impl ${1:Name} {\n\t$0\n}",
    pl: 'println!("$1"$2);',
    test: "#[cfg(test)]\nmod tests {\n\tuse super::*;\n\n\t#[test]\n\tfn ${1:works}() {\n\t\t$0\n\t}\n}",
  },
  go: {
    main: "func main() {\n\t$0\n}",
    fn: "func ${1:name}($2) $3 {\n\t$0\n}",
    err: "if err != nil {\n\treturn ${1:err}\n}\n$0",
    for: "for ${1:i} := range ${2:n} {\n\t$0\n}",
    forr: "for ${1:i}, ${2:x} := range ${3:list} {\n\t$0\n}",
    if: "if $1 {\n\t$0\n}",
    struct: "type ${1:Name} struct {\n\t$0\n}",
    test: "func Test${1:Name}(t *testing.T) {\n\t$0\n}",
    pl: "fmt.Println($0)",
  },
  zig: {
    main: "pub fn main() !void {\n\t$0\n}",
    fn: "fn ${1:name}($2) ${3:void} {\n\t$0\n}",
    for: "for (${1:items}) |${2:x}| {\n\t$0\n}",
    while: "while ($1) {\n\t$0\n}",
    if: "if ($1) {\n\t$0\n}",
    test: 'test "${1:works}" {\n\t$0\n}',
    pr: 'std.debug.print("$1\\n", .{$2});',
    imp: 'const ${1:std} = @import("$1");',
  },
  bash: {
    sh: "#!/usr/bin/env bash\nset -euo pipefail\n\n$0",
    for: "for ${1:f} in ${2:*}; do\n\t$0\ndone",
    if: "if [[ $1 ]]; then\n\t$0\nfi",
    while: "while $1; do\n\t$0\ndone",
    lines: 'while IFS= read -r ${1:line}; do\n\t$0\ndone < "${2:file}"',
    fn: "${1:name}() {\n\t$0\n}",
    case: 'case "$1" in\n\t$2) $0 ;;\n\t*) ;;\nesac',
  },
  sql: {
    sel: "select ${2:*}\nfrom ${1:table}\nwhere $0;",
    ins: "insert into ${1:table} ($2)\nvalues ($0);",
    create: "create table ${1:name} (\n\tid integer primary key,\n\t$0\n);",
    join: "join ${1:table} on ${2:a} = ${3:b}$0",
    with: "with ${1:part} as (\n\t$2\n)\nselect * from $1$0;",
  },
  make: {
    rule: "${1:target}: ${2:needs}\n\t$0",
    phony: ".PHONY: ${1:clean}\n$1:\n\t$0",
    cc: "CC = gcc\nCFLAGS = -Wall -Wextra -g\n\n${1:main}: $1.c\n\t\\$(CC) \\$(CFLAGS) -o \\$@ \\$^\n$0",
  },
  markdown: {
    code: "```${1:c}\n$0\n```",
    table: "| ${1:A} | ${2:B} |\n| --- | --- |\n| $0 | |",
    link: "[${1:text}](${2:url})$0",
    task: "- [ ] $0",
  },
  html: {
    html: '<!doctype html>\n<html lang="en">\n<head>\n\t<meta charset="utf-8" />\n\t<title>${1:Page}</title>\n</head>\n<body>\n\t$0\n</body>\n</html>',
  },
};
let mine: Own["list"] = {};
let done = false;
const load = async () => {
  mine = (await api.get<Own>("/snippets")).list;
};

/** The words that stand for a snippet in a language. */
export const snippetWords = (lang: string) => new Set(Object.keys({ ...own[lang], ...mine.all, ...mine[lang] }));
/** The editor asks the providers that fit a file best and stops at the first answer, so whoever completes a language offers these too. */
export const offerSnippets = (monaco: typeof M, files: M.languages.LanguageSelector) =>
  monaco.languages.registerCompletionItemProvider(files, {
    provideCompletionItems(m, p) {
      const w = m.getWordUntilPosition(p);
      const before = m.getLineContent(p.lineNumber).slice(0, w.startColumn - 1);
      if (!w.word || /[.>:"'#$@\w]$/.test(before)) return { suggestions: [] };
      const lang = m.getLanguageId();
      const all = { ...own[lang], ...mine.all, ...mine[lang] };
      const range = {
        startLineNumber: p.lineNumber,
        endLineNumber: p.lineNumber,
        startColumn: w.startColumn,
        endColumn: w.endColumn,
      };
      return {
        // Asked again at every letter: a snippet comes first once its whole word is there, and last until then.
        incomplete: true,
        suggestions: Object.entries(all).map(([word, body]) => ({
          label: word,
          kind: monaco.languages.CompletionItemKind.Snippet,
          sortText: word === w.word ? "!" : "~",
          detail: mine[lang]?.[word] || mine.all?.[word] ? "Your snippet" : "Snippet",
          documentation: {
            value:
              "```" +
              lang +
              "\n" +
              body
                .replace(/\$\{\d+:([^{}]*)\}/g, "$1")
                .replace(/(?<!\\)\$\d/g, "")
                .replace(/\\\$/g, "$")
                .replace(/\t/g, "    ") +
              "\n```",
          },
          insertText: body,
          insertTextRules: monaco.languages.CompletionItemInsertTextRule.InsertAsSnippet,
          range,
        })),
      };
    },
  });
/** A quote or a bracket typed over what a snippet asks for begins it. The editor would put it around the name that stands there,
 *  and the one that is typed at its end would stand there twice. What somebody has selected themselves is still put in quotes. */
export function begins(ed: M.editor.IStandaloneCodeEditor) {
  const snippet = ed.getContribution<M.editor.IEditorContribution & { isInSnippet(): boolean }>("snippetController2");
  let asked = false;
  ed.onDidChangeCursorSelection((e) => (asked = !/^(keyboard|mouse)$/.test(e.source)));
  // Not among the editor's published types.
  (ed as unknown as { onWillType: M.IEvent<string> }).onWillType((typed) => {
    if (asked && /^["'`([{]$/.test(typed) && !ed.getSelection()!.isEmpty() && snippet?.isInSnippet())
      ed.trigger("snippet", "deleteLeft", null);
  });
}
export function install(monaco: typeof M) {
  if (done) return;
  done = true;
  load().catch(() => {});
  offerSnippets(monaco, "*");
}
// Problems in the file are underlined while it is written; what parses is used at once.
async function check(r: Own) {
  const m = ide.model("ocsr:snippets");
  mine = r.problem ? mine : r.list;
  if (m)
    ide.monaco!.editor.setModelMarkers(
      m,
      "snippets",
      r.problem
        ? [
            {
              severity: 8,
              message: r.problem.text,
              startLineNumber: r.problem.line,
              endLineNumber: r.problem.line,
              startColumn: 1,
              endColumn: m.getLineMaxColumn(Math.min(r.problem.line, m.getLineCount())),
            },
          ]
        : [],
    );
}
command({
  id: "snippets.open",
  title: "Edit my snippets",
  group: "Edit",
  run: async () => {
    try {
      const r = await api.get<Own>("/snippets");
      await ide.openVirtual("ocsr:snippets", {
        title: "snippets.yaml",
        text: r.text,
        focus: true,
        save: async (text) => check(await api.put<Own>("/snippets", { text })),
      });
      await check(r);
    } catch (e) {
      fail(e);
    }
  },
});
