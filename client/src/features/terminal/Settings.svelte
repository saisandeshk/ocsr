<script lang="ts">
  import { prefs, setPref } from "../../core/prefs.svelte";
  const size = $derived(prefs.terminalSize || prefs.fontSize - 0.5);
  const set = (d: number) => setPref("terminalSize", Math.max(9, Math.min(24, size + d)));
</script>

<div class="row">
  <span>Text size</span>
  <div class="step">
    <button aria-label="Smaller" disabled={size <= 9} onclick={() => set(-0.5)}>−</button><b>{size}</b><button
      aria-label="Larger"
      disabled={size >= 24}
      onclick={() => set(0.5)}
    >
      +
    </button>
  </div>
</div>
<label class="row">
  <span>Copy when I select<small>Ctrl+C copies a selection too; without one it stops the program</small></span><input
    type="checkbox"
    checked={!!prefs.terminalCopy}
    onchange={(e) => setPref("terminalCopy", e.currentTarget.checked)}
  />
</label>

<style>
  .step {
    display: flex;
    align-items: center;
    padding: 2px;
    border: 1px solid var(--line-2);
    border-radius: 7px;
  }
  .step button {
    width: 26px;
    height: 25px;
    border-radius: 5px;
    color: var(--ink-3);
    text-align: center;
  }
  .step button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  b {
    min-width: 38px;
    text-align: center;
    color: var(--ink);
    font: 500 12px/1 var(--mono);
  }
</style>
