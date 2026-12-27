<script lang="ts">
  // The text editor of one group. It is made once and shows whichever text is in front.
  import { flushSync, onMount } from "svelte";
  import type * as M from "monaco-editor/editor/editor.api.js";
  import { prefs, setPref, look } from "../core/prefs.svelte";
  import { keysOf, run } from "../core/commands.svelte";
  import { fail } from "../core/toast.svelte";
  import Menu, { type Item } from "../ui/Menu.svelte";
  import { ide, type Group } from "./ide.svelte";
  import { hints } from "./hints.svelte";
  let { group, hidden }: { group: Group; hidden: boolean } = $props();
  let menu: Menu;
  let spot = { line: 1, column: 1 };
  let host: HTMLElement;
  let ed: M.editor.IStandaloneCodeEditor | undefined;
  let ready = $state(false);
  /** Loaded for those who use it. */
  let vim = $state.raw<typeof import("./vim")>();
  const act = (id: string, label: string, keys?: string): Item[] => {
    const a = ed!.getAction(id);
    return a?.isSupported()
      ? [
          {
            label,
            keys,
            run: () => {
              ed!.focus();
              void a.run();
            },
          },
        ]
      : [];
  };
  /** These are commands and no actions, so the editor cannot say whether it has them. It does. */
  const clip = (label: "Cut" | "Copy" | "Paste", keys: string, on = true): Item => ({
    label,
    keys,
    disabled: !on,
    run: () => {
      ed!.focus();
      ed!.trigger("menu", `editor.action.clipboard${label}Action`, null);
    },
  });
  const items = (): Item[] => {
    const fixed = ed!.getRawOptions().readOnly;
    const of = (id: string) => keysOf("edit:" + id).split(" ")[0];
    const can = (id: string, label: string) => act(id, label, of(id));
    const parts = [
      [
        ...can("editor.action.revealDefinition", "Go to the definition"),
        ...can("editor.action.goToReferences", "Show every use"),
        ...can("editor.action.rename", "Rename everywhere"),
        ...can("editor.action.quickFix", "Fix or improve here"),
      ],
      ide.menuAt(spot.line, spot.column),
      [
        ...can("editor.action.formatDocument", "Format the file"),
        ...can("editor.action.commentLine", "Comment or uncomment"),
        ...can("editor.action.changeAll", "Change every match"),
      ],
      [clip("Cut", "Mod+X", !fixed), clip("Copy", "Mod+C"), clip("Paste", "Mod+V", !fixed)],
      [{ label: "All commands", keys: keysOf("palette.commands").split(" ")[0], run: () => run("palette.commands") }],
    ] as Item[][];
    return parts.filter((p) => p.length).flatMap((p, i) => (i ? ["line" as const, ...p] : p));
  };
  const options = (): M.editor.IStandaloneEditorConstructionOptions => ({
    fontFamily: '"JetBrains Mono Variable", "JetBrains Mono", monospace',
    fontSize: prefs.fontSize,
    lineHeight: Math.round(prefs.fontSize * 1.62),
    fontLigatures: prefs.ligatures,
    letterSpacing: 0,
    wordWrap: prefs.wrap ? "on" : "off",
    minimap: { enabled: prefs.minimap, renderCharacters: false, maxColumn: 90 },
    inlayHints: { enabled: prefs.inlay || hints.held ? "on" : "off", fontSize: 11.5, padding: true },
    lineNumbers: prefs.relative ? "relative" : "on",
    stickyScroll: { enabled: prefs.sticky, maxLineCount: 3 },
  });
  onMount(() => {
    let gone = false;
    const g = group;
    (async () => {
      const [{ monaco, repaint }, { follow }, { lean }] = await Promise.all([
        import("./monaco"),
        import("./indent"),
        import("./caret"),
      ]);
      await repaint();
      if (prefs.vim) vim = await import("./vim");
      if (gone) return;
      ed = monaco.editor.create(host, {
        ...options(),
        model: null,
        automaticLayout: true,
        padding: { top: 10, bottom: 120 },
        glyphMargin: true,
        lineNumbersMinChars: 3,
        lineDecorationsWidth: 8,
        folding: true,
        showFoldingControls: "mouseover",
        scrollBeyondLastLine: false,
        smoothScrolling: true,
        cursorSmoothCaretAnimation: "off", // it would trail behind whoever writes fast
        cursorBlinking: "smooth",
        cursorWidth: 2,
        renderLineHighlight: "all",
        renderLineHighlightOnlyWhenFocus: true,
        roundedSelection: true,
        bracketPairColorization: { enabled: true },
        guides: { indentation: true, bracketPairs: false, highlightActiveIndentation: true },
        fixedOverflowWidgets: true,
        overviewRulerLanes: 2,
        overviewRulerBorder: false,
        hideCursorInOverviewRuler: true,
        scrollbar: { verticalScrollbarSize: 10, horizontalScrollbarSize: 10, useShadows: false },
        quickSuggestions: { other: true, comments: false, strings: false },
        // Without the last one Monaco takes another option's default for it, and is silent in what a call has to be given.
        suggest: { preview: true, localityBonus: true, snippetsPreventQuickSuggestions: false },
        tabCompletion: "on",
        acceptSuggestionOnEnter: "smart", // of a word that is typed out, Enter begins the next line
        autoIndent: "full", // or it knows brackets, and none of the rules in indent.ts
        linkedEditing: true,
        formatOnPaste: false,
        occurrencesHighlight: "singleFile",
        unicodeHighlight: { ambiguousCharacters: false },
        "semanticHighlighting.enabled": true,
        contextmenu: false,
        dragAndDrop: true,
        dropIntoEditor: { enabled: false },
        // It asks around for other ways to paste, and gives the paste up when somebody writes on meanwhile.
        pasteAs: { enabled: false },
        renderWhitespace: "selection",
        multiCursorModifier: "alt",
        accessibilitySupport: "off",
      });
      // When it gets lower, a panel has come under it most of the time. The line that is being written stays in view.
      let height = 0;
      ed.onDidLayoutChange((l) => {
        const was = height;
        height = l.height;
        const at = ed!.getPosition()?.lineNumber;
        if (!at || l.height >= was || l.height < 60) return;
        const top = ed!.getTopForLineNumber(at) - ed!.getScrollTop();
        const line = ed!.getOption(monaco.editor.EditorOption.lineHeight);
        if (top >= 0 && top + line <= was && top + line * 2 > l.height) ed!.revealLineInCenter(at, 1);
      });
      ed.onDidChangeCursorSelection(() => ide.moved(g));
      ed.onDidFocusEditorWidget(() => ide.focus(g));
      ed.onMouseDown((e) => {
        if ([2, 3].includes(e.target.type) && e.target.position && e.event.leftButton)
          ide.clickedGutter(e.target.position.lineNumber);
        else if (e.target.type === 4 && e.target.element?.classList.contains("git"))
          void run("git.compare", g.active, e.target.position!.lineNumber);
      });
      // Our own menu, like every other one here. A click outside the selection moves the cursor first.
      ed.onContextMenu((e) => {
        const p = e.target.position;
        if (e.target.type === 9 || !ed!.getModel()) return;
        if (p && !ed!.getSelections()!.some((s) => s.containsPosition(p))) ed!.setPosition(p);
        const at = ed!.getPosition()!;
        spot = { line: at.lineNumber, column: at.column };
        menu.openAt(e.event.browserEvent.clientX, e.event.browserEvent.clientY);
      });
      follow(ed);
      lean(ed);
      ready = true;
      flushSync(); // Vim is there before the first text, which may have keys waiting for it
      // Esc means no list, also when it is still on its way: it would come a moment later and take the next Enter.
      ed.onKeyDown((e) => {
        if (e.keyCode === monaco.KeyCode.Escape)
          ed!.getContribution<M.editor.IEditorContribution & { model: { cancel(): void } }>("editor.contrib.suggestController")?.model.cancel();
      }); // prettier-ignore
      ide.attach(g, ed);
      const made = ed;
      void import("./snippets").then((s) => {
        s.install(monaco);
        if (!gone) s.begins(made);
      });
    })().catch(fail);
    // Ctrl and the wheel change the size of the code, not of the page.
    const wheel = (e: WheelEvent) => {
      if (!e.ctrlKey && !e.metaKey) return;
      e.preventDefault();
      e.stopPropagation();
      setPref("fontSize", Math.max(9, Math.min(28, prefs.fontSize + (e.deltaY < 0 ? 0.5 : -0.5))));
    };
    host.addEventListener("wheel", wheel, { passive: false, capture: true });
    return () => {
      gone = true;
      ide.attach(g, null);
      ed?.dispose();
    };
  });
  $effect(() => {
    const o = options();
    if (ready) ed!.updateOptions(o);
  });
  $effect(() => {
    look.dark;
    if (ready) void import("./monaco").then((m) => m.repaint());
  });
  // Its line for modes and commands sits in the status bar.
  $effect(() => {
    if (!prefs.vim || !ready) return;
    if (vim) return vim.attach(ed!, group);
    void import("./vim").then((v) => (vim = v), fail);
  });
