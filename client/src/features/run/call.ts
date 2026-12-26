// Trying a function: a call of it at the end of its file, with what it needs ready to be replaced.
import type * as M from "monaco-editor/editor/editor.api.js";
import type { Defined } from "../../../../shared/python";
import { ide } from "../../ide/ide.svelte";

type Snippets = M.editor.IEditorContribution & { insert(text: string, o?: { adjustWhitespace?: boolean }): void };
export async function callIt(path: string, f: Defined) {
  await ide.open(path);
  const e = ide.editor;
  const m = e?.getModel();
  if (!e || !m || ide.active !== path) return;
  const end = m.getLineCount();
  let last = end;
  while (last > 1 && !m.getLineContent(last).trim()) last--;
  const given = f.needs.map((n, i) => {
    const name = n.replace("=", "");
    return `${n === name ? "" : n}\${${i + 1}:${name}}`;
  });
  const call = `${f.name}(${given.join(", ")})`;
  e.pushUndoStop();
  e.setSelection({
    startLineNumber: last,
    startColumn: m.getLineMaxColumn(last),
    endLineNumber: end,
    endColumn: m.getLineMaxColumn(end),
  });
  // At the outermost level, whatever the last line of the function is indented by.
  const text = `\n\n\n${f.gives ? `print(${call})` : call}\n`;
  e.getContribution<Snippets>("snippetController2")?.insert(text, { adjustWhitespace: false });
  e.focus();
}
