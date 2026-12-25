// How far in the next line begins. The editor knows brackets by itself; here is what it does not: a statement without braces after
// `if`, `for` and `else`, the labels of a switch, the words that shells and Python use in place of brackets, a recipe in a Makefile.
import type * as M from "monaco-editor";

type Rules = Pick<M.languages.LanguageConfiguration, "indentationRules" | "onEnterRules">;
/** What Enter does, by the names of the editor's own list. */
const [NONE, INDENT, BOTH, OUTDENT] = [0, 1, 2, 3] as M.languages.IndentAction[];

/** Ends inside a bracket that is still open. */
const open = String.raw`^.*(\{[^}"']*|\([^)"']*|\[[^\]"']*)$`;
/** A line that says when the next one runs, and not what is done. */
const head = String.raw`^\s*(\}\s*)?((else\s+)?if|else|for|while)\b(?!.*[;{}]\s*(\/\/.*|\/\*.*\*\/\s*)?$)`;
const plain: Rules = {
  indentationRules: { increaseIndentPattern: new RegExp(open), decreaseIndentPattern: /^\s*[}\])].*$/ },
  onEnterRules: [
    // A comment that goes on.
    {
      beforeText: /^\s*\/\*\*(?!\/)([^*]|\*(?!\/))*$/,
      afterText: /^\s*\*\/$/,
      action: { indentAction: BOTH, appendText: " * " },
    },
    {
      beforeText: /^(\t|[ ])*[ ]\*([ ]([^*]|\*(?!\/))*)?$/,
      action: { indentAction: NONE, appendText: "* " },
    },
  ],
};
const braces = (labels: boolean): Rules => ({
  indentationRules: {
    increaseIndentPattern: labels ? new RegExp(String.raw`${open}|^\s*(case\b.*|default)\s*:\s*$`) : new RegExp(open),
    // `case` stands under its `switch`, as clang-format puts it.
    decreaseIndentPattern: labels ? /^\s*([}\])].*|(case\b[^:]*|default)\s*:.*)$/ : /^\s*[}\])].*$/,
    indentNextLinePattern: new RegExp(head),
  },
  onEnterRules: [
    ...plain.onEnterRules!,
    // After the one statement that belongs to it, one is back.
    {
      previousLineText: /^\s*(\}\s*)?(((else\s+)?if|for|while)\s*\(.*\)|else)\s*(\/\/.*)?$/,
      beforeText: /^\s+(?!(if|for|while|else|do|switch)\b)[^{\s].*;\s*(\/\/.*)?$/,
      action: { indentAction: OUTDENT },
    },
  ],
});
const python: Rules = {
  onEnterRules: [
    {
      beforeText: /^\s*(?:def|class|for|if|elif|else|while|try|with|finally|except|async|match|case)\b.*:\s*(#.*)?$/,
      action: { indentAction: INDENT },
    },
    { beforeText: /^\s*(?:return|pass|break|continue|raise)\b.*$/, action: { indentAction: OUTDENT } },
  ],
};
const shell: Rules = {
  indentationRules: plain.indentationRules,
  onEnterRules: [
    // if …; then / for …; do / case … in / a pattern of a case / else
    {
      beforeText: /^\s*([^#]*(^|[\s;])(then|do|else)|case\b.*\bin|[^\s(][^()]*\))\s*(#.*)?$/,
      action: { indentAction: INDENT },
    },
    { beforeText: /^.*;;\s*$/, action: { indentAction: OUTDENT } },
  ],
};
const make: Rules = {
  onEnterRules: [{ beforeText: /^[^\s#=][^#=]*:(?!=)[^=]*$/, action: { indentAction: INDENT } }],
};
const yaml: Rules = {
  onEnterRules: [{ beforeText: /^\s*(-\s+)?[^#]*:\s*(#.*)?$/, action: { indentAction: INDENT } }],
};
export const indentation = (lang: string): Rules =>
  ({ python, bash: shell, make, yaml })[lang] ??
  (["c", "cpp"].includes(lang)
    ? braces(true)
    : ["java", "javascript", "typescript", "jsx", "tsx", "zig"].includes(lang)
      ? braces(false)
      : plain);

/* ── Words that end or go on with a block ────────────────────────────────── */

/** For each such word, the words it belongs to. */
const ends: Record<string, [word: RegExp, opens: (word: string) => RegExp][]> = {
  python: [
    [/^\s*(else|elif\b.*|except\b.*|finally)\s*:$/, (w) => (/^el/.test(w) ? /^\s*(if|elif|for|while|try|except)\b.*:/ : /^\s*(try|except|else)\b.*:/)], // prettier-ignore
  ],
  bash: [
    [/^\s*(fi|else|elif\b.*)$/, () => /^\s*(if|elif|else)\b/],
    [/^\s*(done)\b.*$/, () => /^\s*(.*\|\s*)?(for|while|until|select)\b/],
    [/^\s*(esac)$/, () => /^\s*case\b/],
  ],
};
/** Puts such a word under the one it belongs to: in Python once its colon is typed, in a shell with Enter. Only where the reader has
 *  not already moved it: it stands as far in as the line before. */
export function follow(ed: M.editor.IStandaloneCodeEditor) {
  // Every editor has it; its public type does not say so.
  type Typing = { onDidType: (f: (text: string) => void) => M.IDisposable };
  type Known = { hasAccurateTokensForLine(n: number): boolean; forceTokenization(n: number): void };
  // Where the next line begins, and whether a bracket gets its other half, the editor decides only in a line that it has colored. A
  // quick hand is faster than that. So it does it with the key, unless there is a whole file to catch up with.
  ed.onKeyDown(({ browserEvent: { key } }) => {
    if (key !== "Enter" && key.length !== 1) return;
    const known = (ed.getModel() as unknown as { tokenization?: Known } | null)?.tokenization;
    const n = ed.getPosition()?.lineNumber ?? 1;
    if (known && (n < 300 || known.hasAccurateTokensForLine(n - 30))) known.forceTokenization(n);
  });
  (ed as unknown as Typing).onDidType((typed) => {
    const model = ed.getModel();
    const lang = model?.getLanguageId() ?? "";
    const at = ed.getPosition();
    if (!ends[lang] || !model || !at || ed.getSelections()?.length !== 1) return;
    const enter = /^\r?\n/.test(typed);
    if (lang === "python" ? typed !== ":" : !enter) return;
    const n = at.lineNumber - (enter ? 1 : 0);
    const text = model.getLineContent(n).trimEnd();
    const far = (l: string) => /^\s*/.exec(l)![0].length;
    const { insertSpaces, indentSize } = model.getOptions();
    const step = insertSpaces ? " ".repeat(indentSize) : "\t";
    for (const [word, opens] of ends[lang]) {
      const w = word.exec(text)?.[1];
      if (!w) continue;
      let up = n - 1;
      while (up && !model.getLineContent(up).trim()) up--;
      const before = up ? model.getLineContent(up) : "";
      // After `;;` the editor has gone back by one already.
      if (!far(text) || far(text) !== far(before) - (/;;\s*$/.test(before) ? step.length : 0)) return;
      const mate = opens(w);
      for (; up; up--) {
        const l = model.getLineContent(up);
        if (!l.trim() || far(l) >= far(text)) continue;
        if (!mate.test(l)) return;
        const indent = /^\s*/.exec(l)![0];
        const edits = [{ range: { startLineNumber: n, startColumn: 1, endLineNumber: n, endColumn: far(text) + 1 }, text: indent }]; // prettier-ignore
        if (enter) {
          // The new line goes along: under `else` one further in, after `fi` beside it.
          const now = model.getLineContent(at.lineNumber);
          const next = indent + (/^el/.test(w) ? step : "");
          edits.push({ range: { startLineNumber: at.lineNumber, startColumn: 1, endLineNumber: at.lineNumber, endColumn: far(now) + 1 }, text: next }); // prettier-ignore
        }
        ed.executeEdits("indent", edits);
        return;
      }
      return;
    }
  });
}
