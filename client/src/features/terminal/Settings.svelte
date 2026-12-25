<script lang="ts">
  import { prefs, setPref } from "../../core/prefs.svelte";
  import Step from "../../ui/Step.svelte";
  const size = $derived(prefs.terminalSize || prefs.fontSize - 0.5);
</script>

<div class="row">
  <span>Text size</span>
  <Step label="Text size" value={size} by={0.5} min={9} max={24} onset={(n) => setPref("terminalSize", n)} />
</div>
<label class="row">
  <span>Copy when I select<small>Ctrl+C copies a selection too; without one it stops the program</small></span><input
    type="checkbox"
    class="switch"
    checked={!!prefs.terminalCopy}
    onchange={(e) => setPref("terminalCopy", e.currentTarget.checked)}
  />
</label>
