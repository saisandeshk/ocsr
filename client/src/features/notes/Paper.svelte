<script lang="ts">
  // The notes themselves: a quiet row on top, and the one editor, wherever it is needed right now.
  import { onMount } from "svelte";
  import {
    Copy,
    Download,
    Ellipsis,
    Library,
    PanelBottom,
    PanelRight,
    PanelTop,
    Printer,
    Search,
    X,
  } from "@lucide/svelte";
  import { run } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import { prefs, setPref } from "../../core/prefs.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { openSearchPanel } from "@codemirror/search";
  import * as engine from "./engine";
  import { notes } from "./notes.svelte";
  import "./prose.css";
  let { tab = false, active = true }: { tab?: boolean; active?: boolean } = $props();
  let host: HTMLElement;
  const side = $derived(prefs.drawerSide === "right");
  const trouble = {
    unsaved: "Not saved yet. Your machine is not answering.",
    unread: "Your notes have not arrived yet. What you write now is added to them.",
    gone: "This workspace is gone. What you wrote stays in this browser.",
  };
  const items = (): Item[] => [
    { label: "Find", icon: Search, keys: "Mod+F", run: () => openSearchPanel(engine.view) },
    ...(tab ? [] : [{ label: "Open as a tab", icon: PanelTop, run: () => run("notes.tab") }]),
    "line",
    { label: "Copy as Markdown", icon: Copy, run: () => run("notes.copy") },
    { label: "Download as Markdown", icon: Download, run: () => run("notes.download") },
    { label: "Print, or save as PDF", icon: Printer, run: () => run("notes.print") },
    "line",
    { label: "All notes", icon: Library, keys: "Alt+Shift+N", run: () => run("notes.all") },
  ];
  // The editor goes where it is shown. A hidden tab and the drawer never hold it at the same time.
  $effect(() => {
    if (active) engine.seat(host);
  });
  $effect(() => {
    prefs.readSize;
    engine.view.requestMeasure();
  });
  onMount(() => () => {
    if (engine.view.dom.parentElement === host) engine.view.dom.remove();
  });
</script>

<section
  class={["paper", { tab }]}
  aria-label="Notes"
  style:--read="{prefs.readSize}px"
  style:--ligatures={prefs.ligatures ? "normal" : "none"}
