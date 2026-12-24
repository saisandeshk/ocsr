// Monaco, set up once: only the editor (languages come from language servers), our syntax rules, our colors.
import "./features";
import * as monaco from "monaco-editor/editor/editor.api.js";
import EditorWorker from "monaco-editor/editor/editor.worker.js?worker";
import { shikiToMonaco } from "@shikijs/monaco";
import { createHighlighterCore, type HighlighterCore } from "shiki/core";
import { createJavaScriptRegexEngine } from "shiki/engine/javascript";
import { syntaxTheme, tokenNames, type Colors } from "../../../shared/syntax";
import { look } from "../core/prefs.svelte";

(self as any).MonacoEnvironment = { getWorker: () => new EditorWorker() };
export { monaco };

const grammars: Record<string, () => Promise<any>> = {
  c: () => import("shiki/langs/c.mjs"), cpp: () => import("shiki/langs/cpp.mjs"), python: () => import("shiki/langs/python.mjs"), rust: () => import("shiki/langs/rust.mjs"), zig: () => import("shiki/langs/zig.mjs"), go: () => import("shiki/langs/go.mjs"),
  javascript: () => import("shiki/langs/javascript.mjs"), typescript: () => import("shiki/langs/typescript.mjs"), jsx: () => import("shiki/langs/jsx.mjs"), tsx: () => import("shiki/langs/tsx.mjs"), java: () => import("shiki/langs/java.mjs"), bash: () => import("shiki/langs/bash.mjs"), sql: () => import("shiki/langs/sql.mjs"),
  markdown: () => import("shiki/langs/markdown.mjs"), json: () => import("shiki/langs/json.mjs"), yaml: () => import("shiki/langs/yaml.mjs"), toml: () => import("shiki/langs/toml.mjs"), asm: () => import("shiki/langs/asm.mjs"), make: () => import("shiki/langs/make.mjs"), html: () => import("shiki/langs/html.mjs"), css: () => import("shiki/langs/css.mjs"), docker: () => import("shiki/langs/docker.mjs"), xml: () => import("shiki/langs/xml.mjs"), diff: () => import("shiki/langs/diff.mjs"),
};

