<script lang="ts">
  import { onMount } from "svelte";
  import type * as M from "monaco-editor/editor/editor.api.js";
  import { prefs, look } from "../core/prefs.svelte";
  import { ide } from "./ide.svelte";
  let host: HTMLElement, vimBar = $state<HTMLElement>(), ed: M.editor.IStandaloneCodeEditor | undefined, vim: { dispose(): void } | undefined, ready = $state(false);
  const options = (): M.editor.IStandaloneEditorConstructionOptions => ({
    fontFamily: '"JetBrains Mono Variable", "JetBrains Mono", monospace', fontSize: prefs.fontSize, lineHeight: Math.round(prefs.fontSize * 1.62), fontLigatures: prefs.ligatures, letterSpacing: 0, wordWrap: prefs.wrap ? "on" : "off", minimap: { enabled: prefs.minimap, renderCharacters: false, maxColumn: 90 }, inlayHints: { enabled: prefs.inlay ? "on" : "off", fontSize: 11.5, padding: true },
  });
  onMount(() => {
    let gone = false;
    (async () => {
      const { monaco, repaint } = await import("./monaco"); await repaint(); if (gone) return; ide.monaco = monaco as any;
      ed = monaco.editor.create(host, { ...options(), model: null, automaticLayout: true, padding: { top: 10, bottom: 120 }, glyphMargin: true, lineNumbersMinChars: 3, lineDecorationsWidth: 6, folding: true, showFoldingControls: "mouseover", scrollBeyondLastLine: false, smoothScrolling: true, cursorSmoothCaretAnimation: "on", cursorBlinking: "smooth", cursorWidth: 2, renderLineHighlight: "all", renderLineHighlightOnlyWhenFocus: true, roundedSelection: true, bracketPairColorization: { enabled: true }, guides: { indentation: true, bracketPairs: false, highlightActiveIndentation: true }, stickyScroll: { enabled: true, maxLineCount: 3 }, fixedOverflowWidgets: true, overviewRulerLanes: 2, overviewRulerBorder: false, hideCursorInOverviewRuler: true, scrollbar: { verticalScrollbarSize: 10, horizontalScrollbarSize: 10, useShadows: false }, quickSuggestions: { other: true, comments: false, strings: false }, suggest: { showStatusBar: true, preview: true, localityBonus: true }, tabCompletion: "on", linkedEditing: true, formatOnPaste: false, occurrencesHighlight: "singleFile", unicodeHighlight: { ambiguousCharacters: false }, "semanticHighlighting.enabled": true, contextmenu: true, dragAndDrop: true, renderWhitespace: "selection", multiCursorModifier: "alt" });
      ed.onDidChangeCursorSelection((e) => { const m = ed!.getModel(); ide.cursor = { line: e.selection.positionLineNumber, column: e.selection.positionColumn, selected: m ? m.getValueLengthInRange(e.selection) : 0 }; });
      ed.onMouseDown((e) => { if ([2, 3].includes(e.target.type) && e.target.position && e.event.leftButton) ide.clickedGutter(e.target.position.lineNumber); });
      ide.attach(ed); ready = true;
    })();
    return () => { gone = true; vim?.dispose(); ide.attach(null); ed?.dispose(); };
  });
  $effect(() => { const o = options(); if (ready) ed!.updateOptions(o); });
  $effect(() => { look.dark; if (ready) void import("./monaco").then((m) => m.repaint()); });
  $effect(() => { const on = prefs.vim && ready && !!vimBar; if (on && !vim) void import("monaco-vim").then(({ initVimMode }) => (vim = initVimMode(ed!, vimBar!))); else if (!on && vim) { vim.dispose(); vim = undefined; if (vimBar) vimBar.textContent = ""; } });
</script>
<div class={["editor", { empty: !ide.active }]} bind:this={host}></div>
{#if prefs.vim}<div class="vim" bind:this={vimBar}></div>{/if}
<style>
  .editor { flex: 1; min-height: 0; } .empty { visibility: hidden; }
  .vim { flex: none; height: 24px; padding: 0 12px; border-top: 1px solid var(--line); font: 12px/24px var(--mono); color: var(--ink-3); } .vim :global(input) { background: none; border: 0; outline: none; }
  .editor :global { .monaco-editor { outline: none !important; } .cursors-layer .cursor { background: var(--path) !important; border-color: var(--path) !important; } .monaco-editor .margin { border: 0; }
    .codicon { color: inherit; } .suggest-widget, .monaco-hover, .parameter-hints-widget, .find-widget { border-radius: var(--r-3) !important; box-shadow: var(--shadow) !important; font-family: var(--sans); } .find-widget { top: 6px !important; }
    .after { margin-left: 18px; color: var(--ink-4); font-style: italic; } }
</style>
