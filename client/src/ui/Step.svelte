<script lang="ts">
  // A number, less of it and more of it.
  import { Minus, Plus } from "@lucide/svelte";
  let {
    value,
    label,
    by = 1,
    min,
    max,
    show = String,
    onset,
  }: {
    value: number;
    /** What is counted, for those who cannot see it. */ label: string;
    by?: number;
    min: number;
    max: number;
    show?: (n: number) => string;
    onset: (n: number) => void;
  } = $props();
  const go = (d: number) => onset(+Math.max(min, Math.min(max, value + d)).toFixed(2));
</script>

<div class="step" role="group" aria-label={label}>
  <button type="button" aria-label="Less" disabled={value <= min} onclick={() => go(-by)}>
    <Minus size={13} aria-hidden="true" />
  </button><output>{show(value)}</output><button
    type="button"
    aria-label="More"
    disabled={value >= max}
    onclick={() => go(by)}
  >
    <Plus size={13} aria-hidden="true" />
  </button>
</div>

<style>
  .step {
    display: flex;
    align-items: center;
    flex: none;
    padding: 2px;
    border: 1px solid var(--line-2);
    border-radius: 7px;
  }
  button {
    display: grid;
    place-items: center;
    width: 26px;
    height: 24px;
    border-radius: 5px;
    color: var(--ink-3);
  }
  button:hover:not(:disabled) {
    background: var(--press);
    color: var(--ink);
  }
  output {
    min-width: 42px;
    text-align: center;
    color: var(--ink);
    font: 500 12px/1 var(--mono);
    font-feature-settings: "tnum";
  }
</style>
