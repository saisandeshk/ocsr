<script lang="ts">
  // On the front page, in one line: what to practise next, and the way to all the rest of it.
  import { Dumbbell } from "@lucide/svelte";
  import { gym, openedAt } from "./gym.svelte";
  const x = $derived(gym.next);
</script>

{#if x}<button class="entry" data-quick onclick={() => void gym.open(x)}>
    <Dumbbell size={16} strokeWidth={1.75} /><span class="cut">
      <b>{openedAt(x) ? "Go on with:" : "Practise:"}</b>
      {x.title}
    </span><small class="cut">{x.set.title}</small>
  </button>{/if}

<style>
  /* The exercise has the room, and what it belongs to gives way. */
  span {
    flex: 0 1 auto;
  }
  small {
    flex: 0 8 auto;
    min-width: 0;
  }
</style>
