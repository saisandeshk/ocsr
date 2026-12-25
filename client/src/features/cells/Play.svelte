<script lang="ts">
  // In the margin beside a cell's first line: run it, or stop it.
  import { CircleDashed, Play, Square } from "@lucide/svelte";
  import { tip } from "../../ui/tip";
  import type { Book, Cell } from "./book.svelte";
  import type { Stage } from "./stage.svelte";
  let { cell, book, stage }: { cell: Cell; book: Book; stage: Stage } = $props();
  const phase = $derived(cell.facts.phase);
  // Most cells are over before a square could be seen, and what flickers is not a button.
  let long = $state(false);
  $effect(() => {
    if (phase !== "running") return void (long = false);
    const t = setTimeout(() => (long = true), 180);
    return () => clearTimeout(t);
  });
</script>

{#if cell.at.kind === "code"}
  {#if phase === "waiting"}<span class="play waits" {@attach tip("Waiting for its turn")}>
      <CircleDashed size={13} />
    </span>
  {:else}<button
      class={["play", { runs: phase === "running", at: stage.here === cell }]}
      aria-label={long ? "Stop" : "Run this cell"}
      {@attach tip(long ? ["Stop", "Shift+F5"] : ["Run this cell", "Mod+Enter"])}
      onclick={() => (phase === "running" ? long && book.stop() : stage.start([cell]))}
    >
      {#if long}<Square size={11} fill="currentColor" />{:else}<Play size={13} fill="currentColor" />{/if}
    </button>{/if}
{/if}

<style>
  .play {
    position: absolute;
    left: 4px;
    top: var(--cells-gap);
    display: grid;
    place-items: center;
    width: 20px;
    height: var(--cells-row);
    border-radius: var(--r-1);
    color: var(--ink-4);
  }
  button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .at {
    color: var(--ink-2);
  }
  .runs,
  .waits {
    color: var(--path);
  }
  .waits :global(svg) {
    animation: turn 6s linear infinite;
  }
  @keyframes turn {
    to {
      rotate: 1turn;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .waits :global(svg) {
      animation: none;
    }
  }
</style>
