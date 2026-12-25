<script lang="ts">
  // An Output: what was printed and shown inside it, as under any cell.
  import Output from "../Output.svelte";
  import { own } from "../wheel";
  import type { View } from "./Control.svelte";
  import { layoutOf } from "./face";
  let { id, c, host }: View = $props();
  const all = $derived(host.controls!.sheet(id));
  const layout = $derived(layoutOf(host, c));
</script>

<div
  class={{ box: /(^|;)(height|max-height|overflow|border)/.test(layout), full: all.length }}
  style={layout}
  {@attach own}
>
  {#each all as o, i (i)}<Output {o} {host} />{/each}
</div>

<style>
  div {
    min-width: 0;
    max-width: 100%;
  }
  .full:not(:first-child) {
    margin-top: 6px;
  }
  .box {
    padding: 6px 10px;
    border-radius: var(--r-1);
    overflow: auto;
  }
</style>
