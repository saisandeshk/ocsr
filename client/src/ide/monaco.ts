// Monaco, set up once: only the editor (languages come from language servers), our syntax rules, our colors.
import "./features";
import * as monaco from "monaco-editor/editor/editor.api.js";
import EditorWorker from "monaco-editor/editor/editor.worker.js?worker";
import { setHoverDelegateFactory } from "monaco-editor/base/browser/ui/hover/hoverDelegateFactory.js";
import { TokenizationRegistry } from "monaco-editor/editor/common/languages.js";
import { RenameWidget } from "monaco-editor/editor/contrib/rename/browser/renameWidget.js";
import { StandaloneServices } from "monaco-editor/editor/standalone/browser/standaloneServices.js";
import { WorkbenchHoverDelegate } from "monaco-editor/platform/hover/browser/hover.js";
import { IInstantiationService } from "monaco-editor/platform/instantiation/common/instantiation.js";
import { INITIAL, type StateStack } from "@shikijs/vscode-textmate";
import { createHighlighterCore, type HighlighterCore } from "shiki/core";
import { createJavaScriptRegexEngine } from "shiki/engine/javascript";
import { syntaxTheme, tokenNames, type Colors } from "../../../shared/syntax";
import { look } from "../core/prefs.svelte";
import { grammars } from "./grammars";
import "./widgets.css";

(self as any).MonacoEnvironment = { getWorker: () => new EditorWorker() };
export { monaco };
// The box for a new name takes the keys at once. Monaco waits a tenth of a second, and what is typed meanwhile goes into the code.
RenameWidget.prototype._show = function () {
  this._editor.revealLineInCenterIfOutsideViewport(this._position.lineNumber, 0);
  this._visible = true;
  this._visibleContextKey.set(true);
  this._editor.layoutContentWidget(this);
  this._editor.render();
  const box: HTMLInputElement = this._inputWithButton.input;
  box.focus();
  box.setSelectionRange(Number(box.getAttribute("selectionStart")), Number(box.getAttribute("selectionEnd")));
};
// The browser sends cut, copy and paste to where the page's selection is, not to what has the focus. A box that closes leaves
// the selection outside, and Ctrl+X did nothing until the next click: the editor that has the focus takes it back.
function hold() {
  const at = document.activeElement;
  const s = getSelection();
  if (at?.classList.contains("native-edit-context") && s && !at.contains(s.anchorNode)) s.collapse(at, 0);
}
addEventListener("focusin", hold);
document.addEventListener("selectionchange", hold);

/** Languages with colors, for the menu that changes a file's language. */
export const languages = Object.keys(grammars);

