// A list of suggestions belongs to the letters that it was asked for. While the answer for newer ones is on its way, Monaco leaves the
// old list where it is, and Enter still takes from it: over everything that was written since, however long the answer takes.
// Here a list goes as soon as what has been written no longer begins the word that it offers, and no key takes that one.
import type * as M from "monaco-editor/editor/editor.api.js";

type Item = { position: M.IPosition; editStart: M.IPosition; completion: M.languages.CompletionItem; textLabel: string; word?: string }; // prettier-ignore
type Suggest = M.editor.IEditorContribution & {
  model: { cancel(): void };
  widget: { value: { getFocusedItem(): { item: Item } | undefined; hideWidget(): void } };
};
/** Whether these letters occur in the name in this order, as "nda" does in "ndarray". */
const within = (letters: string, name: string) => {
  let i = 0;
  for (const c of name) if (c === letters[i]) i++;
  return i === letters.length;
};

export function fresh(monaco: typeof M, ed: M.editor.IStandaloneCodeEditor) {
  const s = ed.getContribution<Suggest>("editor.contrib.suggestController");
  if (!s) return;
  const old = () => {
    const item = s.widget.value.getFocusedItem()?.item;
    const at = ed.getPosition();
    if (!item || !at) return false;
    if (at.lineNumber !== item.position.lineNumber) return true;
    const typed = ed
      .getModel()!
      .getLineContent(at.lineNumber)
      .slice(item.editStart.column - 1, at.column - 1);
    return (
      typed !== item.word && !within(typed.toLowerCase(), (item.completion.filterText ?? item.textLabel).toLowerCase())
    );
  };
  const away = () => old() && s.widget.value.hideWidget();
  let soon = 0;
  // Most answers are there within a few milliseconds, and the list that is shown becomes the new one without going away.
  ed.onDidChangeModelContent(() => {
    window.clearTimeout(soon);
    soon = window.setTimeout(away, 120);
  });
  ed.onDidDispose(() => window.clearTimeout(soon));
  ed.onKeyDown((e) => {
    if (e.keyCode === monaco.KeyCode.Enter || e.keyCode === monaco.KeyCode.Tab) away();
    // Esc means no list, also when it is still on its way: it would come a moment later and take the next Enter.
    else if (e.keyCode === monaco.KeyCode.Escape) s.model.cancel();
  });
}
