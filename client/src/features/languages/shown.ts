// How the editor shows what servers say about a name: formulas are set, and what is said about a suggestion stands beside the list,
// unless the reader has closed that part once.
import { MarkdownRendererService } from "monaco-editor/platform/markdown/browser/markdownRenderer.js";
import { IStorageService } from "monaco-editor/platform/storage/common/storage.js";
import { StandaloneServices } from "monaco-editor/editor/standalone/browser/standaloneServices.js";
import { DISPLAY, MATH } from "../../../../shared/lsp";
import { prefs, setPref } from "../../core/prefs.svelte";

let katex: typeof import("katex").default | undefined;
let coming: Promise<void> | undefined;
/** The setter of formulas. Fetched when a language is opened whose documentation has some, so that it is there before the first one. */
export const math = () =>
  (coming ??= Promise.all([import("katex"), import("katex/dist/katex.min.css")]).then(
    ([m]) => void (katex = m.default),
    () => void (coming = undefined),
  ));

/** So much room a formula has in the narrower of the two places where it is shown. A wider one is set smaller, as far as one can still
 *  read it. How wide it is shows only in the page. */
const ROOM = 400;
let ruler: HTMLElement | undefined;
function fit(formula: HTMLElement) {
  if (!ruler) {
    ruler = document.body.appendChild(document.createElement("div"));
    ruler.className = "monaco-hover formulas";
    ruler.ariaHidden = "true";
    ruler.appendChild(document.createElement("div")).className = "rendered-markdown";
  }
  const at = ruler.firstElementChild!;
  at.replaceChildren(formula);
  const wide = formula.querySelector(".katex-html")?.scrollWidth ?? 0;
  if (wide > ROOM) formula.style.fontSize = `${Math.max(0.74, ROOM / wide)}em`;
}
function set(root: HTMLElement) {
  for (const code of root.querySelectorAll("code")) {
    const text = code.textContent ?? "";
    const wide = text[0] === DISPLAY;
    if (!wide && text[0] !== MATH) continue;
    const tex = text.slice(1);
    const at = document.createElement("span");
    at.className = wide ? "formula wide" : "formula";
    try {
      katex!.render(tex, at, { displayMode: wide, throwOnError: true, strict: false });
      if (wide) fit(at);
      code.replaceWith(at);
    } catch {
      code.textContent = tex; // not one it can set: then as it was written
    }
  }
}
type Rendered = { element: HTMLElement };
export function shown() {
  const own = MarkdownRendererService.prototype.render;
  MarkdownRendererService.prototype.render = function (
    text: { value: string },
    options?: { asyncRenderCallback?: () => void },
    out?: HTMLElement,
  ) {
    const r: Rendered = own.call(this, text, options, out);
    if (text.value.includes(MATH) || text.value.includes(DISPLAY)) {
      if (katex) set(r.element);
      else
        void math().then(() => {
          if (katex) set(r.element);
          options?.asyncRenderCallback?.();
        });
    }
    return r;
  };
  const kept = StandaloneServices.get(IStorageService);
  const key = "expandSuggestionDocs";
  kept.store(key, prefs.beside ?? true, 0, 0);
  kept.onDidChangeValue(0, key, { add: (x: unknown) => x })(() => {
    const now = kept.getBoolean(key, 0, true);
    if (now !== (prefs.beside ?? true)) setPref("beside", now);
  });
}
