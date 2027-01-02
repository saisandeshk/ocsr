// A word that is taken from the list may bring an import, far above the line in which it stands. When that is out of sight, the line says so
// at its end, in gray, for as long as one reads it.
import type * as M from "monaco-editor/editor/editor.api.js";

type Item = { position: M.IPosition; completion: M.languages.CompletionItem; resolve(token: M.CancellationToken): Promise<void> }; // prettier-ignore
type Suggest = M.editor.IEditorContribution & { onWillInsertSuggestItem: M.IEvent<{ item: Item }> };

/** What an import says, in one line. In a list with a name on each line, with the line that begins it. */
function said(lines: string[], n: number) {
  const text = lines[n].trim();
  if (!/^\s/.test(lines[n])) return text;
  const head = lines.slice(0, n).findLast((l) => /^\S/.test(l)) ?? "";
  return head + text.replace(/,$/, "") + (head.endsWith("{") ? "}" : ")");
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
    const was = new Set(model.getLinesContent());
    // TypeScript and Rust say what a word brings when they are asked for the rest of it.
    if (!item.completion.additionalTextEdits) await item.resolve({ isCancellationRequested: false, onCancellationRequested: () => ({ dispose() {} }) }); // prettier-ignore
    await new Promise((done) => setTimeout(done)); // by then it is written
    const far = item.completion.additionalTextEdits?.some((e) => e.range.startLineNumber < line && e.text?.trim());
    const now = ed.getPosition()?.lineNumber;
    if (!far || !now || ed.getModel() !== model) return;
    // Each server cuts its change in its own way. The import is what was not there.
    const lines = model.getLinesContent();
    const n = lines.findIndex((l) => l.trim() && !was.has(l));
    if (n < 0 || n + 1 >= now) return;
    if (ed.getVisibleRanges().some((r) => r.startLineNumber <= n + 1 && n < r.endLineNumber)) return;
    says = `\u00a0\u00a0\u00a0+ ${said(lines, n).slice(0, 90)}`;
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
