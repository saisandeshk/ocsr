<script lang="ts">
  import { prefs, setPref } from "../../core/prefs.svelte";
  const now = $derived(prefs.predict ?? "asked");
</script>

<div class="row">
  <span>
    Hide what a program prints until you have guessed<small>Predicting first is the part that makes it stick</small>
  </span>
  <div class="seg">
    {#each [["asked", "When asked"], ["always", "Always"], ["never", "Never"]] as [v, l]}<button
        aria-pressed={now === v}
        onclick={() => setPref("predict", v)}
      >
        {l}
      </button>{/each}
  </div>
</div>

<style>
  .seg {
    display: flex;
    align-items: center;
    flex: none;
    padding: 2px;
    border: 1px solid var(--line-2);
    border-radius: 7px;
  }
  .seg button {
    height: 25px;
    padding: 0 10px;
    border-radius: 5px;
    font: var(--t-control);
    color: var(--ink-3);
  }
  .seg [aria-pressed="true"] {
    background: var(--press);
    color: var(--ink);
  }
</style>
