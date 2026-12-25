<script lang="ts">
  // Two panes and the edge between them. Drag it, use the arrow keys, double-click to reset.
  import type { Snippet } from "svelte";
  let {
    a,
    b,
    at = $bindable(0.5),
    start = 0.5,
    min = 240,
    minB = min,
    column = false,
    px = false,
    less = 0,
    show = "both",
    label = "Resize",
    onchange,
  }: {
    a: Snippet;
    b: Snippet;
    at?: number;
    start?: number;
    min?: number;
    minB?: number;
    column?: boolean;
    /** `at` is the size of the first pane in pixels: it stays when the window changes. */ px?: boolean;
    /** Pixels at the end that do not count, so that two of unequal length side by side divide at one line. */ less?: number;
    show?: "both" | "a" | "b";
    label?: string;
    onchange?: (at: number) => void;
  } = $props();
  let el: HTMLElement;
  let dragging = $state(false);
  const clamp = (to: number, size: number) =>
    px
      ? Math.max(min, Math.min(size - minB, to))
      : size < min + minB
        ? 0.5
        : Math.max(min, Math.min(size - minB, to)) / (size - less);
  // An edge that comes near one beside it stops there: lines that nearly meet look like a mistake.
  const near = (y: number, edge: Element) => {
    for (const x of document.querySelectorAll(".split.column > .edge")) {
      const r = x.getBoundingClientRect();
      if (x !== edge && r.width && Math.abs(r.top + 4 - y) < 6) return r.top + 4;
    }
    return y;
  };
  function drag(e: PointerEvent & { currentTarget: Element }) {
    const r = el.getBoundingClientRect();
    at = column ? clamp(near(e.clientY, e.currentTarget) - r.top, r.height) : clamp(e.clientX - r.left, r.width);
  }
  // Otherwise the browser would drag what lies there after the first step, a file or a tab, and leave the edge behind.
  const alone = (e: MouseEvent) => e.preventDefault();
  function key(e: KeyboardEvent) {
    const d = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 }[e.key];
    if (!d && e.key !== "Enter") return;
    e.preventDefault();
    const s = column ? el.clientHeight : el.clientWidth;
    at = d ? clamp((px ? at : at * (s - less)) + d * (e.shiftKey ? 60 : 16), s) : start;
    onchange?.(at);
  }
</script>

<div
  bind:this={el}
  class={["split", { column, dragging }]}
  data-show={show}
  style:--at={px ? at + "px" : `calc((100% - ${less}px) * ${at})`}
>
  <div class="pane one" inert={show === "b"}>{@render a()}</div>
  <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
  <div
    class="edge"
    role="separator"
    aria-label={label}
    aria-orientation={column ? "horizontal" : "vertical"}
    aria-valuenow={Math.round(px ? at : at * 100)}
    tabindex="0"
    onkeydown={key}
    ondblclick={() => {
      at = start;
      onchange?.(at);
    }}
    onmousedown={alone}
    onpointerdown={(e) => {
      if (e.button) return;
      e.currentTarget.setPointerCapture(e.pointerId);
      dragging = true;
      document.documentElement.dataset.dragging = "1";
    }}
    onpointermove={(e) => dragging && drag(e)}
    onlostpointercapture={() => {
      dragging = false;
      delete document.documentElement.dataset.dragging;
      onchange?.(at);
    }}
  ></div>
  <div class="pane two" inert={show === "a"}>{@render b()}</div>
</div>

<style>
  .split {
    position: relative;
    display: grid;
    grid-template-columns: minmax(0, var(--at)) minmax(0, 1fr);
    width: 100%;
    height: 100%;
    min-width: 0;
    min-height: 0;
  }
  .column {
    grid-template-columns: none;
    grid-template-rows: minmax(0, var(--at)) minmax(0, 1fr);
  }
  .pane {
    min-width: 0;
    min-height: 0;
    overflow: hidden;
    position: relative;
  }
  .two {
    border-left: 1px solid var(--line);
  }
  .column > .two {
    border-left: 0;
    border-top: 1px solid var(--line);
  }
  .edge {
    position: absolute;
    z-index: 5;
    top: 0;
    bottom: 0;
    left: calc(var(--at) - 4px);
    width: 11px; /* more on the right: a site at the left covers its half */
    cursor: col-resize;
    outline: none;
    touch-action: none;
  }
  .column > .edge {
    top: calc(var(--at) - 4px);
    bottom: auto;
    left: 0;
    right: 0;
    width: auto;
    height: 9px;
    cursor: row-resize;
  }
  .edge::after {
    content: "";
    position: absolute;
    inset: 0 5.5px 0 3.5px;
    background: var(--path);
    opacity: 0;
    transition: opacity var(--fast) 80ms;
  }
  .column > .edge::after {
    inset: 3.5px 0;
  }
  .edge:hover::after,
  .edge:focus-visible::after,
  .dragging > .edge::after {
    opacity: 1;
  }
  [data-show="a"] {
    grid-template: minmax(0, 1fr) / minmax(0, 1fr);
  }
  [data-show="b"] {
    grid-template: minmax(0, 1fr) / minmax(0, 1fr);
  }
  [data-show="a"] > .edge,
  [data-show="b"] > .edge,
  [data-show="a"] > .two,
  [data-show="b"] > .one {
    display: none;
  }
  [data-show="b"] > .two {
    border: 0;
  }
</style>
