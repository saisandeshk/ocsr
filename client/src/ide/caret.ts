// The bar leans with the letters it stands between, as in a word processor: an upright one cuts through a letter that is slanted.
import type * as M from "monaco-editor/editor/editor.api.js";

type Tokens = { findTokenIndexAtOffset(at: number): number; getMetadata(i: number): number };
type Known = { tokenization?: { tokenizeIfCheap(line: number): void; getLineTokens(line: number): Tokens } };
/** Where the editor keeps the style of a token, and the bit that says italic. */
const ITALIC = 1 << 11;

export function lean(ed: M.editor.IStandaloneCodeEditor) {
  const look = () => {
    const at = ed.getPosition();
    const known = (ed.getModel() as unknown as Known | null)?.tokenization;
    let on = false;
    // What is typed next looks like the letter before.
    if (known && at && at.column > 1) {
      known.tokenizeIfCheap(at.lineNumber);
      const t = known.getLineTokens(at.lineNumber);
      on = !!(t.getMetadata(t.findTokenIndexAtOffset(at.column - 2)) & ITALIC);
    }
    ed.getContainerDomNode().classList.toggle("leans", on);
  };
  ed.onDidChangeCursorPosition(look);
  ed.onDidChangeModel(look);
}