>
  <header>
    {#if tab}<span class="title"></span>{:else}<h2>Notes</h2>{/if}<span class="cut say" role="status">
      {notes.trouble ? trouble[notes.trouble] : ""}
    </span>
    <Menu {items} align="end" width={232}>
      {#snippet button({ toggle, open })}<Button
          look="quiet"
          size="s"
          icon={Ellipsis}
          label="More"
          pressed={open}
          onclick={toggle}
        />{/snippet}
    </Menu>
    {#if !tab}<Button
        look="quiet"
        size="s"
        icon={side ? PanelBottom : PanelRight}
        label={side ? "Move below what you read" : "Move beside what you read"}
        onclick={() => {
          setPref("drawerSide", side ? "bottom" : "right");
          engine.view.focus();
        }}
      /><Button look="quiet" size="s" icon={X} label="Close" keys="Esc" onclick={() => notes.leave()} />{/if}
  </header>
  <!-- svelte-ignore a11y_no_static_element_interactions, a11y_click_events_have_key_events -->
  <div
    class="host"
    bind:this={host}
    onmousedown={(e) => {
      if (e.target === e.currentTarget) {
        e.preventDefault();
        engine.view.focus();
      }
    }}
  ></div>
</section>

<style>
  .paper {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
    background: var(--surface);
    container-type: inline-size;
  }
  header {
    display: flex;
    align-items: center;
    gap: 2px;
    flex: none;
    height: var(--h-tabs);
    padding: 0 5px 0 4px;
    border-bottom: 1px solid var(--line);
    background: var(--bg);
  }
  .tab header {
    height: var(--h-tool);
    background: none;
    border-color: transparent;
  }
  h2 {
    position: relative;
    display: flex;
    align-items: center;
    align-self: stretch;
    padding: 0 9px;
    font: 450 12.5px/1 var(--sans);
    letter-spacing: 0;
  }
  h2::after {
    content: "";
    position: absolute;
    left: 9px;
    right: 9px;
    bottom: -1px;
    height: 2px;
    border-radius: 2px 2px 0 0;
    background: var(--path);
  }
  .say {
    flex: 1;
    padding: 0 8px;
    color: var(--warn);
    font: var(--t-ui);
    font-size: 12px;
  }
  .title {
    width: 9px;
  }
  .host {
    flex: 1;
    min-height: 0;
  }

  .host :global {
    .notes-editor {
      height: 100%;
      --pad: 34px;
      outline: none;
      font: 400 var(--read)/1.68 var(--sans);
      color: var(--ink-2);
    }
    .cm-scroller {
      position: relative;
      font: inherit;
      line-height: inherit;
      overflow-x: hidden;
    }
    .cm-content {
      padding: 14px 0 40px;
      caret-color: transparent;
      max-width: calc(68ch + 2 * var(--pad));
      margin: 0 auto;
      flex: 1 1 0 !important;
      min-width: 0;
    }
    .cm-line {
      padding: 0 var(--pad);
    }
    .cm-cursor {
      border-left: 2px solid var(--path);
      margin-left: -1px;
      border-radius: 1px;
    }
    .cm-selectionBackground,
    .cm-focused .cm-selectionBackground {
      background: color-mix(in srgb, var(--path) 26%, transparent) !important;
    }
    .cm-placeholder {
      color: var(--ink-4);
    }
    .cm-dropCursor {
      border-color: var(--path);
    }
    .blank {
      line-height: 1.05;
    }
    .tied {
      white-space: nowrap;
    }

    .h {
      color: var(--ink);
      font-weight: 600;
      letter-spacing: -0.012em;
    }
    .h1 {
      font-size: 1.55em;
      line-height: 1.4;
      letter-spacing: -0.02em;
    }
    .h2 {
      font-size: 1.24em;
      line-height: 1.5;
    }
    .h3 {
      font-size: 1.06em;
    }
    .h4,
    .h5,
    .h6 {
      font-size: 1em;
      color: var(--ink-3);
    }
    .hash {
      display: inline-block;
      width: calc(var(--n) * 7px);
      margin-left: calc(var(--n) * -7px);
      color: var(--ink-4);
      font: 500 11px/1 var(--mono);
      white-space: pre;
    }
    .code,
    .raw,
    .code-in,
    .tex {
      font-variant-ligatures: var(--ligatures);
    }
    .strong {
      font-weight: 650;
      color: var(--ink);
    }
    .em {
      font-style: italic;
    }
    .del {
      text-decoration: line-through;
      color: var(--ink-4);
    }
    .sign-md {
      color: var(--ink-4);
      font-weight: 400;
      font-style: normal;
    }
    .a {
      color: var(--ink);
      text-decoration: underline;
      text-decoration-color: var(--line-3);
      text-underline-offset: 3px;
      text-decoration-thickness: 1px;
    }
    .a[data-href] {
      cursor: pointer;
    }
    .a[data-href]:hover {
      text-decoration-color: var(--path);
    }
    .a .sign-md {
      text-decoration: none;
    }
    .icon {
      display: inline-grid;
      margin-right: 4px;
      color: var(--ink-4);
      vertical-align: -2px;
    }
    .dots {
      color: var(--ink-4);
    }
    .code-in {
      padding: 0.12em 0.32em;
      border-radius: 4px;
      background: var(--hover);
      color: var(--ink);
      font: 0.87em/1.4 var(--mono);
    }

    .in {
      padding-left: calc(var(--pad) + var(--in));
      background: var(--bars, none);
    }
    .quote {
      color: var(--ink-3);
    }
    .done {
      color: var(--ink-4);
    }
    .lead {
      display: inline-flex;
      justify-content: flex-end;
      white-space: nowrap;
      user-select: none;
    }
    .lead .note-check {
      flex: none;
      vertical-align: 0;
      translate: 0 2px;
    }
    .dot,
    .number {
      flex: 1;
    }
    .dot::before {
      content: "";
      display: inline-block;
      width: 5px;
      height: 5px;
      margin-left: 6px;
      border-radius: 50%;
      background: var(--ink-4);
      vertical-align: 0.16em;
    }
    .number {
      padding-right: 7px;
      text-align: right;
      color: var(--ink-4);
      font: 0.86em/1 var(--mono);
      font-feature-settings: "tnum";
    }

    .code {
      margin: 0 var(--pad);
      padding: 0 14px 0 calc(14px + var(--hang, 0px));
      text-indent: calc(-1 * var(--hang, 0px));
      background: var(--bg);
      border: solid var(--line);
      border-width: 0 1px;
      color: var(--s-text);
      font: calc(var(--read) * 0.84)/1.6 var(--mono);
    }
    .code.in {
      margin-left: calc(var(--pad) + var(--in));
      padding-left: calc(14px + var(--hang, 0px));
    }
    .code.open {
      border-top-width: 1px;
      border-radius: var(--r-3) var(--r-3) 0 0;
      line-height: 28px;
    }
    .code.shut {
      border-bottom-width: 1px;
      border-radius: 0 0 var(--r-3) var(--r-3);
      line-height: 13px;
      font-size: 10px;
    }
    .code.end {
      border-bottom-width: 1px;
      border-radius: 0 0 var(--r-3) var(--r-3);
    }
    .code .sign-md {
      font-size: 12px;
    }
    .code.shut .sign-md {
      font-size: 10px;
    }
    .fence {
      display: inline-flex;
      align-items: center;
      justify-content: space-between;
      width: 100%;
      height: 28px;
      vertical-align: top;
      color: var(--ink-4);
      font: var(--t-label);
      user-select: none;
    }
    .fence button {
      display: grid;
      place-items: center;
      width: 24px;
      height: 22px;
      margin-right: -8px;
      border-radius: 5px;
      opacity: 0;
      color: var(--ink-3);
      transition: opacity var(--fast);
    }
    .fence:hover button {
      opacity: 1;
    }
    .fence button:hover {
      background: var(--press);
      color: var(--ink);
    }
    .raw {
      font: calc(var(--read) * 0.84)/1.7 var(--mono);
      color: var(--ink-3);
    }
    .tex {
      padding: 0 2px;
      border-radius: 3px;
      background: var(--hover);
      color: var(--ink);
      font: 0.87em var(--mono);
    }
    .rule {
      display: inline-block;
      width: 100%;
      height: 1px;
      background: var(--line-2);
      vertical-align: middle;
    }
    .math {
      padding: 2px var(--pad);
      color: var(--ink);
      overflow-x: auto;
      overflow-y: hidden;
      cursor: text;
    }
    .tex-in {
      color: var(--ink);
      cursor: text;
    }
    .note-table {
      padding: 6px var(--pad);
      cursor: text;
    }
    .picture {
      display: inline-block;
      width: 100%;
      padding: 4px 0;
      vertical-align: top;
      cursor: default;
    }
    .picture img {
      display: block;
      max-width: 100%;
      max-height: 460px;
      border-radius: var(--r-2);
    }
    .missing {
      color: var(--ink-4);
      font-style: italic;
    }
    .code .picture {
      display: none;
    }
    .under {
      padding-top: 9px;
    }
    .ref {
      display: inline-block;
      max-width: 100%;
      vertical-align: bottom;
    }
    .ref .chip {
      vertical-align: middle;
    }
    .lit {
      position: relative;
      isolation: isolate;
    }
    .lit::after {
      content: "";
      position: absolute;
      z-index: -1;
      inset: 0 calc(var(--pad) - 12px);
      background: var(--path-soft);
      opacity: 0;
      animation: lit 1.6s var(--ease);
    }
    .lit.code::after {
      inset: 0 -1px;
    }
    .lit:not(.lit + .lit)::after {
      top: -4px;
      border-radius: var(--r-3) var(--r-3) 0 0;
    }
    .lit:not(:has(+ .lit))::after {
      bottom: -4px;
      border-bottom-left-radius: var(--r-3);
      border-bottom-right-radius: var(--r-3);
    }

    .grip {
      position: absolute;
      top: 0;
      left: 0;
      z-index: 2;
      display: grid;
      place-items: center;
      width: 16px;
      height: 20px;
      border-radius: 4px;
      color: var(--ink-4);
      cursor: grab;
      touch-action: none;
    }
    .grip:hover {
      background: var(--hover);
      color: var(--ink-2);
    }
    .dragging,
    .dragging .grip {
      cursor: grabbing;
    }
    .drop {
      position: absolute;
      top: 0;
      left: 0;
      z-index: 2;
      height: 2px;
      border-radius: 2px;
      background: var(--path);
      pointer-events: none;
    }
    .cm-panels {
      background: none;
      border: 0;
      color: inherit;
    }
    .find {
      display: flex;
      align-items: center;
      gap: 2px;
      height: var(--h-tool);
      padding: 0 5px 0 13px;
      border-bottom: 1px solid var(--line);
      background: var(--bg);
      color: var(--ink-4);
    }
    .find input {
      flex: 1;
      min-width: 0;
      height: 100%;
      margin-left: 8px;
      border: 0;
      outline: none;
      background: none;
      color: var(--ink);
      font: var(--t-ui);
    }
    .find .num {
      padding: 0 8px;
      font-size: 11.5px;
      white-space: nowrap;
    }
    .find button {
      display: grid;
      place-items: center;
      width: 26px;
      height: 26px;
      border-radius: var(--r-2);
      color: var(--ink-3);
    }
    .find button:hover {
      background: var(--hover);
      color: var(--ink);
    }
    .cm-searchMatch {
      background: color-mix(in srgb, var(--warn) 24%, transparent);
      border-radius: 2px;
    }
    .cm-searchMatch-selected {
      background: color-mix(in srgb, var(--warn) 48%, transparent);
    }
  }
  @keyframes -global-lit {
    0%,
    45% {
      opacity: 1;
    }
  }
  @container (max-width: 460px) {
    .host :global(.notes-editor) {
      --pad: 24px;
    }
  }
</style>
