<script lang="ts">
  // Nothing is open to read, but there is code that somebody else has written: one can be shown around in it.
  import { Footprints } from "@lucide/svelte";
  import { fail } from "../../core/toast.svelte";
  import { walks } from "./walk.svelte";
  const roots = $derived(walks.programs.slice(0, 3));
  $effect(() => void walks.load());
  const had = (root: string) => walks.lines.find((l) => l.root === root && !l.wish && l.total);
</script>

<section aria-label="The code that is here">
  <h2 class="label">Or the code that is here</h2>
  <ul>
    {#each roots as r (r)}{const l = $derived(had(r))}
      <li>
        <button class="entry" onclick={() => void walks.start(r).catch(fail)}>
          <Footprints size={16} strokeWidth={1.75} /><b class="cut">Show me around {walks.name(r)}</b>{#if l}<small>
              {l.seen} of {l.total} seen
            </small>{/if}
        </button>
      </li>{/each}
  </ul>
</section>

<style>
  h2 {
    margin-bottom: 6px;
  }
</style>