const value = (name: string) => { const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim(); return /^#[0-9a-f]{3}$/i.test(v) ? "#" + [...v.slice(1)].map((c) => c + c).join("") : v; };
function theme() {
  const c = Object.fromEntries(tokenNames.map((n) => [n, value("--s-" + n)])) as Colors, v = value, dark = look.dark;
  return syntaxTheme(dark ? "ocsr-dark" : "ocsr-light", dark ? "dark" : "light", c, {
    "editor.background": v("--bg"), "editorGutter.background": v("--bg"), "editorLineNumber.foreground": v("--ink-4"), "editorLineNumber.activeForeground": v("--ink-2"), "editor.lineHighlightBackground": v("--surface"), "editor.lineHighlightBorder": "#00000000",
    "editor.selectionBackground": v("--press"), "editor.inactiveSelectionBackground": v("--hover"), "editor.wordHighlightBackground": v("--hover"), "editor.wordHighlightStrongBackground": v("--press"), "editor.findMatchBackground": dark ? "#7a5b1f" : "#ffdf8a", "editor.findMatchHighlightBackground": dark ? "#4a3a1a" : "#fff0c2",
    "editorIndentGuide.background1": v("--line"), "editorIndentGuide.activeBackground1": v("--line-3"), "editorBracketMatch.background": v("--press"), "editorBracketMatch.border": "#00000000", "editorWhitespace.foreground": v("--line-2"), "editorRuler.foreground": v("--line"),
    "editorBracketHighlight.foreground1": c.punct, "editorBracketHighlight.foreground2": c.type, "editorBracketHighlight.foreground3": c.meta, "editorBracketHighlight.foreground4": c.number, "editorBracketHighlight.unexpectedBracket.foreground": v("--bad"),
    "editorInlayHint.foreground": v("--ink-4"), "editorInlayHint.background": "#00000000", "editorError.foreground": v("--bad"), "editorWarning.foreground": v("--warn"), "editorInfo.foreground": v("--info"), "editorHint.foreground": v("--ink-4"),
    "editorWidget.background": v("--raised"), "editorWidget.border": v("--line-2"), "editorWidget.foreground": v("--ink-2"), "editorHoverWidget.background": v("--raised"), "editorHoverWidget.border": v("--line-2"), "editorSuggestWidget.background": v("--raised"), "editorSuggestWidget.border": v("--line-2"), "editorSuggestWidget.foreground": v("--ink-2"), "editorSuggestWidget.selectedBackground": v("--press"), "editorSuggestWidget.selectedForeground": v("--ink"),
    "list.hoverBackground": v("--hover"), "list.focusBackground": v("--press"), "list.activeSelectionBackground": v("--press"), "list.activeSelectionForeground": v("--ink"), "input.background": v("--bg"), "input.border": v("--line-2"), "input.foreground": v("--ink"), "focusBorder": v("--line-3"), "widget.shadow": dark ? "#000000aa" : "#00000022",
    "scrollbar.shadow": "#00000000", "scrollbarSlider.background": v("--line-2") + "88", "scrollbarSlider.hoverBackground": v("--line-3") + "aa", "scrollbarSlider.activeBackground": v("--line-3"), "editorOverviewRuler.border": "#00000000", "minimap.background": v("--bg"), "editorStickyScroll.background": v("--bg"), "editorStickyScrollHover.background": v("--surface"),
    "peekViewEditor.background": v("--surface"), "peekViewResult.background": v("--raised"), "peekViewTitle.background": v("--raised"), "peekView.border": v("--line-3"), "peekViewEditorGutter.background": v("--surface"), "diffEditor.insertedTextBackground": dark ? "#34d39922" : "#05966922", "diffEditor.removedTextBackground": dark ? "#f8717122" : "#dc262622", "diffEditor.insertedLineBackground": dark ? "#34d39912" : "#05966912", "diffEditor.removedLineBackground": dark ? "#f8717112" : "#dc262612",
    "menu.background": v("--raised"), "menu.foreground": v("--ink-2"), "menu.selectionBackground": v("--press"), "menu.border": v("--line-2"),
  });
}

let shiki: HighlighterCore | undefined; const ready = new Map<string, Promise<void>>();
const boot = (async () => { shiki = await createHighlighterCore({ themes: [theme() as any], langs: [], engine: createJavaScriptRegexEngine({ forgiving: true }) }); })();
function install() { const other = look.dark ? "ocsr-dark" : "ocsr-light"; shikiToMonaco(shiki!, monaco as any); monaco.editor.setTheme(other); }
/** Makes a language's colors ready. Safe to call often. */
export function ensureLang(lang: string) {
  if (!grammars[lang]) return Promise.resolve();
  if (!ready.has(lang)) ready.set(lang, (async () => { await boot; if (!monaco.languages.getLanguages().some((l) => l.id === lang)) monaco.languages.register({ id: lang }); await shiki!.loadLanguage(await grammars[lang]()); configure(lang); install(); })());
  return ready.get(lang)!;
}
/** Call after the theme or the path color changed. */
export async function repaint() { await boot; await shiki!.loadTheme(theme() as any); if (shiki!.getLoadedLanguages().length) install(); else { monaco.editor.defineTheme("ocsr", { base: look.dark ? "vs-dark" : "vs", inherit: true, rules: [], colors: theme().colors }); monaco.editor.setTheme("ocsr"); } }

// Comments, brackets and indentation, which grammars do not describe.
function configure(lang: string) {
  const hash = ["python", "bash", "yaml", "toml", "make", "docker"].includes(lang), sql = lang === "sql", asm = lang === "asm";
  monaco.languages.setLanguageConfiguration(lang, {
    comments: hash || asm ? { lineComment: "#" } : sql ? { lineComment: "--", blockComment: ["/*", "*/"] } : ["html", "xml", "markdown"].includes(lang) ? { blockComment: ["<!--", "-->"] } : { lineComment: "//", blockComment: ["/*", "*/"] },
    brackets: [["{", "}"], ["[", "]"], ["(", ")"]], autoClosingPairs: [{ open: "{", close: "}" }, { open: "[", close: "]" }, { open: "(", close: ")" }, { open: '"', close: '"', notIn: ["string", "comment"] }, ...(lang === "rust" ? [] : [{ open: "'", close: "'", notIn: ["string", "comment"] }]), ...(["javascript", "typescript", "markdown", "bash", "go"].includes(lang) ? [{ open: "`", close: "`", notIn: ["string", "comment"] }] : [])],
    surroundingPairs: [["{", "}"], ["[", "]"], ["(", ")"], ['"', '"'], ["'", "'"], ["`", "`"], ["*", "*"]].map(([open, close]) => ({ open, close })),
    indentationRules: lang === "python" ? undefined : { increaseIndentPattern: /^.*(\{[^}"']*|\([^)"']*|\[[^\]"']*)$/, decreaseIndentPattern: /^\s*[}\])].*$/ },
    onEnterRules: lang === "python" ? [{ beforeText: /^\s*(?:def|class|for|if|elif|else|while|try|with|finally|except|async|match|case)\b.*:\s*(#.*)?$/, action: { indentAction: monaco.languages.IndentAction.Indent } }, { beforeText: /^\s*(?:return|pass|break|continue|raise)\b.*$/, action: { indentAction: monaco.languages.IndentAction.Outdent } }] : [{ beforeText: /^\s*\/\*\*(?!\/)([^*]|\*(?!\/))*$/, afterText: /^\s*\*\/$/, action: { indentAction: monaco.languages.IndentAction.IndentOutdent, appendText: " * " } }, { beforeText: /^(\t|[ ])*[ ]\*([ ]([^*]|\*(?!\/))*)?$/, action: { indentAction: monaco.languages.IndentAction.None, appendText: "* " } }],
    folding: lang === "python" ? { offSide: true } : undefined,
  });
}
