<script lang="ts">
  // Two texts side by side, or in one column where there is little room. The arrows between them take a change back.
  import { onMount } from "svelte";
  import { ArrowDown, ArrowUp, Columns2, Rows2 } from "@lucide/svelte";
  import type * as M from "monaco-editor/editor/editor.api.js";
  import { grammarOf, langOf } from "../../../../shared/syntax";
  import { command } from "../../core/commands.svelte";
  import { look, prefs, setPref } from "../../core/prefs.svelte";
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import type { Comparison } from "../compare";
  import type { Doc } from "../docs.svelte";
  import { ide } from "../ide.svelte";
  let { path, name, left, right, line, settle, active }: Comparison & { active: boolean } = $props();
  let host: HTMLElement;
  let ed = $state.raw<M.editor.IStandaloneDiffEditor>();
  let width = $state(0);
  let changes = $state(-1);
  let at = $state(0);
  let doc = $state.raw<Doc>();
  const narrow = $derived(width > 0 && width < 640);
  // In half a window each side would show some forty letters of a line. One below the other, all of them can be read.
  const side = $derived(!narrow && (prefs.diffSide ?? width >= 1200));
  const look_ = () => ({
    fontFamily: '"JetBrains Mono Variable", "JetBrains Mono", monospace',
    fontSize: prefs.fontSize,
    lineHeight: Math.round(prefs.fontSize * 1.62),
    fontLigatures: prefs.ligatures,
    wordWrap: prefs.wrap ? ("on" as const) : ("off" as const),
    inlayHints: { enabled: "off" as const }, // on one side only, they would look like a change
    renderSideBySide: side,
  });
  let mine: M.IDisposable[] = [];
  let live = true;
  let held: { path: string; done: () => void } | undefined;
  async function fill() {
    const { monaco, ensureLang, repaint } = await import("../monaco");
    await repaint();
    const lang = grammarOf(langOf(path));
    await ensureLang(lang);
    if (!live) return;
    // The file's own text when it is open or can be opened; a copy of it otherwise.
    if (held && (right || held.path !== path)) {
      held.done();
      held = undefined;
    }
    if (!right && !held) {
      const h = await ide.hold(path).catch(() => null);
      if (h) held = { path, done: h.done };
    }
    if (!live) return held?.done();
    doc = right ? undefined : (ide.docs.all.get(path) ?? undefined);
    ed ??= monaco.editor.createDiffEditor(host, {
      ...look_(),
      automaticLayout: true,
      minimap: { enabled: false },
      scrollBeyondLastLine: false,
      padding: { top: 8, bottom: 80 },
      renderOverviewRuler: false,
      useInlineViewWhenSpaceIsLimited: false,
      hideUnchangedRegions: { enabled: true, contextLineCount: 4, minimumLineCount: 6 },
      renderMarginRevertIcon: true,
      renderGutterMenu: false,
      originalEditable: false,
      lineNumbersMinChars: 3,
      glyphMargin: false,
      folding: false,
      stickyScroll: { enabled: false },
      scrollbar: { verticalScrollbarSize: 10, horizontalScrollbarSize: 10, useShadows: false },
      fixedOverflowWidgets: true,
      diffAlgorithm: "advanced",
      ignoreTrimWhitespace: false,
      renderIndicators: true,
    });
    const make = (text: string) => {
      const m = monaco.editor.createModel(text.replace(/\r\n/g, "\n"), lang);
      return m;
    };
    const old = mine;
    const a = make(left.text);
    const b = doc?.model ?? make(right?.text ?? "");
    // Made here because the editor never lets go of one it makes: it would go on comparing at every edit of the file.
    const pair = ed.createViewModel({ original: a, modified: b });
    mine = b === doc?.model ? [pair, a] : [pair, a, b];
    changes = -1;
    ed.updateOptions({ readOnly: !doc, renderMarginRevertIcon: !!doc });
    ed.setModel(pair);
    // In one column the lines that are gone are drawn once, with the colors known at that moment.
    (a as any).tokenization?.forceTokenization?.(Math.min(a.getLineCount(), 5000));
    old.forEach((m) => m.dispose());
    if (line) ed.getModifiedEditor().revealLineInCenter(line);
  }
  onMount(() => () => {
    live = false;
    ed?.dispose();
    mine.forEach((m) => m.dispose());
    held?.done();
  });
  $effect(() => {
    left;
    right;
    path;
    void fill().catch(fail);
  });
  $effect(() => {
    const e = ed;
    if (!e) return;
    const count = () => {
      const c = e.getLineChanges();
      if (c) changes = c.length;
    };
    const d = e.onDidUpdateDiff(count);
    const m = e.getModifiedEditor().onDidChangeCursorPosition(() => {
      const l = e.getModifiedEditor().getPosition()!.lineNumber;
      const c = e.getLineChanges() ?? [];
      at =
        c.findIndex(
          (x) => l >= x.modifiedStartLineNumber && l <= Math.max(x.modifiedStartLineNumber, x.modifiedEndLineNumber),
        ) + 1;
    });
    count();
    return () => {
      d.dispose();
      m.dispose();
    };
  });
  $effect(() => {
    const o = look_();
    ed?.updateOptions(o);
  });
  $effect(() => {
    look.dark;
    void import("../monaco").then((m) => m.repaint());
  });
  $effect(() => {
    if (!active) return;
    const when = () => changes > 0;
    return command(
      {
        id: "diff.next",
        title: "Next change",
        group: "Go",
        keys: "Alt+F5",
        when,
        run: () => ed?.goToDiff("next"),
      },
      {
        id: "diff.prev",
        title: "Previous change",
        group: "Go",
        keys: "Alt+Shift+F5",
        when,
        run: () => ed?.goToDiff("previous"),
      },
    );
  });
  const choose = (use: "mine" | "theirs") =>
    ide.docs
      .settle(doc!, use)
      .then(() => ide.close("disk:" + path))
      .catch(fail);
  // The file was renamed or deleted while it is compared: look again.
  $effect(() => {
    const d = doc;
    if (!d) return;
    const w = d.model.onWillDispose(() => {
      held = undefined;
      if (live) queueMicrotask(() => void fill().catch(fail));
    });
    return () => w.dispose();
  });
