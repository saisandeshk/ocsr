<script lang="ts">
  // At a station in the list of practice: how many of its programs have a mistake to be found, and the next of them, in one line.
  import { Bug } from "@lucide/svelte";
  import type { HuntTopic } from "../../../../shared/hunts";
  import type { Topic } from "../../../../shared/types";
  import { api } from "../../core/api";
  import { openHunt } from "../hunt/hunts.svelte";
  let { topic }: { topic: Topic } = $props();
  let h = $state.raw<HuntTopic | null>(null);
  $effect(() => {
    const { id } = topic;
    void api.get<HuntTopic>("/hunts/topic/" + id).then(
      (x) => {
        if (topic.id === id) h = x;
      },
      () => {}, // the sets are there without it
    );
  });
</script>

{#if h?.next}<button class="entry" data-walk onclick={() => openHunt(h!.next!.id, topic)}>
    <Bug size={16} strokeWidth={1.75} /><b>Find the mistake</b><small class="cut">{h.next.title}</small><span
      class="num"
    >
      {h.found ? `${h.found} of ` : ""}{h.all}
    </span>
  </button>{/if}

<style>
  .entry {
    height: 36px;
    width: calc(100% - 4px);
    margin: 0 -10px 0 14px;
  }
  b {
    flex: none;
  }
  small {
    flex: 0 1 auto;
    min-width: 0;
    margin-left: 0;
  }
  .num {
    flex: none;
    margin-left: auto;
  }
</style>
