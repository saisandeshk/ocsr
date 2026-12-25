<script lang="ts">
  // What a cell gave, under it. While a new run has given nothing yet, the last results stay, paler.
  import type { Book, Cell } from "./book.svelte";
  import Output from "./Output.svelte";
  import type { Stage } from "./stage.svelte";
  let { cell, book, stage }: { cell: Cell; book: Book; stage: Stage } = $props();
  const host = $derived(stage.host(cell));
  const asks = $derived(cell.facts.asks);
  let text = $state("");
  const send = () => {
    book.answer(text);
    text = "";
    stage.ed.focus();
  };
  // Whoever ran the cell answers it, unless the hands are in another place by now. It has no size until it is in view.
  const enter = (box: HTMLInputElement) => {
    const sizes = new ResizeObserver(() => {
      if (!box.offsetWidth) return;
      sizes.disconnect();
      const at = document.activeElement;
      if (!at || at === document.body || stage.ed.getDomNode()!.contains(at)) box.focus({ preventScroll: true });
    });
    sizes.observe(box);
    return () => sizes.disconnect();
  };
</script>

<div class={["results", { old: cell.facts.old }]}>
  {#each cell.outputs as o, i (i)}<Output {o} {host} />{/each}
  {#if asks}<form
      onsubmit={(e) => {
        e.preventDefault();
        send();
      }}
    >
      {#if asks.prompt}<label for="answer-{cell.id}">{asks.prompt}</label>{/if}<input
        id="answer-{cell.id}"
        class="field"
        type={asks.secret ? "password" : "text"}
        aria-label={asks.prompt || "Input"}
        autocomplete="off"
        spellcheck="false"
        bind:value={text}
        {@attach enter}
      />
    </form>{/if}
</div>

<style>
  .results {
    padding: 8px 14px 10px 0;
    transition: opacity var(--move) 250ms;
  }
  .old {
    opacity: 0.45;
  }
  form {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    padding: 2px 0;
  }
  form:not(:first-child) {
    margin-top: 6px;
  }
  label {
    color: var(--ink-2);
    font: var(--cells-font);
    white-space: pre-wrap;
  }
  input {
    flex: 1;
    min-width: 160px;
    max-width: 480px;
    height: 28px;
    font: var(--cells-font);
  }
</style>