</script>

<div class="tool">
  <span class="cut"><b>{left.label}</b> <i>→</i> <b>{right?.label ?? name ?? (doc ? "Now" : "The file")}</b></span><span
    class="num"
  >
    {changes < 0
      ? ""
      : changes === 0
        ? "no differences"
        : at
          ? `${at} of ${changes}`
          : changes === 1
            ? "1 change"
            : `${changes} changes`}
  </span><u></u>
  <Button
    look="quiet"
    size="s"
    icon={ArrowUp}
    label="Previous change"
    keys="Alt+Shift+F5"
    disabled={changes < 1}
    onclick={() => ed?.goToDiff("previous")}
  /><Button
    look="quiet"
    size="s"
    icon={ArrowDown}
    label="Next change"
    keys="Alt+F5"
    disabled={changes < 1}
    onclick={() => ed?.goToDiff("next")}
  />
  {#if !narrow}<Button
      look="quiet"
      size="s"
      icon={side ? Rows2 : Columns2}
      label={side ? "One column" : "Side by side"}
      onclick={() => setPref("diffSide", !side)}
    />{/if}
  {#if settle && doc?.clash}<span class="choice">
      <Button size="s" onclick={() => choose("theirs")}>Use the one on disk</Button><Button
        size="s"
        look="solid"
        onclick={() => choose("mine")}
      >
        Keep mine
      </Button>
    </span>{/if}
</div>
<div class="diff" bind:this={host} bind:clientWidth={width}></div>

<style>
  .tool {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 2px;
    flex: none;
    min-height: var(--h-tool);
    padding: 0 5px 0 14px;
    border-bottom: 1px solid var(--line);
  }
  .cut {
    color: var(--ink-3);
  }
  b {
    font-weight: 500;
    color: var(--ink);
  }
  i {
    font-style: normal;
    color: var(--ink-4);
    padding: 0 3px;
  }
  .num {
    margin-left: 14px;
    white-space: nowrap;
  }
  u {
    flex: 1;
  }
  .choice {
    display: flex;
    gap: 6px;
    padding: 4px 0 4px 8px;
  }
  .diff {
    flex: 1;
    min-height: 0;
  }
  .diff :global {
    .git {
      display: none;
    }
    .monaco-editor {
      outline: none !important;
    }
    .cursors-layer .cursor {
      background: var(--path) !important;
    }
    .diff-hidden-lines .center {
      font: 400 11px/1 var(--mono);
      color: var(--ink-4);
      background: var(--surface);
    }
    .diff-hidden-lines a,
    .diff-hidden-lines .breadcrumb-item {
      color: var(--ink-3);
    }
    .gutter-delete,
    .insert-sign,
    .delete-sign {
      opacity: 0.6 !important;
    }
    .codicon-arrow-right,
    .revertButton {
      cursor: pointer;
      color: var(--ink-3);
    }
    .monaco-diff-editor .margin-view-overlays .line-numbers {
      padding-right: 6px;
    }
  }
</style>
