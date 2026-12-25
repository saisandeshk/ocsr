// What changes the text cell by cell: each of these is one edit, and one step of undo.
import type * as M from "monaco-editor/editor/editor.api.js";
import type { Cut } from "../../../../shared/cells";

type Ed = M.editor.IStandaloneCodeEditor;
type Spot = { lineNumber: number; column: number };

function put(ed: Ed, from: Spot, to: Spot, text: string) {
  const range = {
    startLineNumber: from.lineNumber,
    startColumn: from.column,
    endLineNumber: to.lineNumber,
    endColumn: to.column,
  };
  ed.pushUndoStop();
  ed.executeEdits("cells", [{ range, text, forceMoveMarkers: true }]);
  ed.pushUndoStop();
}
const endOf = (ed: Ed, line: number): Spot => ({ lineNumber: line, column: ed.getModel()!.getLineMaxColumn(line) });
const top = (c: Cut) => c.mark || c.from;
const last = (c: Cut) => Math.max(c.mark, c.to);
const lines = (ed: Ed, from: number, to: number) =>
  ed
    .getModel()!
    .getLinesContent()
    .slice(from - 1, to);

/** The way this file writes its marks: "# %%" or "#%%". */
export function markLike(ed: Ed) {
  const own = ed.getModel()!.getLinesContent().find((l) => /^# ?%%/.test(l)); // prettier-ignore
  return own && own[1] === "%" ? "#%%" : "# %%";
}
const markFor = (ed: Ed, text?: boolean) => markLike(ed) + (text ? " [markdown]" : "");

/** An empty cell after this one, or before it. Returns the line where one writes. */
export function insert(ed: Ed, at: Cut, where: "after" | "before", o: { text?: boolean; more: boolean }): number {
  const mark = markFor(ed, o.text);
  const begin = o.text ? "# " : "";
  if (where === "before") {
    put(ed, { lineNumber: top(at), column: 1 }, { lineNumber: top(at), column: 1 }, `${mark}\n${begin}\n\n`);
    return top(at) + 1;
  }
  put(ed, endOf(ed, last(at)), endOf(ed, at.end), `\n\n${mark}\n${begin}${o.more ? "\n" : ""}`);
  return last(at) + 3;
}
/** A line above the others of a cell. */
export function lead(ed: Ed, c: Cut, line: string) {
  put(ed, { lineNumber: c.from, column: 1 }, { lineNumber: c.from, column: 1 }, line + "\n");
}
/** Takes cells out that stand one after another. */
export function remove(ed: Ed, from: Cut, to: Cut) {
  const count = ed.getModel()!.getLineCount();
  if (to.end < count) return put(ed, { lineNumber: top(from), column: 1 }, { lineNumber: to.end + 1, column: 1 }, "");
  // The last one takes the empty lines before it along.
  let line = top(from) - 1;
  while (line > 0 && !ed.getModel()!.getLineContent(line).trim()) line--;
  put(ed, line > 0 ? endOf(ed, line) : { lineNumber: 1, column: 1 }, endOf(ed, count), line > 0 ? "\n" : "");
}
/** Two cells, one after the other, change places. */
export function swap(ed: Ed, a: Cut, b: Cut) {
  const text = [lines(ed, top(b), last(b)), [""], lines(ed, top(a), last(a))].flat().join("\n");
  put(ed, { lineNumber: top(a), column: 1 }, endOf(ed, last(b)), text);
  return { a: top(a) + last(b) - top(b) + 2, b: top(a) };
}
/** What follows the cursor becomes a cell of its own. */
export function split(ed: Ed, c: Cut) {
  const model = ed.getModel()!;
  const at = ed.getPosition()!;
  const before = model.getLineContent(at.lineNumber).slice(0, at.column - 1);
  const from = before.trim() ? at : { lineNumber: at.lineNumber, column: 1 };
  put(ed, from, from, `${before.trim() ? "\n" : ""}\n${markFor(ed, c.kind === "text")}\n`);
  return from.lineNumber + (before.trim() ? 3 : 2);
}
/** Code becomes text, text becomes code. `source` is what is in it without comment signs. */
export function turn(ed: Ed, c: Cut, source: string) {
  const mark = c.mark ? lines(ed, c.mark, c.mark)[0].trimEnd() : "";
  const old = /^# ?%%/.test(mark) ? mark : markLike(ed);
  const text = c.kind === "code";
  const body = source.split("\n").map((l) => (text ? (l ? "# " + l : "#") : l));
  const head = text ? old + " [markdown]" : old.replace(/[ \t]*\[(markdown|md|raw)\]/i, "");
  put(ed, { lineNumber: top(c), column: 1 }, endOf(ed, last(c)), [head, ...(source ? body : [""])].join("\n"));
}
