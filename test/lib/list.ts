// What Monaco makes of a server's answer while a name is typed: its own code puts the list in order, without a window around it.
import { FuzzyScoreOptions } from "monaco-editor/base/common/filters.js";
import { CompletionModel, LineContext } from "monaco-editor/editor/contrib/suggest/browser/completionModel.js";
import { suggestions } from "../../client/src/features/languages/convert.ts";

const snippets = "main def class dataclass for forr if while with try test cell".split(" ");
/** The words within the innermost brackets go before others. */
function nearby(before: string, after: string) {
  if (!after) return new Set<string>();
  let deep = 0;
  for (let i = before.length - 1; i >= 0; i--) {
    if (")]}".includes(before[i])) deep++;
    else if ("([{".includes(before[i]) && !deep--) return new Set(before.slice(i + 1).match(/\w+/g));
  }
  return new Set<string>();
}
/** The list for a word between two parts of a text. */
export function listed(
  r: any,
  { before, after }: { before: string; after: string },
  typed: string,
  language = "python",
) {
  const line = before.split("\n").length;
  const start = before.length - before.lastIndexOf("\n");
  const position = { lineNumber: line, column: start + typed.length };
  const model: any = {
    getWordUntilPosition: () => ({ word: typed, startColumn: start }),
    getWordAtPosition: () => null,
    getLanguageId: () => language,
    getLineContent: () => before.slice(before.lastIndexOf("\n") + 1) + typed,
  };
  const theirs = suggestions(r, model, position, () => undefined);
  const word = { startLineNumber: line, startColumn: start, endLineNumber: line, endColumn: position.column };
  const ours = { incomplete: true, suggestions: language !== "python" || /[@.\w]$/.test(before) ? [] : snippets.map((label) => ({ label, kind: 28, insertText: label, range: word, sortText: label === typed ? "!" : "~" })) }; // prettier-ignore
  const items = [theirs, ours].flatMap((container) =>
    container.suggestions.map((completion: any) => {
      const textLabel: string = completion.label.label ?? completion.label;
      const from = completion.range.insert ?? completion.range;
      return {
        ...{ completion, container, provider: container, textLabel, position, labelLow: textLabel.toLowerCase() },
        sortTextLow: completion.sortText?.toLowerCase(),
        filterTextLow: completion.filterText?.toLowerCase(),
        editStart: { lineNumber: line, column: from.startColumn },
      };
    }),
  );
  const by = (x: any) => x.sortTextLow ?? "￿";
  const less = (a: string | number, b: string | number) => (a < b ? -1 : a > b ? 1 : 0);
  items.sort((a, b) => less(by(a), by(b)) || less(a.textLabel, b.textLabel) || a.completion.kind - b.completion.kind);
  const near = nearby(before, after);
  const distance = { distance: (_: unknown, c: any) => (near.has(c.label.label ?? c.label) && c.kind !== 17 ? 0 : 2 << 20) }; // prettier-ignore
  const list = new CompletionModel(items, position.column, new LineContext("", 0), distance, { filterGraceful: true }, "inline", { ...FuzzyScoreOptions.default, firstMatchCanBeWeak: false }); // prettier-ignore
  return { list, column: position.column, whole: !theirs.incomplete };
}
/** What a suggestion brings besides its name: a line with an import, or the module in front of it, as in `np.linspace`. */
export const brings = ({ completion: c, textLabel }: any): string =>
  (c.additionalTextEdits ?? []).map((e: any) => e.text.trim()).join("; ") ||
  (c.insertText.endsWith("." + textLabel) ? c.insertText : "");
