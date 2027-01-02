// A word that is taken from the list may bring an import, far above the line in which it stands. When that is out of sight, the line says so
// at its end, in gray, for as long as one reads it.
import type * as M from "monaco-editor/editor/editor.api.js";

type Item = { position: M.IPosition; completion: M.languages.CompletionItem; resolve(token: M.CancellationToken): Promise<void> }; // prettier-ignore
type Suggest = M.editor.IEditorContribution & { onWillInsertSuggestItem: M.IEvent<{ item: Item }> };

/** The import that a change has made, in one line. In a list with a name on each line, with the line that begins it. */
function said(model: M.editor.ITextModel, { range, text }: M.languages.TextEdit | M.editor.ISingleEditOperation) {
  let n = Math.min(range.startLineNumber + /^\n*/.exec(text ?? "")![0].length, model.getLineCount());
  const line = { n, text: model.getLineContent(n).trim() };
  if (!/^\s/.test(model.getLineContent(n))) return line;
  while (n > 1 && /^\s/.test(model.getLineContent(n))) n--;
  const head = model.getLineContent(n).trim();
  return { n: line.n, text: head + line.text.replace(/,$/, "") + (head.endsWith("{") ? "}" : ")") };
}

export function brought(ed: M.editor.IStandaloneCodeEditor) {
  const note = ed.createDecorationsCollection();
  let late = 0;
  let says = "";
  const away = () => {
    window.clearTimeout(late);
    note.clear();
  };
  const put = (line: number) => {
    const end = ed.getModel()!.getLineMaxColumn(line);
    const range = { startLineNumber: line, endLineNumber: line, startColumn: end, endColumn: end };
    note.set([{ range, options: { showIfCollapsed: true, after: { content: says, inlineClassName: "after", cursorStops: 3 as any } } }]); // prettier-ignore
  };
  ed.getContribution<Suggest>("editor.contrib.suggestController")?.onWillInsertSuggestItem(async ({ item }) => {
    away();
    const [model, line] = [ed.getModel()!, item.position.lineNumber];
    // TypeScript and Rust say what a word brings when they are asked for the rest of it.
    if (!item.completion.additionalTextEdits) await item.resolve({ isCancellationRequested: false, onCancellationRequested: () => ({ dispose() {} }) }); // prettier-ignore
    await new Promise((done) => setTimeout(done)); // by then it is written
    const edit = item.completion.additionalTextEdits?.find((e) => e.range.startLineNumber < line && e.text?.trim());
    const now = ed.getPosition()?.lineNumber;
    if (!edit || !now || ed.getModel() !== model) return;
    const { n, text } = said(model, edit);
    if (
      !text.includes(
        edit
          .text!.trim()
          .split("\n")[0]
          .replace(/^,\s*|,$/g, ""),
      )
    )
      return; // it did not come, as one has changed something above
    if (ed.getVisibleRanges().some((r) => r.startLineNumber <= n && n <= r.endLineNumber)) return;
    says = `\u00a0\u00a0\u00a0+ ${text.slice(0, 90)}`;
    put(now);
    late = window.setTimeout(away, 6000);
  });
  // It stays at the end of its line while that is written on, and goes with the import or when one goes to another line.
  ed.onDidChangeModelContent((e) => {
    const line = note.getRange(0)?.startLineNumber;
    if (!line) return;
    if (e.isUndoing || line > ed.getModel()!.getLineCount()) away();
    else put(line);
  });
  ed.onDidChangeCursorPosition((e) => {
    if (note.length && note.getRange(0)?.startLineNumber !== e.position.lineNumber) away();
  });
  ed.onDidDispose(() => window.clearTimeout(late));
}