const value = (name: string) => {
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return /^#[0-9a-f]{3}$/i.test(v) ? "#" + [...v.slice(1)].map((c) => c + c).join("") : v;
};
function theme() {
  const c = Object.fromEntries(tokenNames.map((n) => [n, value("--s-" + n)])) as Colors;
  const v = value;
  const dark = look.dark;
  return syntaxTheme(dark ? "ocsr-dark" : "ocsr-light", dark ? "dark" : "light", c, {
    "editor.background": v("--bg"),
    "editorGutter.background": v("--bg"),
    "editorLineNumber.foreground": v("--ink-4"),
    "editorLineNumber.activeForeground": v("--ink-2"),
    "editorUnnecessaryCode.opacity": "#000000b8", // what is not used is quieter, and can still be read
    "editor.lineHighlightBackground": v("--surface"),
    "editor.lineHighlightBorder": "#00000000",
    "editor.selectionBackground": v("--press"),
    "editor.inactiveSelectionBackground": v("--hover"),
    "editor.wordHighlightBackground": v("--hover"),
    "editor.wordHighlightStrongBackground": v("--press"),
    "editor.findMatchBackground": v("--found"),
    "editor.findMatchHighlightBackground": v("--found-soft"),
    "editorIndentGuide.background1": v("--line"),
    "editorIndentGuide.activeBackground1": v("--line-3"),
    "editorBracketMatch.background": v("--press"),
    "editorBracketMatch.border": "#00000000",
    "editorWhitespace.foreground": v("--line-2"),
    "editorRuler.foreground": v("--line"),
    "editorBracketHighlight.foreground1": c.punct,
    "editorBracketHighlight.foreground2": c.type,
    "editorBracketHighlight.foreground3": c.meta,
    "editorBracketHighlight.foreground4": c.number,
    "editorBracketHighlight.unexpectedBracket.foreground": v("--bad"),
    "editorInlayHint.foreground": v("--ink-4"),
    "editorInlayHint.background": "#00000000",
    "editorError.foreground": v("--bad"),
    "editorWarning.foreground": v("--warn"),
    "editorInfo.foreground": v("--info"),
    "editorHint.foreground": v("--ink-4"),
    "editorWidget.background": v("--raised"),
    "editorWidget.border": v("--line-2"),
    "editorWidget.foreground": v("--ink-2"),
    "editorHoverWidget.background": v("--raised"),
    "editorHoverWidget.border": v("--line-2"),
    "editorSuggestWidget.background": v("--raised"),
    "editorSuggestWidget.border": v("--line-2"),
    "editorSuggestWidget.foreground": v("--ink-2"),
    "editorSuggestWidget.selectedBackground": v("--press"),
    "editorSuggestWidget.selectedForeground": v("--ink"),
    "editorSuggestWidget.highlightForeground": v("--ink"),
    "editorSuggestWidget.focusHighlightForeground": v("--ink"),
    "list.hoverBackground": v("--hover"),
    "list.focusBackground": v("--press"),
    "list.activeSelectionBackground": v("--press"),
    "list.activeSelectionForeground": v("--ink"),
    "input.background": v("--bg"),
    "input.border": v("--line-2"),
    "input.foreground": v("--ink"),
    focusBorder: v("--line-3"),
    "textLink.foreground": v("--path"),
    "textLink.activeForeground": v("--path"),
    "widget.shadow": dark ? "#000000aa" : "#00000022",
    "scrollbar.shadow": "#00000000",
    "scrollbarSlider.background": v("--line-2") + "88",
    "scrollbarSlider.hoverBackground": v("--line-3") + "aa",
    "scrollbarSlider.activeBackground": v("--line-3"),
    "editorOverviewRuler.border": "#00000000",
    "minimap.background": v("--bg"),
    "editorStickyScroll.background": v("--bg"),
    "editorStickyScrollHover.background": v("--surface"),
    "editorStickyScroll.border": v("--line"),
    "editorStickyScroll.shadow": "#00000000",
    "peekViewEditor.background": v("--surface"),
    "peekViewResult.background": v("--raised"),
    "peekViewTitle.background": v("--raised"),
    "peekView.border": v("--line-3"),
    "peekViewEditorGutter.background": v("--surface"),
    "diffEditor.insertedTextBackground": v("--ok") + "22",
    "diffEditor.removedTextBackground": v("--bad") + "22",
    "diffEditor.insertedLineBackground": v("--ok") + "12",
    "diffEditor.removedLineBackground": v("--bad") + "12",
    "diffEditor.diagonalFill": v("--line"),
    "diffEditor.border": v("--line"),
    "diffEditor.unchangedRegionBackground": v("--surface"),
    "diffEditor.unchangedRegionForeground": v("--ink-4"),
    "diffEditor.unchangedRegionShadow": "#00000000",
    "diffEditorOverview.insertedForeground": v("--ok") + "88",
    "diffEditorOverview.removedForeground": v("--bad") + "88",
    "menu.background": v("--raised"),
    "menu.foreground": v("--ink-2"),
    "menu.selectionBackground": v("--press"),
    "menu.border": v("--line-2"),
  });
}

// Every new editor lends Monaco its own services to make tooltips with, and they end with it: after closing a comparison the
// list of suggestions could not be drawn. The page's own services stay.
const services = StandaloneServices.get(IInstantiationService);
const tips = (place: string, instantHover: boolean) =>
  services.createInstance(WorkbenchHoverDelegate, place, { instantHover }, {});
monaco.editor.onDidCreateEditor(() => queueMicrotask(() => setHoverDelegateFactory(tips)));

let shiki: HighlighterCore | undefined;
const ready = new Map<string, Promise<void>>();
const boot = (async () => {
  shiki = await createHighlighterCore({
    themes: [],
    langs: [],
    engine: createJavaScriptRegexEngine({ forgiving: true }),
  });
})();

