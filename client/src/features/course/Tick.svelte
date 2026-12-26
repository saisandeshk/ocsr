<script lang="ts">
  // The tick at what is taken. At first it stands at nearly everything, so it is quiet, and what was left out is what one sees.
  import { Check, Minus } from "@lucide/svelte";
  let { on, some = false, label, turn }: { on: boolean; some?: boolean; label: string; turn: () => void } = $props();
</script>

<button role="checkbox" aria-checked={some ? "mixed" : on} aria-label={label} onclick={turn}>
  <i>
    {#if some}<Minus size={11} strokeWidth={3} />{:else if on}<Check size={11} strokeWidth={3} />{/if}
  </i>
</button>

<style>
  button {
    display: grid;
    place-items: center;
    width: 30px;
    height: 30px;
  }
  i {
    display: grid;
    place-items: center;
    width: 16px;
    height: 16px;
    border: 1px solid var(--line-3);
    border-radius: 5px;
    color: var(--path);
  }
  :is([aria-checked="true"], [aria-checked="mixed"]) i {
    border-color: transparent;
    background: var(--path-soft);
  }
  button:hover i {
    border-color: var(--path);
  }
</style>
