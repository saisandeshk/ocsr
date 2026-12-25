<script lang="ts">
  // What can be done with a cell of a notebook that is read: copy it, or go on with it in one's own copy.
  import { Check, Copy as CopyIcon, PencilLine, Play } from "@lucide/svelte";
  import type { NotebookCell } from "../../../../shared/types";
  import Button from "../../ui/Button.svelte";
  import type { Copy } from "./copy.svelte";
  let { cell, copy, runs }: { cell: NotebookCell; copy: Copy; runs: boolean } = $props();
  let copied = $state(false);
  const take = async () => {
    await navigator.clipboard.writeText(cell.source);
    copied = true;
    setTimeout(() => (copied = false), 1200);
  };
</script>

<span class="steps" data-ours>
  {#if cell.n != null}<i>{cell.n}</i>{/if}<span class="near">
    <Button look="quiet" size="s" icon={copied ? Check : CopyIcon} label="Copy" onclick={take} /><Button
      look="quiet"
      size="s"
      icon={PencilLine}
      label="Open in the editor"
      onclick={() => copy.open(cell)}
    />{#if runs}<Button
        look="quiet"
        size="s"
        icon={Play}
        busy={copy.busy === cell.id}
        label="Run it in the editor, with the cells before it"
        onclick={() => copy.open(cell, true)}
      />{/if}
  </span>
</span>

<style>
  .steps {
    position: absolute;
    top: 4px;
    right: 5px;
    display: flex;
    align-items: center;
  }
  i {
    padding: 0 8px;
    color: var(--ink-4);
    font: 500 11px/26px var(--mono);
    transition: opacity var(--fast);
  }
  .near {
    position: absolute;
    right: 0;
    display: flex;
    gap: 1px;
    border-radius: var(--r-2);
    background: var(--bg);
    opacity: 0;
    transition: opacity var(--fast);
  }
  :global(.code:hover) > .steps .near,
  .near:focus-within {
    opacity: 1;
  }
  @media (hover: none) {
    .near {
      position: static;
      opacity: 1;
    }
  }
</style>
