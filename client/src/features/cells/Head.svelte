<script lang="ts">
  // The line above a cell: how its last run went, and everything that can be done with it. It stands at the right of the
  // cell's own first line, so it takes no room.
  import { BookCheck, Ellipsis } from "@lucide/svelte";
  import Button from "../../ui/Button.svelte";
  import { tip } from "../../ui/tip";
  import { took } from "../run/words";
  import type { Book, Cell } from "./book.svelte";
  import type { Stage } from "./stage.svelte";
  let { cell, book, stage }: { cell: Cell; book: Book; stage: Stage } = $props();
  const f = $derived(cell.facts);
  const runs = $derived(f.phase === "running");
  let now = $state(0);
  $effect(() => {
    if (!runs) return;
    now = Date.now();
    const t = setInterval(() => (now = Date.now()), 100);
    return () => clearInterval(t);
  });
  const clock = $derived(runs && f.began ? now + book.ahead - f.began : 0);
  const says = $derived(
    f.phase === "waiting"
      ? book.session.phase === "starting"
        ? "starting Python"
        : "waiting"
      : f.phase === "failed" || f.phase === "stopped"
        ? f.phase
        : "",
  );
</script>

{#if book.cells[0] !== cell}<i></i>{/if}
<div class={["head", { runs, at: stage.here === cell }]}>
  {#if runs && book.session.stopping}<span class="say">It does not stop.</span><Button
      look="line"
      size="s"
      onclick={() => book.end()}
    >
      End the session
    </Button>{/if}
  {#if says}<span class={["say", f.phase]}>{says}</span>{/if}
  {#if runs ? clock > 400 : f.ms !== undefined}<span class="num">{runs ? took(clock, true) : took(f.ms!)}</span>{/if}
  {#if f.n}<span
      class={["num n", { edited: cell.edited }]}
      {@attach tip(cell.edited ? "The code has changed since this run" : "Which run of the session it was")}
    >
      [{f.n}]{#if cell.edited}<b></b>{/if}
    </span>{/if}
  <span class="acts">
    {#if cell.at.kind === "text"}<Button
        look="quiet"
        size="s"
        icon={BookCheck}
        label="Show it as it reads"
        keys="Shift+Enter"
        onclick={() => stage.rest(cell)}
      />{/if}<Button
      look="quiet"
      size="s"
      icon={Ellipsis}
      label="What to do with this cell"
      onclick={(e: MouseEvent) => stage.more(cell, e.currentTarget as HTMLElement)}
    />
  </span>
</div>

<style>
  i {
    position: absolute;
    left: 0;
    right: 0;
    top: 6px;
    height: 1px;
    background: var(--line);
  }
  .head {
    position: absolute;
    right: 0;
    top: var(--cells-gap);
    display: flex;
    align-items: center;
    gap: 10px;
    height: var(--cells-row);
    padding: 0 6px 0 18px;
    background: linear-gradient(to right, transparent, var(--bg) 14px);
    pointer-events: auto;
    white-space: nowrap;
  }
  .num {
    font-size: 11.5px;
  }
  .say {
    color: var(--ink-4);
    font: 400 12px/1 var(--sans);
  }
  .failed {
    color: var(--bad);
  }
  .runs .num {
    color: var(--path);
  }
  .n {
    position: relative;
  }
  /* The results are of another text than the one that stands there. */
  .n b {
    position: absolute;
    right: -5px;
    top: 0;
    width: 4px;
    height: 4px;
    border-radius: 2px;
    background: var(--warn);
  }
  .acts {
    display: flex;
    margin-left: -4px;
    opacity: 0;
    transition: opacity var(--fast);
  }
  .at .acts,
  .head:hover .acts,
  .acts:focus-within {
    opacity: 1;
  }
  .head :global(.b.s.quiet) {
    height: 22px;
  }
</style>
