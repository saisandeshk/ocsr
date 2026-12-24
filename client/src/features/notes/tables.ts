// Tables from the keyboard: Tab goes from cell to cell and makes a new row at the end, Enter adds a row, Enter in an empty row leaves.
import { syntaxTree } from "@codemirror/language";
import { EditorSelection, type EditorState } from "@codemirror/state";
import type { EditorView } from "@codemirror/view";

/** The words of each cell of a row, as places in its line. */
export function cellsOf(line: string) {
  const out: { from: number; to: number }[] = [];
  let at = /^\s*\|?/.exec(line)![0].length;
  for (let i = at; i <= line.length; i++) {
    if (i < line.length && (line[i] !== "|" || line[i - 1] === "\\")) continue;
    if (i === line.length && !line.slice(at).trim()) break;
    const text = line.slice(at, i);
    const pad = /^\s*/.exec(text)![0].length;
    out.push(
      text.trim()
        ? { from: at + pad, to: at + text.trimEnd().length }
        : { from: at + Math.min(1, text.length), to: at + Math.min(1, text.length) },
    );
    at = i + 1;
  }
  return out;
}
function tableAt(state: EditorState) {
  for (let n = syntaxTree(state).resolveInner(state.selection.main.head, -1), k = 0; n && k < 12; n = n.parent!, k++)
    if (n.name === "Table") return { first: state.doc.lineAt(n.from).number, last: state.doc.lineAt(n.to).number };
  return null;
}
const select = (view: EditorView, line: number, cell: number) => {
  const l = view.state.doc.line(line);
  const c = cellsOf(l.text)[cell];
  if (c) view.dispatch({ selection: EditorSelection.range(l.from + c.from, l.from + c.to), scrollIntoView: true });
};
function addRow(view: EditorView, after: number) {
  const l = view.state.doc.line(after);
  const n = cellsOf(l.text).length;
  view.dispatch({ changes: { from: l.to, insert: "\n|" + "   |".repeat(n) }, userEvent: "input" });
  select(view, after + 1, 0);
}

export const nextCell = (d: 1 | -1) => (view: EditorView) => {
  const t = tableAt(view.state);
  if (!t) return false;
  const head = view.state.selection.main.head;
  const line = view.state.doc.lineAt(head);
  const cells = cellsOf(line.text);
  let row = line.number;
  let i =
    Math.max(
      0,
      cells.findLastIndex((c) => line.from + c.from <= head),
    ) + d;
  if (i >= cells.length || i < 0) {
    row += d;
    if (row === t.first + 1) row += d;
    if (row < t.first) return true;
    if (row > t.last) {
      addRow(view, t.last);
      return true;
    }
    i = d > 0 ? 0 : cellsOf(view.state.doc.line(row).text).length - 1;
  }
  select(view, row, i);
  return true;
};
export function tableEnter(view: EditorView) {
  const t = tableAt(view.state);
  if (!t || !view.state.selection.main.empty) return false;
  const line = view.state.doc.lineAt(view.state.selection.main.head);
  if (line.number > t.last) return false;
  if (line.number > t.first + 1 && !line.text.replace(/[|\s]/g, "")) {
    view.dispatch({
      changes: { from: line.from, to: line.to, insert: "\n" },
      selection: { anchor: line.from + 1 },
      userEvent: "input",
    });
    return true;
  }
  addRow(view, line.number === t.first ? Math.min(t.first + 1, t.last) : line.number);
  return true;
}
