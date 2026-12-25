// Keys that are quicker than the text they are meant for. A file that was asked for takes a moment to come, and until then the one
// from before stands there with the cursor in it: what is typed meanwhile is kept here, and given to the file once it is there.
import type * as M from "monaco-editor/editor/editor.api.js";
import { prefs } from "../core/prefs.svelte";

type Ed = M.editor.IStandaloneCodeEditor;
/** What a key was, to press it again, and what it writes. */
type Key = { init: KeyboardEventInit; text: string };

const edits = /^(Enter|Tab|Backspace|Delete|Arrow(Up|Down|Left|Right)|Home|End|Page(Up|Down))$/;
/** Of the letters with Ctrl, those that change a text or move in it. Reloading the page stays possible. */
const strokes = /^[zydkfgl/[\]]$/i;

export class Ahead {
  private path = "";
  private keys: (Key | string)[] = [];
  private still = () => true;
  private late = 0;
  /** From now on, what is typed belongs to this file, for as long as `still` says so. */
  expect(path: string, still = () => true) {
    if (this.path !== path) {
      this.end();
      this.path = path;
      addEventListener("keydown", this.key, true);
      addEventListener("paste", this.paste, true);
    }
    this.still = still;
    clearTimeout(this.late);
    this.late = window.setTimeout(() => this.end(), 20_000);
  }
  /** The file does not come, or is nothing to write in. */
  end = (path = this.path) => {
    if (path !== this.path) return; // by now another one is asked for
    this.path = "";
    this.keys = [];
    removeEventListener("keydown", this.key, true);
    removeEventListener("paste", this.paste, true);
    clearTimeout(this.late);
  };
  /** Whether what is done now is meant for the file, and not for a field or a box that is open. */
  private mine(e: Event) {
    if (!this.still()) this.end();
    const at = document.activeElement;
    const writes = at?.closest("input, textarea, [contenteditable], dialog, .xterm") && !at.closest(".monaco-editor");
    return !!this.path && !writes && !e.defaultPrevented;
  }
  private key = (e: KeyboardEvent) => {
    const { key, code, keyCode, ctrlKey, shiftKey, altKey, metaKey } = e;
    if (e.isComposing || !this.mine(e)) return;
    const sign = e.getModifierState("AltGraph");
    const plain = sign || !(ctrlKey || altKey || metaKey);
    const text = !plain ? "" : key === "Enter" ? "\n" : [...key].length === 1 ? key : "";
    if (!text && !edits.test(key) && !(!plain && strokes.test(key)) && !(key === "Escape" && prefs.vim)) return;
    e.preventDefault();
    e.stopPropagation();
    this.keys.push({ text, init: { key, code, keyCode, ctrlKey, shiftKey, altKey, metaKey, modifierAltGraph: sign } });
  };
  private paste = (e: ClipboardEvent) => {
    const text = e.clipboardData?.getData("text/plain");
    if (!text || !this.mine(e)) return;
    e.preventDefault();
    e.stopPropagation();
    this.keys.push(text);
  };
  /** The file stands in this editor. It gets what was typed for it, key by key, as if it were being typed now. */
  give(path: string, ed: Ed) {
    if (this.path !== path) return;
    const keys = this.keys;
    this.end();
    const at = ed.getDomNode()?.querySelector(".native-edit-context, .inputarea");
    for (const k of keys)
      if (typeof k === "string") ed.trigger("keyboard", "paste", { text: k });
      // Whoever takes a key says so: Vim takes the letters too.
      else if (
        at?.dispatchEvent(new KeyboardEvent("keydown", { ...k.init, bubbles: true, cancelable: true })) !== false
      )
        if (k.text) ed.trigger("keyboard", "type", { text: k.text });
  }
}