// Grammars name colors by their place in the grammar engine's list, Monaco by the place in its own: `seat` translates.
// Handing Monaco finished tokens, with states it can compare, lets it stop coloring where an edit stops mattering.
let seat = new Uint16Array(512).fill(1);
class State {
  stack: StateStack;
  constructor(stack: StateStack) {
    this.stack = stack;
  }
  clone() {
    return this;
  }
  equals(o: State) {
    return this.stack === o.stack || this.stack.equals(o.stack);
  }
}
function color(lang: string) {
  const grammar = shiki!.getLanguage(lang);
  const id = monaco.languages.getEncodedLanguageId(lang);
  const paper = 2 << 24;
  monaco.languages.setTokensProvider(lang, {
    getInitialState: () => new State(INITIAL),
    tokenizeEncoded(line: string, state: any) {
      if (line.length > 20000) return { tokens: new Uint32Array([0, id | (1 << 15) | paper]), endState: state };
      // A quote left open in one cell is none in the next.
      if (lang === "python" && /^# ?%%/.test(line)) state = new State(INITIAL);
      const { tokens, ruleStack } = grammar.tokenizeLine2(line, state.stack, 500);
      for (let i = 1; i < tokens.length; i += 2)
        tokens[i] = (tokens[i] & 0x7f00) | id | (seat[(tokens[i] >>> 15) & 0x1ff] << 15) | paper;
      return { tokens, endState: new State(ruleStack) };
    },
  });
}
let painted = "";
/** Call after the theme changed. */
export async function repaint() {
  await boot;
  const t = theme();
  const now = JSON.stringify(t);
  if (now === painted) return;
  await shiki!.loadTheme(t as any);
  painted = now;
  const { colorMap } = shiki!.setTheme(t.name);
  const rules = t.settings.flatMap((r: any) =>
    (r.scope ?? [""]).map((token: string) => ({
      token,
      foreground: r.settings.foreground?.slice(1),
      fontStyle: r.settings.fontStyle,
    })),
  );
  monaco.editor.defineTheme(t.name, {
    base: t.type === "dark" ? "vs-dark" : "vs",
    inherit: false,
    rules,
    colors: t.colors,
  });
  monaco.editor.setTheme(t.name);
  const hex = (c: unknown) => String(c).slice(0, 7).toLowerCase();
  const at = new Map([...TokenizationRegistry.getColorMap()!].map((c, i) => [hex(c), i] as const));
  seat.fill(1);
  colorMap.forEach((c, i) => {
    if (c) seat[i] = at.get(hex(c)) ?? 1;
  });
}
/** Makes a language's colors ready. Safe to call often. */
export function ensureLang(lang: string) {
  if (!grammars[lang]) return Promise.resolve();
  if (!ready.has(lang))
    ready.set(
      lang,
      (async () => {
        await repaint();
        if (!monaco.languages.getLanguages().some((l) => l.id === lang)) monaco.languages.register({ id: lang });
        await shiki!.loadLanguage(await grammars[lang]());
        configure(lang);
        color(lang);
      })(),
    );
  return ready.get(lang)!;
}

// Comments, brackets and indentation, which grammars do not describe.
function configure(lang: string) {
  const hash = ["python", "bash", "yaml", "toml", "make", "docker"].includes(lang);
  const sql = lang === "sql";
  const asm = lang === "asm";
  monaco.languages.setLanguageConfiguration(lang, {
    comments:
      hash || asm
        ? { lineComment: "#" }
        : sql
          ? { lineComment: "--", blockComment: ["/*", "*/"] }
          : ["html", "xml", "markdown"].includes(lang)
            ? { blockComment: ["<!--", "-->"] }
            : lang === "css"
              ? { blockComment: ["/*", "*/"] }
              : { lineComment: "//", blockComment: ["/*", "*/"] },
    brackets: [
      ["{", "}"],
      ["[", "]"],
      ["(", ")"],
    ],
    autoClosingPairs: [
      { open: "{", close: "}" },
      { open: "[", close: "]" },
      { open: "(", close: ")" },
      { open: '"', close: '"', notIn: ["string", "comment"] },
      ...(["rust", "markdown"].includes(lang) ? [] : [{ open: "'", close: "'", notIn: ["string", "comment"] }]),
      ...(["javascript", "typescript", "jsx", "tsx", "markdown", "bash", "go"].includes(lang)
        ? [{ open: "`", close: "`", notIn: ["string", "comment"] }]
        : []),
    ],
    surroundingPairs: [
      ["{", "}"],
      ["[", "]"],
      ["(", ")"],
      ['"', '"'],
      ["'", "'"],
      ["`", "`"],
      ["*", "*"],
    ].map(([open, close]) => ({ open, close })),
    indentationRules:
      lang === "python"
        ? undefined
        : { increaseIndentPattern: /^.*(\{[^}"']*|\([^)"']*|\[[^\]"']*)$/, decreaseIndentPattern: /^\s*[}\])].*$/ },
    onEnterRules:
      lang === "python"
        ? [
            {
              beforeText:
                /^\s*(?:def|class|for|if|elif|else|while|try|with|finally|except|async|match|case)\b.*:\s*(#.*)?$/,
              action: { indentAction: monaco.languages.IndentAction.Indent },
            },
            {
              beforeText: /^\s*(?:return|pass|break|continue|raise)\b.*$/,
              action: { indentAction: monaco.languages.IndentAction.Outdent },
            },
          ]
        : [
            {
              beforeText: /^\s*\/\*\*(?!\/)([^*]|\*(?!\/))*$/,
              afterText: /^\s*\*\/$/,
              action: { indentAction: monaco.languages.IndentAction.IndentOutdent, appendText: " * " },
            },
            {
              beforeText: /^(\t|[ ])*[ ]\*([ ]([^*]|\*(?!\/))*)?$/,
              action: { indentAction: monaco.languages.IndentAction.None, appendText: "* " },
            },
          ],
    folding: lang === "python" ? { offSide: true } : undefined,
  });
}
