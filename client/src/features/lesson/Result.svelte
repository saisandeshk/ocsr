<script lang="ts">
  // After a run: whether the program printed what the lesson says it prints.
  import { Check } from "@lucide/svelte";
  import type { Cell } from "../../../../shared/types";
  import type { Lab } from "./lab.svelte";
  let { cell, lab }: { cell: Cell; lab: Lab } = $props();
  const t = $derived(lab.told[cell.id] ?? {});
</script>

{#if t.ran === "same"}<span class="ok" data-ours><Check size={12} strokeWidth={2.25} />Yours printed the same</span>
{:else if t.ran === "numbers"}<button data-ours onclick={() => lab.compare(cell)}>
    <Check size={12} strokeWidth={2.25} /> Yours differs only in its numbers
  </button>
{:else if t.ran === "varies"}<span data-ours>Yours differs, as it does every time</span>
{:else if t.ran === "other"}<button data-ours onclick={() => lab.compare(cell)}>
    Yours printed something else. <u>Compare</u>
  </button>{/if}

<style>
  span,
  button {
    display: flex;
    align-items: center;
    gap: 5px;
    margin-left: auto;
    padding-right: 9px;
    color: var(--ink-4);
    font: 500 11px/1.4 var(--mono);
  }
  .ok {
    color: var(--ok);
  }
  button {
    gap: 0;
    white-space: pre;
    color: var(--ink-2);
  }
  u {
    text-decoration-color: var(--path);
    text-underline-offset: 3px;
  }
</style>
