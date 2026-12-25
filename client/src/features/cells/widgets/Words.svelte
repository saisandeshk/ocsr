<script lang="ts">
  // Text that a program shows among its controls: a label, HTML, HTML with formulas.
  import Html from "../Html.svelte";
  import Prose from "../Prose.svelte";
  import type { View } from "./Control.svelte";
  import { styleOf, text } from "./face";
  import Say from "./Say.svelte";
  let { c, host }: View = $props();
  const value = $derived(text(c.value) || text(c.placeholder).replace("\u200b", ""));
  const kind = $derived(text(c._model_name));
  const math = $derived(kind === "HTMLMathModel" && /\$[^$]+\$|\\[([]/.test(value));
</script>

<div style={styleOf(host, c)}>
  {#if kind === "LabelModel"}<Say text={value} />{:else if math}<Prose text={value} />{:else if value}<Html
      text={value}
    />{/if}
</div>

<style>
  div {
    min-width: 0;
    color: var(--ink-2);
    font: 400 13px/1.5 var(--sans);
    overflow-wrap: anywhere;
  }
</style>
