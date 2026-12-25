<script lang="ts">
  // The controls that one result shows.
  import { tip } from "../../../ui/tip";
  import type { Host } from "../results";
  import Control from "./Control.svelte";
  import { inside } from "./controls.svelte";
  let { id, host }: { id: string; host: Host } = $props();
  const all = $derived(host.controls!);
  const waits = $derived(all.waits.length > 0 && [...inside(all, id)].some((x) => all.waits.includes(x)));
</script>

<div
  class="controls"
  {@attach tip(all.dead(id) ? "It is as it was. Run the cell to use it" : all.live ? "" : "The desk is not answering")}
>
  <Control {id} {host} />
  {#if waits}<span class="say" role="status">waits for the cell that runs</span>{/if}
</div>

<style>
  .controls {
    position: relative;
    padding: 1px 0;
  }
  .say {
    position: absolute;
    z-index: 1;
    right: 0;
    top: 0;
    padding: 5px 8px;
    border-radius: var(--r-1);
    background: var(--raised);
    color: var(--ink-3);
    font: 400 12px/1.2 var(--sans);
    pointer-events: none;
    /* A cell that is done at once says nothing. */
    animation: come var(--fast) 300ms both;
  }
  @keyframes come {
    from {
      opacity: 0;
    }
  }
</style>