</script>

<div class={["editor", { hidden }]} bind:this={host} inert={hidden}></div>
<Menu bind:this={menu} {items} width={272} />

<style>
  .editor {
    position: absolute;
    inset: 0;
  }
  .hidden {
    visibility: hidden;
  }
  .editor :global {
    .monaco-editor {
      outline: none !important;
    }
    .cursors-layer .cursor {
      background: var(--path) !important;
      border-color: var(--path) !important;
    }
    .monaco-editor .margin {
      border: 0;
    }
    .codicon {
      color: inherit;
    }
    .cldr.codicon {
      color: var(--ink-4);
      font-size: 11px;
    }
    .suggest-widget,
    .monaco-hover,
    .parameter-hints-widget,
    .find-widget {
      border-radius: var(--r-3) !important;
      font-family: var(--sans);
    }
    /* Only while they are there: they wait just above the text, and a shadow would hang down from under the tabs. */
    .suggest-widget.visible,
    .monaco-hover:not(.hidden),
    .parameter-hints-widget.visible,
    .find-widget.visible {
      box-shadow: var(--shadow) !important;
    }
    .find-widget {
      top: 6px !important;
    }
    .after {
      color: var(--ink-4);
      font-style: italic;
    }
    .vim-block .cursors-layer .cursor {
      color: var(--on-path) !important;
    }
    .sticky-widget {
      border-bottom: 1px solid var(--line);
      box-shadow: none !important;
    }
  }
</style>
