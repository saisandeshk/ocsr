// Types and the names of parameters, written between the words of the code. They push it aside, so they are there while Ctrl and Alt
// are held; whoever wants them always has a setting for it. Even then none comes into a line that somebody is writing.
import type * as M from "monaco-editor/editor/editor.api.js";

const WAIT = 160;
export const hints = $state({ held: false });
let timer = 0;
const release = () => {
  clearTimeout(timer);
  if (hints.held) hints.held = false;
};
addEventListener(
  "keydown",
  (e) => {
    if (e.ctrlKey && e.altKey && !e.shiftKey && !e.metaKey && ["Control", "Alt"].includes(e.key)) {
      if (e.repeat || hints.held) return;
      clearTimeout(timer);
      timer = window.setTimeout(() => (hints.held = true), WAIT);
    } else release();
  },
  true,
);
for (const w of ["keyup", "pointerdown"]) addEventListener(w, release, true);
addEventListener("blur", release); // the window's own, not that of every field in it

/** For a text: the line in which some were held back. */
const waiting = new WeakMap<M.editor.ITextModel, number>();
/** Without those that would come into the line under the cursor. What stands there already stays. */
export function calm<H extends { position: M.IPosition }>(m: typeof M, model: M.editor.ITextModel, list: H[]): H[] {
  waiting.delete(model);
  if (hints.held) return list;
  const ed = m.editor.getEditors().find((e) => e.getModel() === model && e.hasTextFocus());
  const here = ed?.getPosition()?.lineNumber;
  if (
    !here ||
    model.getLineDecorations(here).some((d) => (d.options as { description?: string }).description === "InlayHint")
  )
    return list;
  const kept = list.filter((h) => h.position.lineNumber !== here);
  if (kept.length < list.length) waiting.set(model, here);
  return kept;
}
/** Calls back when the cursor has left such a line: now they can come. */
export function onLeave(m: typeof M, then: () => void): M.IDisposable {
  const all: M.IDisposable[] = [];
  const watch = (ed: M.editor.ICodeEditor) =>
    all.push(
      ed.onDidChangeCursorPosition((e) => {
        const model = ed.getModel();
        if (!model || (waiting.get(model) ?? e.position.lineNumber) === e.position.lineNumber) return;
        waiting.delete(model);
        then();
      }),
    );
  m.editor.getEditors().forEach(watch);
  all.push(m.editor.onDidCreateEditor(watch));
  return { dispose: () => all.forEach((d) => d.dispose()) };
}
